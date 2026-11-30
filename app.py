import os
import sqlite3
from pathlib import Path
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, g, jsonify
)

from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf.csrf import CSRFProtect
from dotenv import load_dotenv
from sarvamai import SarvamAI

from intent_engine import extract_intent

from ledger_db import (
    initialize_ledger_db,
    save_transaction,
    get_customer_balance,
    get_inventory,
    get_transactions,
    get_daily_sales
)


# ==========================================
# 1. APPLICATION CONFIGURATION
# ==========================================

load_dotenv()

app = Flask(__name__)

app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

if not app.config["SECRET_KEY"]:
    raise RuntimeError(
        "SECRET_KEY is missing. Create a .env file and add a SECRET_KEY."
    )

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

csrf = CSRFProtect(app)

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "vaani_ledger.db"


# ==========================================
# 2. DATABASE CONNECTION
# ==========================================

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)

    if db is not None:
        db.close()


# ==========================================
# 3. CREATE DATABASE TABLES
# ==========================================

def initialize_database():
    db = sqlite3.connect(DATABASE)

    try:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                shop_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS activity_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                activity_type TEXT NOT NULL,
                description TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        db.commit()

    finally:
        db.close()


# Initialize user tables before ledger tables.
initialize_database()
initialize_ledger_db()


# ==========================================
# 4. HELPER FUNCTIONS
# ==========================================

def log_activity(user_id, activity_type, description):
    db = get_db()

    db.execute(
        """
        INSERT INTO activity_history (user_id, activity_type, description)
        VALUES (?, ?, ?)
        """,
        (user_id, activity_type, description)
    )

    db.commit()


def login_required_api():
    return "user_id" in session


# ==========================================
# 5. HOME / DASHBOARD
# ==========================================

@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "index.html",
        user_name=session.get("user_name"),
        shop_name=session.get("shop_name")
    )


