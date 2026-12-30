from collections import defaultdict
from decimal import Decimal
from statistics import median

MIN_MONTHS = 3
MIN_TIMES = Decimal("1.5")
MIN_EXTRA = Decimal("500")


def find_unusual(payments, month, earlier_months):
    # Total for each category and month, like totals["Travel"]["2026-09"]
    totals = defaultdict(lambda: defaultdict(Decimal))
    biggest = {}

    for payment in payments:
        payment_month = payment.transaction_date.strftime("%Y-%m")
        totals[payment.category][payment_month] += payment.amount

        if payment_month == month:
            current = biggest.get(payment.category)
            if current is None or payment.amount > current.amount:
                biggest[payment.category] = payment

    unusual = []
    for category, months in totals.items():
        spent = months.get(month, Decimal(0))

        # The median is the middle value, so one very big month does not change it much
        usual = median([months.get(name, Decimal(0)) for name in earlier_months])

        if spent < usual * MIN_TIMES or spent - usual < MIN_EXTRA:
            continue

        unusual.append({
            "category": category,
            "spent": spent,
            "usual": usual,
            "biggest_merchant": biggest[category].merchant,
            "biggest_amount": biggest[category].amount,
        })

    # The biggest increase first
    unusual.sort(key=lambda item: item["spent"] - item["usual"], reverse=True)
    return unusual