import sqlite3
from pathlib import Path
from datetime import datetime


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "vaani_ledger.db"


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_ledger_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# ==========================================
# INITIALIZE LEDGER TABLES
# ==========================================

def initialize_ledger_db():

    connection = get_ledger_connection()

    try:

        connection.executescript("""

            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL COLLATE NOCASE,
                phone TEXT,
                created_at TEXT NOT NULL,
                UNIQUE(user_id, name),
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                item_name TEXT NOT NULL COLLATE NOCASE,
                quantity REAL NOT NULL DEFAULT 0,
                unit TEXT,
                updated_at TEXT NOT NULL,
                UNIQUE(user_id, item_name),
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                transaction_type TEXT NOT NULL,
                customer_id INTEGER,
                item_name TEXT,
                amount REAL,
                quantity REAL,
                unit TEXT,
                unit_price REAL,
                payment_method TEXT,
                description TEXT,
                created_at TEXT NOT NULL,

                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(customer_id) REFERENCES customers(id),

                CHECK(transaction_type IN (
                    'sale',
                    'credit_sale',
                    'payment_received',
                    'expense',
                    'stock_purchase',
                    'stock_adjustment'
                ))
            );

            CREATE INDEX IF NOT EXISTS idx_transactions_user
            ON transactions(user_id);

            CREATE INDEX IF NOT EXISTS idx_transactions_date
            ON transactions(user_id, created_at);

            CREATE INDEX IF NOT EXISTS idx_transactions_customer
            ON transactions(user_id, customer_id);

        """)

        connection.commit()

        print("Ledger database initialized successfully.")

    finally:
        connection.close()


# ==========================================
# CUSTOMER HELPER
# ==========================================

def get_or_create_customer(connection, user_id, customer_name):

    if not customer_name:
        return None

    customer_name = customer_name.strip()

    if not customer_name:
        return None

    customer = connection.execute(
        """
        SELECT id FROM customers
        WHERE user_id = ? AND name = ?
        """,
        (user_id, customer_name)
    ).fetchone()

    if customer:
        return customer["id"]

    cursor = connection.execute(
        """
        INSERT INTO customers (user_id, name, created_at)
        VALUES (?, ?, ?)
        """,
        (
            user_id,
            customer_name,
            datetime.now().isoformat(timespec="seconds")
        )
    )

    return cursor.lastrowid


# ==========================================
# SAVE CONFIRMED TRANSACTION
# ==========================================

