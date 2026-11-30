
from intent_engine import extract_intent


# ==========================================
# VAANI LEDGER - MULTI INTENT TEST
# ==========================================

test_cases = [
    {
        "name": "NORMAL CASH SALE",
        "transcript": "I sold rice for 300 rupees cash.",
        "expected": "sale"
    },
    {
        "name": "CREDIT SALE",
        "transcript": "Ravi ko 500 rupaye ka samaan udhaar diya.",
        "expected": "credit_sale"
    },
    {
        "name": "PAYMENT RECEIVED",
        "transcript": "Ravi paid me 200 rupees today.",
        "expected": "payment_received"
    },
    {
        "name": "BUSINESS EXPENSE",
        "transcript": "I paid 1200 rupees for the electricity bill.",
        "expected": "expense"
    },
    {
        "name": "STOCK PURCHASE",
        "transcript": "I bought 20 kg of rice for my shop.",
        "expected": "stock_purchase"
    },
    {
        "name": "BUSINESS QUERY",
        "transcript": "How much money did I sell today?",
        "expected": "business_query"
    }
]


# ==========================================
# RUN TESTS
# ==========================================

passed = 0
failed = 0

print("\n" + "=" * 65)
print("       VAANI LEDGER - INTENT ENGINE TEST SUITE")
print("=" * 65)


for index, test in enumerate(test_cases, start=1):

    print(f"\nTEST {index}: {test['name']}")
    print("-" * 65)

    print("Shopkeeper:", test["transcript"])
    print("Expected intent:", test["expected"])

    result = extract_intent(test["transcript"])

    if not result["success"]:
        print("STATUS: ERROR")
        print("Error:", result.get("error"))
        failed += 1
        continue

    data = result["data"]
    actual = data["intent"]

    print("Actual intent:", actual)
    print("Customer:", data.get("customer"))
    print("Item:", data.get("item"))
    print("Amount:", data.get("amount"))
    print("Quantity:", data.get("quantity"))
    print("Description:", data.get("description"))
    print("Missing information:", data.get("missing_info"))
    print("Confidence:", data.get("confidence"))

    if actual == test["expected"]:
        print("STATUS: PASS")
        passed += 1
    else:
        print("STATUS: FAIL")
        failed += 1


# ==========================================
# FINAL SUMMARY
# ==========================================

print("\n" + "=" * 65)
print("                 TEST SUMMARY")
print("=" * 65)

print(f"Total tests : {len(test_cases)}")
print(f"Passed     : {passed}")
print(f"Failed    : {failed}")

if failed == 0:
    print("\nALL TESTS PASSED!")
else:
    print("\nSOME TESTS FAILED - REVIEW THE RESULTS.")

print("=" * 65)