# ==========================================
# 6. SIGNUP
# ==========================================

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        shop_name = request.form.get("shop_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not shop_name or not email or not password:
            flash("Please fill in all required fields.", "error")
            return render_template("signup.html")

        if "@" not in email or "." not in email.split("@")[-1]:
            flash("Please enter a valid email address.", "error")
            return render_template("signup.html")

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return render_template("signup.html")

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("signup.html")

        db = get_db()

        existing_user = db.execute(
            "SELECT id FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if existing_user:
            flash("This email is already registered. Please log in.", "error")
            return render_template("signup.html")

        password_hash = generate_password_hash(password)

        cursor = db.execute(
            """
            INSERT INTO users (full_name, shop_name, email, password_hash)
            VALUES (?, ?, ?, ?)
            """,
            (full_name, shop_name, email, password_hash)
        )

        db.commit()

        user_id = cursor.lastrowid

        log_activity(
            user_id,
            "account_created",
            "Account created successfully"
        )

        session.clear()
        session["user_id"] = user_id
        session["user_name"] = full_name
        session["shop_name"] = shop_name

        flash("Welcome to Vaani Ledger!", "success")

        return redirect(url_for("index"))

    return render_template("signup.html")


# ==========================================
# 7. LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db = get_db()

        user = db.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if user and check_password_hash(user["password_hash"], password):

            session.clear()

            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]
            session["shop_name"] = user["shop_name"]

            log_activity(
                user["id"],
                "login",
                "User logged in"
            )

            flash("Login successful. Welcome back!", "success")

            return redirect(url_for("index"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# ==========================================
# 8. LOGOUT
# ==========================================

@app.route("/logout", methods=["POST"])
def logout():

    user_id = session.get("user_id")

    if user_id:
        log_activity(
            user_id,
            "logout",
            "User logged out"
        )

    session.clear()

    flash("You have been logged out.", "success")

    return redirect(url_for("login"))


# ==========================================
# 9. USER ACTIVITY HISTORY API
# ==========================================

@app.route("/api/history")
def user_history():

    if not login_required_api():
        return jsonify({"error": "Authentication required"}), 401

    db = get_db()

    activities = db.execute(
        """
        SELECT activity_type, description, created_at
        FROM activity_history
        WHERE user_id = ?
        ORDER BY id DESC
        """,
        (session["user_id"],)
    ).fetchall()

    return jsonify({
        "history": [
            {
                "type": activity["activity_type"],
                "description": activity["description"],
                "date": activity["created_at"]
            }
            for activity in activities
        ]
    })


# ==========================================
# 10. VOICE AI - SARVAM TRANSCRIPTION
# ==========================================

@app.route("/api/transcribe", methods=["POST"])
def transcribe_audio():

    if not login_required_api():
        return jsonify({
            "success": False,
            "error": "Please log in to use Vaani Voice Assistant."
        }), 401

    if "audio" not in request.files:
        return jsonify({
            "success": False,
            "error": "No audio file received. Please record again."
        }), 400

    audio_file = request.files["audio"]

    if not audio_file or not audio_file.filename:
        return jsonify({
            "success": False,
            "error": "Audio file is empty. Please record again."
        }), 400

    allowed_extensions = {
        ".webm", ".wav", ".mp3", ".ogg", ".m4a",
        ".mp4", ".aac", ".flac"
    }

    file_extension = Path(audio_file.filename).suffix.lower()

    if file_extension not in allowed_extensions:
        return jsonify({
            "success": False,
            "error": "Unsupported audio format. Please record using your browser microphone."
        }), 400

    sarvam_key = os.getenv("SARVAM_API_KEY")

    if not sarvam_key:
        return jsonify({
            "success": False,
            "error": "Sarvam API key is not configured on the server."
        }), 503

    try:

        client = SarvamAI(
            api_subscription_key=sarvam_key
        )

        response = client.speech_to_text.transcribe(
            file=audio_file,
            model="saaras:v4",
            mode="transcribe",
            keyterms=[
                "Vaani Ledger",
                "bakery",
                "cakes",
                "bread",
                "flour",
                "sales",
                "payment",
                "credit",
                "customer",
                "rupees",
                "stock",
                "inventory",
                "Ravi"
            ]
        )

        transcript = getattr(response, "transcript", "") or ""
        language_code = getattr(response, "language_code", None)

        if not transcript.strip():
            return jsonify({
                "success": False,
                "error": "I couldn't detect speech. Please try speaking again."
            }), 422

        return jsonify({
            "success": True,
            "transcript": transcript,
            "language_code": language_code
        })

    except Exception as error:

        print("Sarvam transcription error:", type(error).__name__)

        return jsonify({
            "success": False,
            "error": "Voice transcription failed. Please try again."
        }), 502


# ==========================================
# 11. VOICE AI - INTENT UNDERSTANDING
# ==========================================

@app.route("/api/understand", methods=["POST"])
def understand_command():

    if not login_required_api():
        return jsonify({
            "success": False,
            "error": "Authentication required. Please log in."
        }), 401

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "success": False,
            "error": "Invalid JSON request."
        }), 400

    transcript = payload.get("transcript", "")

    if not isinstance(transcript, str):
        return jsonify({
            "success": False,
            "error": "Transcript must be text."
        }), 400

    transcript = transcript.strip()

    if not transcript:
        return jsonify({
            "success": False,
            "error": "Transcript cannot be empty."
        }), 400

    if len(transcript) > 2000:
        return jsonify({
            "success": False,
            "error": "Transcript is too long."
        }), 413

    result = extract_intent(transcript)

    if not result.get("success"):
        return jsonify({
            "success": False,
            "error": result.get("error", "Unable to understand the command.")
        }), 502

    return jsonify({
        "success": True,
        "transcript": transcript,
        "intent": result["data"]
    })


# ==========================================
# 12. CONFIRM & SAVE TRANSACTION
# ==========================================

@app.route("/api/transactions/confirm", methods=["POST"])
def confirm_transaction():

    if not login_required_api():
        return jsonify({
            "success": False,
            "error": "Authentication required."
        }), 401

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "success": False,
            "error": "Invalid JSON request."
        }), 400

    if payload.get("confirmed") is not True:
        return jsonify({
            "success": False,
            "error": "Explicit confirmation is required before saving."
        }), 400

    transaction_data = payload.get("transaction")

    if not isinstance(transaction_data, dict):
        return jsonify({
            "success": False,
            "error": "Transaction details are missing."
        }), 400

    # Normalize transaction intent into database-supported types.
    raw_intent = str(
        transaction_data.get("intent", "")
    ).strip().lower()

    intent_mapping = {
        "cash sale": "sale",
        "cash_sale": "sale",
        "sale": "sale",

        "credit sale": "credit_sale",
        "credit_sale": "credit_sale",

        "payment received": "payment_received",
        "payment_received": "payment_received",

        "expense": "expense",

        "stock purchase": "stock_purchase",
        "stock_purchase": "stock_purchase",

        "stock adjustment": "stock_adjustment",
        "stock_adjustment": "stock_adjustment"
    }

    normalized_intent = intent_mapping.get(raw_intent)

    if not normalized_intent:
        return jsonify({
            "success": False,
            "error": f"Unsupported transaction type: {raw_intent}"
        }), 400

    transaction_data = transaction_data.copy()
    transaction_data["intent"] = normalized_intent

    user_id = session["user_id"]

    try:

        transaction_id = save_transaction(
            user_id=user_id,
            transaction_data=transaction_data,
            confirmed=True
        )

        log_activity(
            user_id,
            "transaction_saved",
            f"Saved {normalized_intent} transaction #{transaction_id}"
        )

        return jsonify({
            "success": True,
            "message": "Transaction saved successfully.",
            "transaction_id": transaction_id
        }), 201

    except (ValueError, TypeError) as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception as error:

        print("Transaction save error:", type(error).__name__)

        return jsonify({
            "success": False,
            "error": "Unable to save transaction."
        }), 500


