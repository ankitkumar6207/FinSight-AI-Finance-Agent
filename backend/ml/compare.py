import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix

from rules import DATA_FILE, classify
from train_classifier import create_model

LABELS = ["transaction", "refund", "bill", "promotion", "other"]

# We always test on these 5, so old and new scores can be compared
TEST_SENDERS = [
    "alerts@northbank.example",
    "updates@crestbank.example",
    "no-reply@payquick.example",
    "service@zipcard.example",
    "hello@onewallet.example",
]


def show_result(name, correct_labels, answers):
    print(f"\n===== {name} =====")
    print(classification_report(correct_labels, answers, labels=LABELS))

    # Rows are the right answers, columns are what we said
    table = confusion_matrix(correct_labels, answers, labels=LABELS)
    print(pd.DataFrame(table, index=LABELS, columns=LABELS))


def main():
    emails = pd.read_csv(DATA_FILE)
    emails["text"] = emails["subject"] + " " + emails["body"]

    correct_labels = []
    rules_answers = []
    ml_answers = []

    for sender in TEST_SENDERS:
        # Hide one sender, and learn from all the others
        train = emails[emails["sender"] != sender]
        test = emails[emails["sender"] == sender]

        model = create_model()
        model.fit(train["text"], train["label"])

        correct_labels.extend(test["label"])
        rules_answers.extend(test["text"].apply(classify))
        ml_answers.extend(model.predict(test["text"]))

    show_result("RULES", correct_labels, rules_answers)
    show_result("ML", correct_labels, ml_answers)


if __name__ == "__main__":
    main()