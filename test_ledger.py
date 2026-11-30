
import sqlite3
from pathlib import Path

from ledger_db import (
    save_transaction,
    get_customer_balance,
    get_inventory,
    get_transactions
)

DB = Path(__file__).resolve().parent / "vaani_ledger.db"

# Find an existing registered user for testing
conn = sqlite3.connect(DB)

user = conn.execute(
    "SELECT id FROM users LIMIT 1"
).fetchone()

conn.close()

if not user:
    print("❌ No registered user found. Please create an account first.")
    raise SystemExit

user_id = user[0]

print("Testing with user ID:", user_id)

test_customer = "Vaani_Test_Customer"
test_item = "Vaani_Test_Flour"


try:

    # TEST 1: Save credit sale
    credit_id = save_transaction(
        user_id,
        {
            "intent": "credit_sale",
            "customer": test_customer,
            "item": "Test Cakes",
            "amount": 500,
            "description": "Test credit sale"
        },
        confirmed=True
    )

    print("✅ Credit sale saved:", credit_id)

    # TEST 2: Customer balance
    balance1 = get_customer_balance(
        user_id,
        test_customer
    )

    print("Customer balance after credit:", balance1)

    assert balance1 == 500, "Credit balance calculation failed"

    # TEST 3: Save payment received
    payment_id = save_transaction(
        user_id,
        {
            "intent": "payment_received",
            "customer": test_customer,
            "amount": 300,
            "description": "Test customer payment"
        },
        confirmed=True
    )

    print("✅ Payment saved:", payment_id)

    # TEST 4: Updated customer balance
    balance2 = get_customer_balance(
        user_id,
        test_customer
    )

    print("Customer balance after payment:", balance2)

    assert balance2 == 200, "Remaining balance calculation failed"

    # TEST 5: Stock purchase
    stock_id = save_transaction(
        user_id,
        {
            "intent": "stock_purchase",
            "item": test_item,
            "quantity": 25,
            "unit": "kg",
            "amount": 1000,
            "description": "Test stock purchase"
        },
        confirmed=True
    )

    print("✅ Stock purchase saved:", stock_id)

    # TEST 6: Inventory
    inventory = get_inventory(user_id)

    test_stock = [
        item for item in inventory
        if item["item_name"] == test_item
    ]

    assert test_stock, "Test inventory item not found"
    assert test_stock[0]["quantity"] == 25, "Stock quantity incorrect"

    print("Inventory quantity:", test_stock[0]["quantity"], test_stock[0]["unit"])

    # TEST 7: Transaction history
    transactions = get_transactions(user_id)

    test_transactions = [
        transaction for transaction in transactions
        if transaction["item_name"] in {"Test Cakes", test_item}
        or transaction.get("customer_name") == test_customer
    ]

    assert len(test_transactions) >= 3, "Transaction history test failed"

    print("✅ Transaction history works")

    # TEST 8: Unconfirmed transaction must be rejected
    try:
        save_transaction(
            user_id,
            {
                "intent": "sale",
                "amount": 100
            },
            confirmed=False
        )

        raise AssertionError("Unconfirmed transaction was incorrectly accepted")

    except ValueError:
        print("✅ Unconfirmed transaction correctly rejected")

    print("\n🎉 ALL LEDGER TESTS PASSED!")

finally:

    # CLEANUP: Remove every test record created by this test
    conn = sqlite3.connect(DB)

    conn.execute(
        """
        DELETE FROM transactions
        WHERE user_id = ?
        AND (
            item_name = ?
            OR item_name = 'Test Cakes'
            OR description LIKE 'Test%'
        )
        """,
        (user_id, test_item)
    )

    conn.execute(
        """
        DELETE FROM inventory
        WHERE user_id = ? AND item_name = ?
        """,
        (user_id, test_item)
    )

    conn.execute(
        """
        DELETE FROM customers
        WHERE user_id = ? AND name = ?
        """,
        (user_id, test_customer)
    )

    conn.commit()
    conn.close()

    print("🧹 Test records cleaned up.")
