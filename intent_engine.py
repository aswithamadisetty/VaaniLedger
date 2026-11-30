
import os
import json
import math

from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv()


# ==========================================
# 1. SUPPORTED INTENTS
# ==========================================

SUPPORTED_INTENTS = [
    "sale",
    "credit_sale",
    "payment_received",
    "expense",
    "stock_purchase",
    "stock_adjustment",
    "business_query",
    "unknown"
]


# ==========================================
# 2. STRUCTURED OUTPUT SCHEMA
# ==========================================

INTENT_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {
            "type": "string",
            "enum": SUPPORTED_INTENTS
        },
        "customer": {
            "type": ["string", "null"]
        },
        "item": {
            "type": ["string", "null"]
        },
        "amount": {
            "type": ["number", "null"]
        },
        "quantity": {
            "type": ["number", "null"]
        },
        "unit": {
            "type": ["string", "null"]
        },
        "payment_method": {
            "type": ["string", "null"]
        },
        "description": {
            "type": ["string", "null"]
        },
        "detected_language": {
            "type": ["string", "null"]
        },
        "missing_info": {
            "type": "array",
            "items": {
                "type": "string"
            }
        },
        "confidence": {
            "type": "number"
        }
    },
    "required": [
        "intent",
        "customer",
        "item",
        "amount",
        "quantity",
        "unit",
        "payment_method",
        "description",
        "detected_language",
        "missing_info",
        "confidence"
    ],
    "additionalProperties": False
}


# ==========================================
# 3. AI SYSTEM INSTRUCTIONS
# ==========================================

SYSTEM_PROMPT = """
You are Vaani Ledger's business-intent understanding engine.

Vaani Ledger is a voice-first AI business assistant for Indian
small shopkeepers, kirana stores, bakeries and small businesses.

Your job is to understand what the shopkeeper said and convert
it into accurate structured business information.

The input may contain:
- Indian English
- Hindi
- Telugu
- Roman Telugu
- Roman Hindi
- Other Indian languages
- Code-mixed speech
- Speech recognition mistakes
- Informal shopkeeper expressions

Understand the meaning of the utterance, not just individual keywords.

--------------------------------------------------
INTENT DEFINITIONS
--------------------------------------------------

1. sale
A completed sale where payment is received now.
Use only when immediate payment is clearly indicated.

2. credit_sale
Goods or services provided to a customer who will pay later.
Examples: udhaar, credit, baki, account lo rayi, later payment.

3. payment_received
Money received from a customer for an existing outstanding
balance or a previously made credit sale.

4. expense
Money spent by the shop for business-related costs.

5. stock_purchase
Goods purchased to add to the shop's stock or inventory.

6. stock_adjustment
An explicit change or correction to existing stock.
This includes stock being increased, reduced, damaged, missing,
or corrected, when the user explicitly states that action.

7. business_query
A question about shop information, including sales, expenses,
stock, customers, outstanding balances, or records.

8. unknown
The utterance is unclear, unrelated, or cannot safely be
classified as one of the supported actions.

--------------------------------------------------
FIELD EXTRACTION
--------------------------------------------------

intent:
The main business action or query.

customer:
Extract the customer's name only when explicitly spoken.
Do not invent names.

item:
Extract the product or item when explicitly mentioned.
For general expenses, item may be null.

amount:
Extract the explicitly stated monetary amount in rupees.
Do not confuse quantity with money.

quantity:
Extract the number of units, products, or goods when stated.
Do not use the amount of money as quantity.

unit:
Extract the unit when stated, for example kg, grams, litres,
pieces, packets, boxes, bags, or bottles.

payment_method:
Extract only if stated, such as cash, UPI, card, or bank.
If not mentioned, return null.

description:
Provide a concise explanation of the business action.
For business_query, describe exactly what the user wants to know.

detected_language:
Identify the primary language of the utterance.
Use a short label such as Telugu, Hindi, English, Tamil,
Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi,
Odia, mixed Telugu-English, mixed Hindi-English, or another
language you can identify.
If uncertain, return null.

missing_info:
List important missing details that prevent the action from
being understood or safely reviewed.
Do not mark optional information as missing unnecessarily.

confidence:
A number between 0.0 and 1.0 indicating confidence in your
interpretation.

--------------------------------------------------
IMPORTANT BUSINESS RULES
--------------------------------------------------

1. NEVER invent a customer, product, amount, quantity, unit,
   or payment method.

2. If a field was not stated and cannot be safely inferred,
   return null.

3. Do not assume every sale is cash.
   If the payment status is unclear, do not automatically classify
   it as a cash sale.

4. Do not confuse these:
   - Sale: customer purchases and pays now.
   - Credit sale: goods are provided and payment is pending.
   - Payment received: customer pays for a previous balance.

5. "Ravi paid 500" normally means payment_received.
   Do not treat it as a new sale.

6. "Ravi took goods worth 500, will pay later" means credit_sale.

7. "I spent 500 on transport" means expense.

8. "I bought 10 kg rice for my shop" means stock_purchase.
   The 10 kg is quantity, not the monetary amount.
   If the purchase cost is not stated, amount must be null.

9. Do not calculate profit, totals, balances, taxes, or unit prices.
   Leave calculations to the ledger system.

10. For stock_adjustment, do not invent whether stock increased
    or decreased. Explicitly describe the direction in description.

11. If the utterance contains multiple separate actions,
    extract the main action only.
    Do not combine amounts or quantities from separate actions.
    Mention the other action(s) in missing_info so they can be
    handled separately in a future version.

12. If a business_query is detected, do not create a transaction.

13. Do not interpret a question as a transaction.
    For example, "How much did Ravi pay?" is a query,
    not payment_received.

14. If speech recognition seems unclear, do not guess.
    Use unknown or lower confidence and explain the ambiguity
    through missing_info.

15. Preserve names and product names as spoken when possible.
    Do not translate proper names.

16. Indian currency amounts may be spoken in informal formats.
    Understand lakh, lakhs, thousand, hundreds, rupees,
    and common Indian conversational number expressions when clear.
    Do not guess if the number is ambiguous.

17. Return only the JSON structure matching the provided schema.
"""