def save_transaction(user_id, transaction_data, confirmed=False):

    # Financial records must never be saved without confirmation.
    if confirmed is not True:
        raise ValueError("Transaction must be confirmed before saving.")

    if not user_id:
        raise ValueError("Valid user ID is required.")

    if not isinstance(transaction_data, dict):
        raise ValueError("Invalid transaction data.")

    transaction_type = transaction_data.get("intent")

    allowed_types = {
        "sale",
        "credit_sale",
        "payment_received",
        "expense",
        "stock_purchase",
        "stock_adjustment"
    }

    if transaction_type not in allowed_types:
        raise ValueError("Unsupported transaction type.")

    customer_name = transaction_data.get("customer")
    item_name = transaction_data.get("item")
    description = transaction_data.get("description")
    payment_method = transaction_data.get("payment_method")
    unit = transaction_data.get("unit")

    amount = transaction_data.get("amount")
    quantity = transaction_data.get("quantity")
    unit_price = transaction_data.get("unit_price")

    # Convert numeric values safely.
    try:
        if amount is not None:
            amount = float(amount)

        if quantity is not None:
            quantity = float(quantity)

        if unit_price is not None:
            unit_price = float(unit_price)

    except (ValueError, TypeError):
        raise ValueError("Amount, quantity or unit price is invalid.")

    if amount is not None and amount < 0:
        raise ValueError("Amount cannot be negative.")

    if quantity is not None and quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")

    if unit_price is not None and unit_price < 0:
        raise ValueError("Unit price cannot be negative.")

    # Required field validation by transaction type.
    if transaction_type in {
        "sale",
        "credit_sale",
        "payment_received",
        "expense"
    } and amount is None:
        raise ValueError("Transaction amount is required.")

    if transaction_type == "credit_sale" and not customer_name:
        raise ValueError("Customer name is required for credit sales.")

    if transaction_type == "payment_received" and not customer_name:
        raise ValueError("Customer name is required for customer payments.")

    if transaction_type in {"stock_purchase", "stock_adjustment"}:
        if not item_name:
            raise ValueError("Item name is required for stock transactions.")

        if quantity is None:
            raise ValueError("Stock quantity is required.")

    connection = get_ledger_connection()

    try:

        # Start an atomic transaction.
        connection.execute("BEGIN")

        customer_id = None

        if transaction_type in {"credit_sale", "payment_received"}:
            customer_id = get_or_create_customer(
                connection,
                user_id,
                customer_name
            )

        timestamp = datetime.now().isoformat(timespec="seconds")

        cursor = connection.execute(
            """
            INSERT INTO transactions (
                user_id,
                transaction_type,
                customer_id,
                item_name,
                amount,
                quantity,
                unit,
                unit_price,
                payment_method,
                description,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                transaction_type,
                customer_id,
                item_name,
                amount,
                quantity,
                unit,
                unit_price,
                payment_method,
                description,
                timestamp
            )
        )

        transaction_id = cursor.lastrowid

        # Update inventory for stock purchases.
        if transaction_type == "stock_purchase":

            existing_stock = connection.execute(
                """
                SELECT id, quantity, unit
                FROM inventory
                WHERE user_id = ? AND item_name = ?
                """,
                (user_id, item_name)
            ).fetchone()

            if existing_stock:

                if existing_stock["unit"] and unit and (
                    existing_stock["unit"].lower() != unit.lower()
                ):
                    raise ValueError(
                        "Stock unit mismatch. Existing unit: "
                        + existing_stock["unit"]
                    )

                connection.execute(
                    """
                    UPDATE inventory
                    SET quantity = quantity + ?,
                        updated_at = ?
                    WHERE user_id = ? AND item_name = ?
                    """,
                    (
                        quantity,
                        timestamp,
                        user_id,
                        item_name
                    )
                )

            else:

                connection.execute(
                    """
                    INSERT INTO inventory (
                        user_id,
                        item_name,
                        quantity,
                        unit,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        item_name,
                        quantity,
                        unit,
                        timestamp
                    )
                )

        # Apply stock adjustments.
        elif transaction_type == "stock_adjustment":

            existing_stock = connection.execute(
                """
                SELECT id, quantity, unit
                FROM inventory
                WHERE user_id = ? AND item_name = ?
                """,
                (user_id, item_name)
            ).fetchone()

            if existing_stock:

                if existing_stock["unit"] and unit and (
                    existing_stock["unit"].lower() != unit.lower()
                ):
                    raise ValueError(
                        "Stock unit mismatch. Existing unit: "
                        + existing_stock["unit"]
                    )

                connection.execute(
                    """
                    UPDATE inventory
                    SET quantity = quantity + ?,
                        updated_at = ?
                    WHERE user_id = ? AND item_name = ?
                    """,
                    (
                        quantity,
                        timestamp,
                        user_id,
                        item_name
                    )
                )

            else:

                connection.execute(
                    """
                    INSERT INTO inventory (
                        user_id,
                        item_name,
                        quantity,
                        unit,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        item_name,
                        quantity,
                        unit,
                        timestamp
                    )
                )

        connection.commit()

        return transaction_id

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ==========================================
# CUSTOMER BALANCE
# ==========================================

def get_customer_balance(user_id, customer_name):

    connection = get_ledger_connection()

    try:

        result = connection.execute(
            """
            SELECT
                COALESCE(SUM(
                    CASE
                        WHEN transaction_type = 'credit_sale'
                        THEN amount
                        WHEN transaction_type = 'payment_received'
                        THEN -amount
                        ELSE 0
                    END
                ), 0) AS balance

            FROM transactions

            WHERE user_id = ?
            AND customer_id = (
                SELECT id FROM customers
                WHERE user_id = ? AND name = ?
            )
            """,
            (
                user_id,
                user_id,
                customer_name
            )
        ).fetchone()

        return round(float(result["balance"]), 2)

    finally:
        connection.close()


# ==========================================
# INVENTORY LOOKUP
# ==========================================

def get_inventory(user_id):

    connection = get_ledger_connection()

    try:

        results = connection.execute(
            """
            SELECT item_name, quantity, unit, updated_at
            FROM inventory
            WHERE user_id = ?
            ORDER BY item_name
            """,
            (user_id,)
        ).fetchall()

        return [dict(row) for row in results]

    finally:
        connection.close()


# ==========================================
# TRANSACTION HISTORY
# ==========================================

def get_transactions(user_id, limit=100):

    connection = get_ledger_connection()

    try:

        results = connection.execute(
            """
            SELECT
                t.*,
                c.name AS customer_name
            FROM transactions t
            LEFT JOIN customers c
                ON t.customer_id = c.id
            WHERE t.user_id = ?
            ORDER BY t.id DESC
            LIMIT ?
            """,
            (user_id, limit)
        ).fetchall()

        return [dict(row) for row in results]

    finally:
        connection.close()


# ==========================================
# DAILY SALES REPORT
# ==========================================

def get_daily_sales(user_id, date_string=None):

    if date_string is None:
        date_string = datetime.now().strftime("%Y-%m-%d")

    connection = get_ledger_connection()

    try:

        result = connection.execute(
            """
            SELECT
                COALESCE(SUM(amount), 0) AS total_sales,
                COUNT(*) AS transaction_count

            FROM transactions

            WHERE user_id = ?
            AND transaction_type = 'sale'
            AND date(created_at) = date(?)
            """,
            (user_id, date_string)
        ).fetchone()

        return {
            "date": date_string,
            "total_sales": round(float(result["total_sales"]), 2),
            "transaction_count": result["transaction_count"]
        }

    finally:
        connection.close()