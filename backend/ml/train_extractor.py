import csv
import random
import sys
from pathlib import Path
import re

import spacy
from spacy.training import Example
from spacy.util import fix_random_seed, minibatch

from compare import TEST_SENDERS
from rules import DATA_FILE

MODEL_FOLDER = Path(__file__).parent / "models" / "extractor"
FIELDS = ["amount", "date", "merchant"]
ROUNDS = 10

EXAMPLE = "Rs.850 was debited from your account at Blue Cafe on 5 Jan 2027."


def clean_text(text):
    # spaCy reads "Rs.499" and "UPI/1234/SHOP" as one word, so we separate them.
    # Dates like 25/12/26 stay the same, because they have no letters
    text = text.replace("Rs.", "Rs ")
    return re.sub(r"(?<=[A-Za-z])/|/(?=[A-Za-z])", " / ", text)


def load_emails():
    with open(DATA_FILE, encoding="utf-8") as file:
        emails = list(csv.DictReader(file))

    # Promotions and other emails have no details to find
    return [email for email in emails if email["amount"]]


def create_example(nlp, email):
    text = clean_text(email["body"])
    positions = []

    # Tell spaCy where each answer starts and ends
    for field in FIELDS:
        start = text.index(email[field])
        end = start + len(email[field])
        positions.append((start, end, field))

    return Example.from_dict(nlp.make_doc(text), {"entities": positions})


def train(emails):
    random.seed(42)
    fix_random_seed(42)

    nlp = spacy.blank("en")
    nlp.add_pipe("ner")

    examples = [create_example(nlp, email) for email in emails]
    optimizer = nlp.initialize(lambda: examples)

    for _ in range(ROUNDS):
        random.shuffle(examples)
        for batch in minibatch(examples, size=16):
            nlp.update(batch, sgd=optimizer, drop=0.3)

    return nlp


def extract(nlp, text):
    details = {"amount": None, "date": None, "merchant": None}

    for entity in nlp(clean_text(text)).ents:
        if details[entity.label_] is None:
            details[entity.label_] = entity.text

    return details


def test_on_new_senders(emails):
    correct = {"amount": 0, "date": 0, "merchant": 0}
    total = 0
    mistakes = []

    for sender in TEST_SENDERS:
        print(f"  Hiding {sender}...")
        nlp = train([email for email in emails if email["sender"] != sender])

        for email in emails:
            if email["sender"] != sender:
                continue

            total += 1
            details = extract(nlp, email["body"])

            for field in FIELDS:
                if details[field] == email[field]:
                    correct[field] += 1
                else:
                    mistakes.append((field, email[field], details[field], email["body"]))

    print("\nFound correctly:")
    for field in FIELDS:
        print(f"  {field}: {correct[field] / total:.1%}")

    print("\nSome mistakes:")
    for field, answer, found, body in random.sample(mistakes, min(4, len(mistakes))):
        print(f"  {field} should be '{answer}', spaCy said '{found}'")
        print(f"    {body}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    emails = load_emails()

    print("Testing on senders the model has not seen:")
    test_on_new_senders(emails)

    print("\nTraining the final model on all the emails...")
    nlp = train(emails)

    MODEL_FOLDER.parent.mkdir(exist_ok=True)
    nlp.to_disk(MODEL_FOLDER)
    print(f"Saved in {MODEL_FOLDER}")

    print("\nExample:")
    print(f"  {EXAMPLE}")
    print(f"  {extract(nlp, EXAMPLE)}")


if __name__ == "__main__":
    main()