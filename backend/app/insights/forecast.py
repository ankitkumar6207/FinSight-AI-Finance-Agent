from decimal import Decimal

# The methods need 3 months, and we want at least 2 more to test them on
FORECAST_MONTHS = 5


# Three ways to estimate the next month. The amounts go from the oldest month to the newest

def last_month(amounts):
    return amounts[-1]


def average(amounts):
    return sum(amounts[-3:]) / 3


def weighted_average(amounts):
    # Newer months count more: 1, 2 and 3 parts, which is 6 parts in total
    first, second, third = amounts[-3:]
    return (first + second * 2 + third * 3) / 6


METHODS = {
    "Same as last month": last_month,
    "Average of 3 months": average,
    "Average, newer months count more": weighted_average,
}


def get_error(method, amounts):
    # Backtesting: hide a month, estimate it from the months before it,
    # and compare the estimate with the real amount
    errors = []
    for number in range(3, len(amounts)):
        estimate = method(amounts[:number])
        errors.append(abs(estimate - amounts[number]))
    return sum(errors) / len(errors)


def round_money(amount):
    return amount.quantize(Decimal("1"))


def create_forecast(amounts):
    errors = {name: get_error(method, amounts) for name, method in METHODS.items()}
    best = min(errors, key=errors.get)

    expected = METHODS[best](amounts)
    error = errors[best]

    return {
        "expected": round_money(expected),
        "low": round_money(max(expected - error, Decimal(0))),
        "high": round_money(expected + error),
        "best_method": best,
        "methods": [{"name": name, "error": round_money(value)} for name, value in errors.items()],
    }