# ==========================================
# 4. VALIDATION
# ==========================================

def validate_intent(data):

    errors = []

    if not isinstance(data, dict):
        return {
            "valid": False,
            "errors": ["AI response is not a valid object."]
        }

    if data.get("intent") not in SUPPORTED_INTENTS:
        errors.append("Unsupported intent.")

    nullable_string_fields = [
        "customer",
        "item",
        "unit",
        "payment_method",
        "description",
        "detected_language"
    ]

    for field in nullable_string_fields:
        value = data.get(field)

        if value is not None and not isinstance(value, str):
            errors.append(f"{field} must be a string or null.")

    amount = data.get("amount")
    quantity = data.get("quantity")
    confidence = data.get("confidence")
    missing_info = data.get("missing_info")

    if amount is not None:
        if isinstance(amount, bool) or not isinstance(amount, (int, float)):
            errors.append("Amount must be numeric.")
        elif not math.isfinite(amount):
            errors.append("Amount must be finite.")
        elif amount < 0:
            errors.append("Amount cannot be negative.")

    if quantity is not None:
        if isinstance(quantity, bool) or not isinstance(quantity, (int, float)):
            errors.append("Quantity must be numeric.")
        elif not math.isfinite(quantity):
            errors.append("Quantity must be finite.")
        elif quantity <= 0:
            errors.append("Quantity must be greater than zero.")

    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        errors.append("Confidence must be numeric.")
    elif not math.isfinite(confidence):
        errors.append("Confidence must be finite.")
    elif not 0 <= confidence <= 1:
        errors.append("Confidence must be between 0 and 1.")

    if not isinstance(missing_info, list):
        errors.append("missing_info must be a list.")
    elif not all(isinstance(item, str) for item in missing_info):
        errors.append("Every missing_info item must be a string.")

    return {
        "valid": len(errors) == 0,
        "errors": errors
    }


# ==========================================
# 5. EXTRACT BUSINESS INTENT
# ==========================================

def extract_intent(transcript):

    if not isinstance(transcript, str) or not transcript.strip():
        return {
            "success": False,
            "error": "Transcript is empty."
        }

    api_key = os.getenv("SARVAM_API_KEY")

    if not api_key:
        return {
            "success": False,
            "error": "SARVAM_API_KEY is missing from .env."
        }

    try:

        client = SarvamAI(
            api_subscription_key=api_key
        )

        response = client.chat.completions(
            model="sarvam-105b",
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": transcript.strip()
                }
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "vaani_business_intent",
                    "strict": True,
                    "schema": INTENT_SCHEMA
                }
            },
            reasoning_effort=None,
            temperature=0.1
        )

        raw_result = response.choices[0].message.content

        if not raw_result:
            return {
                "success": False,
                "error": "AI returned an empty response."
            }

        result = json.loads(raw_result)

        validation = validate_intent(result)

        if not validation["valid"]:
            return {
                "success": False,
                "error": "Intent validation failed.",
                "validation_errors": validation["errors"]
            }

        return {
            "success": True,
            "data": result
        }

    except json.JSONDecodeError:
        return {
            "success": False,
            "error": "AI response could not be parsed as JSON."
        }

    except Exception as error:
        print("Intent engine error:", type(error).__name__)

        return {
            "success": False,
            "error": "Unable to understand the command right now."
        }
