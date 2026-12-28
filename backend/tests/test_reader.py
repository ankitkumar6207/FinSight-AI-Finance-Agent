from datetime import date
from decimal import Decimal

import pytest

from app.transactions.category import find_known_category
from app.transactions.reader import (
    check_amount,
    check_date,
    clean_merchant,
    find_details,
    first_words,
    read_email,
)
from app.transactions.rules import (
    find_shop_from_sender,
    find_shop_in_sentence,
    find_type,
    read_label,
)

# These come from mistakes in real emails. The names and numbers are changed.


@pytest.mark.parametrize(
    "found, expected",
    [
        ("GREEN GENERAL STORE RRN", "GREEN GENERAL STORE"),
        ("BMTC RRN 000011112222", "BMTC"),
        ("MakeMyTrip (", "MakeMyTrip"),
        ("Fresh Basket UPI Ref 123", "Fresh Basket"),
        ("Fresh Basket", "Fresh Basket"),
    ],
)
def test_shop_name_is_cleaned(found, expected):
    assert clean_merchant(found) == expected


@pytest.mark.parametrize(
    "found",
    ["Hey Asha", "Refunded For", "Reference Number", "help@bank.example ©", "TRACK MY RETURN", "RRN)", None],
)
def test_text_that_is_not_a_shop_is_rejected(found):
    assert clean_merchant(found) is None


def test_order_number_is_not_money():
    text = "Hey Asha, return 7000001 is done. Refund of ₹254.50 is on its way."
    assert check_amount("7000001", text) == "254.50"


def test_comma_after_the_amount_is_ignored():
    assert check_amount("24803", "Amount ₹24803, due date 16-09-2026") == "24803"


def test_unclear_amount_is_left_empty():
    text = "Order 7000001. Item Rs.300, delivery Rs.40, total INR 340."
    assert check_amount("7000001", text) is None


@pytest.mark.parametrize(
    "text", ["₹1,240.50 paid", "Rs.1,240.50 paid", "Rs 1,240.50 paid", "INR 1,240.50 paid", "1,240.50 rupees paid"]
)
def test_all_ways_to_write_money_are_accepted(text):
    assert check_amount("1,240.50", text) == "1,240.50"


def test_clean_shop_name_does_not_need_review(monkeypatch):
    details = {"amount": "20.00", "date": "09-10-2026", "merchant": "BMTC RRN"}
    monkeypatch.setattr("app.transactions.reader.ask_spacy", lambda extractor, text: dict(details))

    result, read_by, unclear = find_details(None, "Rs.20.00 paid to BMTC RRN 1111", use_gemini=False)
    assert result["merchant"] == "BMTC"
    assert unclear is False


def test_bus_and_metro_are_travel():
    assert find_known_category("BMTC") == "Travel"
    assert find_known_category("BMRCL KADUGODI") == "Travel"


# Rules for every sender

@pytest.mark.parametrize(
    "text, expected",
    [
        ("INR 981.52 spent on credit card no. XX1234", "transaction"),
        ("Rs.40.00 has been debited from your account", "transaction"),
        ("Your card was charged ₹1,200 today", "transaction"),
        ("We refunded ₹254.50 to your account", "refund"),
        ("Your order failed, so we refunded ₹500", "refund"),
        ("your credit card bill payment was successful ₹500", "card_bill"),
        ("We received ₹500. A payment of ₹500 was received for your credit card", "card_bill"),
        ("Rs.500 was debited. A payment was made using your credit card", "transaction"),
        ("Your payment of Rs.500 to Loom Store failed", "other"),
        ("123456 is your OTP to pay Rs.500", "other"),
        ("Rs.499 will be debited on 5 Jan", None),
        ("Get a pre-approved loan of Rs. 15,78,000", None),
        ("Your order has been sent", None),
    ],
)
def test_clear_words_decide_the_type(text, expected):
    assert find_type(text) == expected


@pytest.mark.parametrize("text", ["Merchant Name:\nSwiggy", "Merchant Name: Swiggy", "Hello\nPaid to\nSwiggy"])
def test_shop_is_read_from_its_label(text):
    assert read_label(text, ["merchant name", "paid to"]) == "Swiggy"


def test_card_email_with_a_long_footer(monkeypatch):
    # The layout of a real bank email. The details are changed
    text = (
        "08-10-2026\nDear Asha Verma,\nHere's the summary of your Credit Card Transaction:\n"
        "Transaction Amount:\nINR 481\nMerchant Name:\nPYU*Flipkar\nCredit Card No.\nXX1234\n"
        "Available Limit*:\nINR 20000\n" + "Do not share your OTP. This email is confidential.\n" * 30
    )
    # The label is used, even when spaCy is wrong
    wrong = {"amount": "20000", "date": "08-10-2026", "merchant": "Asha Verma"}
    monkeypatch.setattr("app.transactions.reader.load_models", lambda: (None, None))
    monkeypatch.setattr("app.transactions.reader.ask_spacy", lambda extractor, text: dict(wrong))

    assert read_email("INR 481 spent on credit card no. XX1234", text, use_gemini=False) == {
        "type": "transaction",
        "amount": Decimal("481"),
        "date": date(2026, 10, 8),
        "merchant": "Flipkar",
        "read_by": "spaCy",
        "needs_review": False,
    }


def test_user_name_is_not_a_shop(monkeypatch):
    details = {"amount": "500", "date": "09-10-2026", "merchant": "Asha Verma"}
    monkeypatch.setattr("app.transactions.reader.ask_spacy", lambda extractor, text: dict(details))

    result, read_by, unclear = find_details(None, "Hi Asha Verma, ₹500 was refunded", use_gemini=False)
    assert result["merchant"] is None
    assert unclear is True


def test_model_does_not_see_the_long_footer():
    text = first_words("Alert", "word " * 50 + "Do not share your OTP. " * 30)
    assert "OTP" not in text


# Finding the shop and the date

def test_shop_that_sends_the_email_is_the_shop():
    assert find_shop_from_sender("refund@loom.example", "Loom Store") == "Loom Store"


@pytest.mark.parametrize("sender", ["alerts@axis.bank.in", "no-reply@razorpay.com", "protect@cred.club"])
def test_bank_or_payment_app_is_not_the_shop(sender):
    assert find_shop_from_sender(sender, "Some Name") is None


def test_shop_is_found_in_a_sentence():
    text = "Rs. 5177.20 has been debited from your Credit Card ending 1234 towards ASSPL on 08 Aug, 2026"
    assert find_shop_in_sentence(text) == "ASSPL"


def test_date_of_the_trip_is_not_the_date_of_payment():
    received_on = date(2026, 10, 6)
    assert check_date(date(2026, 10, 5), received_on) == date(2026, 10, 5)
    assert check_date(date(2026, 10, 20), received_on) == received_on
    assert check_date(date(2025, 7, 1), received_on) == received_on
    assert check_date(None, received_on) == received_on