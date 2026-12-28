import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

DATA_FILE = Path(__file__).parent / "data" / "emails.csv"
MODEL_FILE = Path(__file__).parent / "models" / "classifier.joblib"

EXAMPLES = [
    "Rs.850 was debited from your account at Blue Cafe on 5 Jan 2027",
    "Win up to Rs.2,000 cashback when you shop this weekend",
]


def first_words(subject, body):
    # This must be the same as first_words in app/transactions/reader.py.
    # The important part is at the top. Long footers only confuse the model
    return subject + " " + " ".join(body.split()[:50])


def read_emails():
    emails = pd.read_csv(DATA_FILE)
    emails["text"] = [first_words(s, b) for s, b in zip(emails["subject"], emails["body"])]
    return emails


def create_model():
    return make_pipeline(
        TfidfVectorizer(),
        LogisticRegression(max_iter=1000, class_weight="balanced"),
    )


def test_on_new_senders(emails):
    scores = []

    for sender in emails["sender"].unique():
        # Hide one sender, and learn from the others
        train = emails[emails["sender"] != sender]
        test = emails[emails["sender"] == sender]

        model = create_model()
        model.fit(train["text"], train["label"])

        score = model.score(test["text"], test["label"])
        scores.append(score)
        print(f"  {sender}: {score:.1%}")

    print(f"Average accuracy: {sum(scores) / len(scores):.1%}")


def show_learned_words(model):
    words = model[0].get_feature_names_out()
    classifier = model[1]

    for label, weights in zip(classifier.classes_, classifier.coef_):
        top = weights.argsort()[-6:][::-1]
        print(f"  {label}: {', '.join(words[i] for i in top)}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")

    emails = read_emails()

    print("Tested on senders the model has not seen:")
    test_on_new_senders(emails)

    # Now learn from all the emails
    model = create_model()
    model.fit(emails["text"], emails["label"])

    MODEL_FILE.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_FILE)
    print(f"\nSaved in {MODEL_FILE}")

    print("\nWords it learned:")
    show_learned_words(model)

    print("\nTry some examples:")
    for text in EXAMPLES:
        label = model.predict([text])[0]
        confidence = model.predict_proba([text]).max()
        print(f"  {label} ({confidence:.0%} sure): {text}")


if __name__ == "__main__":
    main()