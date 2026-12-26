import csv
import sys
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "emails.csv"

# Checked from top to bottom. The first match wins.
RULES = [
    ("other", ["otp", "failed", "declined", "login", "kyc"]),
    ("refund", ["refund", "reversed", "credited"]),
    ("bill", ["due", "bill", "reminder"]),
    ("promotion", ["offer", "cashback", "reward", "sale", "loan"]),
    ("transaction", ["debited", "paid", "spent", "purchase", "transferred"]),
]


def classify(text):
    text = text.lower()

    for label, keywords in RULES:
        for keyword in keywords:
            if keyword in text:
                return label

    return "other"


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # so Windows can print the rupee sign

    with open(DATA_FILE, encoding="utf-8") as file:
        emails = list(csv.DictReader(file))

    total = {}
    correct = {}
    mistakes = []

    for email in emails:
        label = email["label"]
        answer = classify(email["subject"] + " " + email["body"])

        total[label] = total.get(label, 0) + 1
        if answer == label:
            correct[label] = correct.get(label, 0) + 1
        else:
            mistakes.append((label, answer, email["body"]))

    accuracy = sum(correct.values()) / len(emails)
    print(f"Accuracy: {accuracy:.1%}")

    for label in total:
        print(f"  {label}: {correct.get(label, 0)} of {total[label]} correct")

    print("\nSome mistakes:")
    for label, answer, body in mistakes[:5]:
        print(f"  Should be {label}, rules said {answer}")
        print(f"    {body}")


if __name__ == "__main__":
    main()