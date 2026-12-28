import re

# These rules work for every sender

# Only these types are saved in the transactions table
SAVED_TYPES = ["transaction", "refund", "card_bill"]

MONEY = r"(?:₹|\bRs\.?|\bINR)\s*\d[\d,]*(?:\.\d{1,2})?"

# Money really moved
PAID = r"\b(?:spent|debited|paid|sent|transferred|charged|deducted|withdrawn|billed|purchased|used for|used at)\b"
REFUNDED = r"\b(?:refund|refunded|reversed|returned|credited back|put back|added back|chargeback)\b"

# Paying the credit card bill is not new spending, because the purchases are already saved
CARD_BILL = (
    r"credit card (?:bill )?payment (?:was |is |has been )?(?:successful|received)"
    r"|payment.{0,40} received.{0,40} your .{0,30}credit card"
)

# Nothing was paid
FAILED = (
    r"\b(?:declined|failed|unsuccessful|not completed|not approved|could not|not charged|"
    r"rejected|expired|is your OTP|is the OTP)\b"
)

# Not clear, so the ML model decides
NOT_SURE = (
    r"\b(?:will|be paid|due|payable|before|scheduled|renews|upcoming|to pay|pending|requested|waiting|on hold|"
    r"up to|win|offer|cashback|coupon|discount|offers|pre-approved)\b"
)

# Banks and payment apps only move the money, so they are not the shop
MOVES_MONEY = r"bank|cred\.club|razorpay|payu|paytm|phonepe|cashfree|billdesk|mobikwik|gmail\.com"

# "debited towards Swiggy on 08 Aug" or "spent at Swiggy on 08 Aug"
SHOP_IN_SENTENCE = r"\b(?:towards|spent at|used at|paid to)\s+(.{2,40}?)\s+on\s+\d"

SHOP_LABELS = ["merchant name", "merchant", "paid to", "seller", "sold by", "payee"]
AMOUNT_LABELS = ["transaction amount", "amount", "amount paid", "total amount"]


def has(words, text):
    return re.search(words, text, re.IGNORECASE) is not None


def has_money(text):
    return has(MONEY, text)


def near_money(words, text):
    # The word and the amount must be within 60 letters of each other
    return has(rf"{MONEY}.{{0,60}}{words}", text) or has(rf"{words}.{{0,60}}{MONEY}", text)


def find_type(text):
    if has(CARD_BILL, text):
        return "card_bill"

    not_sure = has(NOT_SURE, text)

    # Refunds first, because of "Your order failed, so we refunded ₹500"
    if near_money(REFUNDED, text) and not not_sure:
        return "refund"
    if has(FAILED, text):
        return "other"
    if near_money(PAID, text) and not not_sure:
        return "transaction"
    return None


def find_shop_from_sender(sender, sender_name):
    # If AJIO sends the email, the shop is AJIO
    if has(MOVES_MONEY, sender) or "@" in sender_name:
        return None
    return sender_name or None


def find_shop_in_sentence(text):
    match = re.search(SHOP_IN_SENTENCE, text, re.IGNORECASE)
    return match[1] if match else None


def read_label(text, labels):
    # Finds "Merchant Name: Swiggy", also when Swiggy is on the next line
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    for number, line in enumerate(lines):
        label, colon, value = line.partition(":")
        if label.strip().lower() not in labels:
            continue

        if not value.strip() and number + 1 < len(lines):
            value = lines[number + 1]
        if value.strip():
            return value.strip()
    return None