# ==========================================
# 13. REAL TRANSACTION HISTORY
# ==========================================

@app.route("/api/transactions", methods=["GET"])
def transaction_history():

    if not login_required_api():
        return jsonify({"error": "Authentication required"}), 401

    try:
        limit = int(request.args.get("limit", 100))
    except (TypeError, ValueError):
        limit = 100

    limit = max(1, min(limit, 500))

    transactions = get_transactions(
        user_id=session["user_id"],
        limit=limit
    )

    return jsonify({
        "success": True,
        "transactions": transactions
    })


# ==========================================
# 14. CUSTOMER BALANCES
# ==========================================

@app.route("/api/customers", methods=["GET"])
def customer_balances():

    if not login_required_api():
        return jsonify({"error": "Authentication required"}), 401

    db = get_db()

    customers = db.execute(
        """
        SELECT
            c.id,
            c.name,
            c.phone,
            c.created_at,

            COALESCE(SUM(
                CASE
                    WHEN t.transaction_type = 'credit_sale'
                    THEN t.amount
                    WHEN t.transaction_type = 'payment_received'
                    THEN -t.amount
                    ELSE 0
                END
            ), 0) AS balance

        FROM customers c

        LEFT JOIN transactions t
            ON c.id = t.customer_id
            AND t.user_id = c.user_id

        WHERE c.user_id = ?

        GROUP BY c.id

        ORDER BY c.name
        """,
        (session["user_id"],)
    ).fetchall()

    return jsonify({
        "success": True,
        "customers": [
            {
                "id": customer["id"],
                "name": customer["name"],
                "phone": customer["phone"],
                "balance": round(float(customer["balance"]), 2),
                "created_at": customer["created_at"]
            }
            for customer in customers
        ]
    })


# ==========================================
# 15. INDIVIDUAL CUSTOMER BALANCE
# ==========================================

@app.route("/api/customers/balance", methods=["GET"])
def individual_customer_balance():

    if not login_required_api():
        return jsonify({"error": "Authentication required"}), 401

    customer_name = request.args.get("name", "").strip()

    if not customer_name:
        return jsonify({
            "success": False,
            "error": "Customer name is required."
        }), 400

    balance = get_customer_balance(
        session["user_id"],
        customer_name
    )

    return jsonify({
        "success": True,
        "customer": customer_name,
        "balance": balance
    })


# ==========================================
# 16. INVENTORY
# ==========================================

@app.route("/api/inventory", methods=["GET"])
def inventory_records():

    if not login_required_api():
        return jsonify({"error": "Authentication required"}), 401

    inventory = get_inventory(session["user_id"])

    return jsonify({
        "success": True,
        "inventory": inventory
    })


# ==========================================
# 17. DAILY SALES REPORT
# ==========================================

@app.route("/api/reports/daily", methods=["GET"])
def daily_report():

    if not login_required_api():
        return jsonify({"error": "Authentication required"}), 401

    date_string = request.args.get(
        "date",
        datetime.now().strftime("%Y-%m-%d")
    )

    try:
        datetime.strptime(date_string, "%Y-%m-%d")
    except ValueError:
        return jsonify({
            "success": False,
            "error": "Date must be YYYY-MM-DD."
        }), 400

    user_id = session["user_id"]

    cash_sales = get_daily_sales(user_id, date_string)

    db = get_db()

    other_totals = db.execute(
        """
        SELECT
            COALESCE(SUM(CASE
                WHEN transaction_type = 'credit_sale'
                THEN amount ELSE 0 END), 0) AS credit_sales,

            COALESCE(SUM(CASE
                WHEN transaction_type = 'payment_received'
                THEN amount ELSE 0 END), 0) AS payments_received,

            COALESCE(SUM(CASE
                WHEN transaction_type = 'expense'
                THEN amount ELSE 0 END), 0) AS expenses,

            COALESCE(SUM(CASE
                WHEN transaction_type = 'stock_purchase'
                THEN amount ELSE 0 END), 0) AS stock_purchase_expenses

        FROM transactions

        WHERE user_id = ?
        AND date(created_at) = date(?)
        """,
        (user_id, date_string)
    ).fetchone()

    credit_sales = round(float(other_totals["credit_sales"]), 2)
    cash_total = cash_sales["total_sales"]

    return jsonify({
        "success": True,
        "date": date_string,
        "cash_sales": cash_total,
        "credit_sales": credit_sales,
        "total_sales": round(cash_total + credit_sales, 2),
        "payments_received": round(float(other_totals["payments_received"]), 2),
        "expenses": round(float(other_totals["expenses"]), 2),
        "stock_purchase_expenses": round(
            float(other_totals["stock_purchase_expenses"]), 2
        ),
        "cash_sale_count": cash_sales["transaction_count"]
    })


# ==========================================
# 18. HEALTH CHECK
# ==========================================

@app.route("/api/health")
def health_check():

    return jsonify({
        "status": "healthy",
        "application": "Vaani Ledger"
    })


# ==========================================
# 19. RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)