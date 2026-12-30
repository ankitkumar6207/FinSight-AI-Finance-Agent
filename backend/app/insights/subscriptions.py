import calendar
from collections import defaultdict
from decimal import Decimal

MIN_PAYMENTS = 3
STOPPED_AFTER_DAYS = 40


def add_one_month(date):
    year = date.year + date.month // 12
    month = date.month % 12 + 1

    # 31 January becomes 28 February, because February is shorter
    last_day = calendar.monthrange(year, month)[1]
    return date.replace(year=year, month=month, day=min(date.day, last_day))


def is_monthly(dates):
    # zip gives each date together with the next one
    gaps = [(after - before).days for before, after in zip(dates, dates[1:])]
    return all(25 <= gap <= 35 for gap in gaps)


def is_similar(amounts):
    # The biggest amount can be at most 10% more than the smallest
    return max(amounts) <= min(amounts) * Decimal("1.10")


def find_subscriptions(payments, today):
    # Put the payments of each shop together
    shops = defaultdict(list)
    for payment in payments:
        shops[payment.merchant.lower()].append(payment)

    subscriptions = []
    for shop_payments in shops.values():
        shop_payments.sort(key=lambda payment: payment.transaction_date)
        dates = [payment.transaction_date for payment in shop_payments]
        amounts = [payment.amount for payment in shop_payments]

        if len(dates) < MIN_PAYMENTS or not is_monthly(dates) or not is_similar(amounts):
            continue

        next_date = add_one_month(dates[-1])
        subscriptions.append({
            "merchant": shop_payments[-1].merchant,
            "amount": amounts[-1],
            "last_date": dates[-1],
            "next_date": next_date,
            "days_left": (next_date - today).days,
            "active": (today - dates[-1]).days <= STOPPED_AFTER_DAYS,
            # The last 6 payments, so the user can see if the price went up
            "payments": [{"date": day, "amount": amount} for day, amount in zip(dates, amounts)][-6:],
        })

    # Active ones first, then the biggest amount
    subscriptions.sort(key=lambda item: (item["active"], item["amount"]), reverse=True)
    return subscriptions