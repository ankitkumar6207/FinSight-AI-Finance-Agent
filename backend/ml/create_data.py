import csv
import random
from pathlib import Path

random.seed(42)

OUTPUT_FILE = Path(__file__).parent / "data" / "emails.csv"

# How many emails we want of each type
COUNTS = {"transaction": 180, "refund": 80, "bill": 80, "promotion": 80, "other": 80}

# Made-up shop names, grouped by category
MERCHANTS = {
    "Food": ["Fresh Basket", "Spice Route Kitchen", "Daily Dairy", "Pizza Corner", "Green Leaf Cafe",
             "Biryani House", "Sunrise Bakery", "Chai Point Express", "Urban Grocers", "Noodle Bar"],
    "Shopping": ["Loom & Thread", "QK Retail", "Style Street", "Home Nest", "Gadget Galaxy",
                 "Shoe Planet", "Book Harbour", "Trend Cart", "Kids Corner", "Mega Mart"],
    "Travel": ["Metro Cabs", "SkyHop Airlines", "RailEasy", "City Fuel Station", "GoBus Travels",
               "Ride Now", "Hill View Hotel", "Airport Parking", "Bike Rentals", "Trip Planner"],
    "Subscription": ["StreamApp", "TuneBox", "CloudDrive", "FitPass", "News Daily Plus",
                     "Movie Club", "Code Academy", "Photo Vault", "Game Zone Pro", "Audio Reads"],
    "Bills": ["City Power", "Aqua Water Board", "FiberNet Broadband", "TeleOne Mobile", "Metro Gas",
              "Home Rent", "Safe Life Insurance", "Clean City Services", "Dish Connect", "Society Maintenance"],
    "Health": ["Care Pharmacy", "City Hospital", "Smile Dental", "Wellness Labs", "Eye Care Clinic",
               "Active Gym", "Health First", "MediQuick", "Yoga Studio", "Prime Diagnostics"],
}

# (label, subject, body) for each sender
TEMPLATES = {
    "alerts@northbank.example": [
        ("transaction", "Debit alert on your account", "Rs.{amount} has been debited from your account XX4417 on {date} towards {merchant}. Not you? Call us now."),
        ("transaction", "Transaction alert", "Dear customer, your debit card XX4417 was used for Rs.{amount} at {merchant} on {date}. Available balance is shown in the app."),
        ("transaction", "Money sent from your account", "You have transferred Rs.{amount} to {merchant} on {date}. Reference number {number}."),
        ("refund", "Amount credited back", "Rs.{amount} has been credited to your account XX4417 on {date} as a refund from {merchant}."),
        ("refund", "Reversal processed", "The payment to {merchant} was reversed. Rs.{amount} was returned to your account on {date}."),
        ("bill", "Payment due reminder", "Your {merchant} payment of Rs.{amount} is due on {date}. Please keep enough balance for auto debit."),
        ("bill", "Upcoming auto debit", "Rs.{amount} will be debited on {date} for {merchant}. No action is needed."),
        ("promotion", "A loan made for you", "You are pre-approved for a personal loan of up to Rs.{offer}. Apply today and get the money in your account."),
        ("promotion", "Special debit card offer", "Spend with your debit card and get Rs.{offer} cashback at {shop}. Offer valid this month only."),
        ("other", "Transaction failed", "Your transaction of Rs.{offer} at {shop} was declined. No money was debited from your account."),
        ("other", "Your one-time password", "{number} is your OTP for a transaction of Rs.{offer}. Do not share it with anyone."),
    ],
    "updates@crestbank.example": [
        ("transaction", "Card purchase confirmed", "Thank you for using Crest Bank. A purchase of INR {amount} was made at {merchant} on {date} with card ending 8821."),
        ("transaction", "Account activity", "INR {amount} spent on {date}. Merchant: {merchant}. If this was not done by you, block your card."),
        ("transaction", "Standing instruction executed", "As per your instruction, INR {amount} was paid to {merchant} on {date}."),
        ("refund", "Refund received", "Good news. A refund of INR {amount} from {merchant} was added to your account on {date}."),
        ("refund", "Dispute resolved", "Your dispute with {merchant} is closed. We have returned INR {amount} to you on {date}."),
        ("bill", "Your statement is ready", "Your bill for {merchant} has been generated. Total due: INR {amount}. Pay by {date} to avoid late fees."),
        ("bill", "Bill payment pending", "You have not paid {merchant} yet. INR {amount} is payable before {date}."),
        ("promotion", "Upgrade to our premium card", "Earn INR {offer} in rewards when you spend with the new premium card. No joining fee for selected customers."),
        ("promotion", "Festival savings", "Shop at {shop} with your Crest card and save up to INR {offer} on your purchase."),
        ("other", "New login to your account", "We noticed a new login to your account on {day}. If this was you, no action is needed."),
        ("other", "Payment could not be completed", "We could not process your payment of INR {offer} to {shop}. Your account was not charged."),
    ],
    "no-reply@payquick.example": [
        ("transaction", "Payment successful", "You paid ₹{amount} to {merchant} on {date} using UPI. UPI reference: {number}."),
        ("transaction", "Paid to {merchant}", "Hi, ₹{amount} sent successfully. To: {merchant}. When: {date}. Thanks for using PayQuick."),
        ("transaction", "Receipt from PayQuick", "Receipt. Paid to {merchant}. Total ₹{amount}. Paid on {date}. Order {number}."),
        ("refund", "Your refund is complete", "₹{amount} from {merchant} is back in your bank account. Completed on {date}."),
        ("refund", "Refund update", "{merchant} has refunded ₹{amount}. We sent it to your bank on {date}."),
        ("bill", "Bill due soon", "Hi, your {merchant} bill is here. Amount ₹{amount}, due date {date}. Pay it in the app."),
        ("bill", "Payment request", "{merchant} has requested ₹{amount} from you. Pay before {date}."),
        ("promotion", "You have a new reward", "Pay your friends and win up to ₹{offer}. Open PayQuick to claim your scratch card."),
        ("promotion", "Cashback is waiting", "Get ₹{offer} cashback when you pay at {shop} with PayQuick."),
        ("other", "Payment failed", "Your payment of ₹{offer} to {shop} did not go through. Any amount deducted will come back to you."),
        ("other", "Your weekly security tip", "Never share your UPI PIN. PayQuick will not ask you for it. Read our tips from {day}."),
    ],
    "service@zipcard.example": [
        ("transaction", "ZipCard used", "Your ZipCard ending 3302 was charged ₹{amount} by {merchant} on {date}."),
        ("transaction", "Subscription renewed", "{merchant} renewed your plan and charged ₹{amount} to your ZipCard on {date}."),
        ("transaction", "International purchase", "Purchase approved. Merchant {merchant}, value ₹{amount}, date {date}. Thank you for using ZipCard."),
        ("refund", "Credit on your ZipCard", "{merchant} issued a credit of ₹{amount} to your ZipCard on {date}. It will show in your next statement."),
        ("refund", "Cancelled order", "Your order with {merchant} was cancelled. ₹{amount} was put back on your card on {date}."),
        ("bill", "ZipCard payment reminder", "Reminder: ₹{amount} for {merchant} must be paid by {date}. Ignore this if you have already paid."),
        ("bill", "Your plan renews soon", "Your {merchant} plan will renew on {date}. You will be charged ₹{amount}."),
        ("promotion", "Convert your spends to EMI", "Turn purchases above ₹{offer} into easy EMIs. Low interest for a limited time."),
        ("promotion", "Weekend deal", "This weekend, use your ZipCard at {shop} and get a flat ₹{offer} off."),
        ("other", "Your card is on its way", "Your new ZipCard was sent on {day}. Tracking number {number}."),
        ("other", "Purchase declined", "A purchase of ₹{offer} at {shop} was declined because of a wrong PIN. You have not been charged."),
    ],
    "hello@onewallet.example": [
        ("transaction", "Wallet payment done", "Done! {merchant} got ₹{amount} from your wallet on {date}."),
        ("transaction", "You just paid with OneWallet", "₹{amount} was deducted from your wallet balance on {date} for {merchant}. Order number {number}."),
        ("transaction", "Order paid", "Your order at {merchant} is confirmed. You paid ₹{amount} on {date}."),
        ("refund", "Money is back in your wallet", "We added ₹{amount} back to your wallet on {date}. Reason: refund by {merchant}."),
        ("refund", "Return accepted", "{merchant} accepted your return. ₹{amount} reached your wallet on {date}."),
        ("bill", "Time to pay {merchant}", "Your {merchant} bill of ₹{amount} is waiting. Last date: {date}."),
        ("bill", "Autopay scheduled", "Autopay is set for {merchant}. ₹{amount} will leave your wallet on {date}."),
        ("promotion", "Add money and earn", "Add money to your wallet today and get ₹{offer} extra. Use code WALLET{number}."),
        ("promotion", "Big sale starts now", "The {shop} sale is live. Pay with OneWallet and save ₹{offer}."),
        ("other", "Complete your KYC", "Your wallet KYC will expire on {day}. Update your documents in the app."),
        ("other", "We received your complaint", "We are looking into your complaint number {number} about a payment of ₹{offer}. We will reply soon."),
    ],
}


def random_amount():
    amount = random.choice([random.randint(100, 999), random.randint(1000, 9999), random.randint(10000, 45000)])
    return random.choice([f"{amount}", f"{amount:,}", f"{amount:,}.00", f"{amount}.{random.randint(10, 99)}"])


def random_date():
    day = random.randint(1, 28)
    number, name = random.choice([("08", "Aug"), ("09", "Sep"), ("10", "Oct"), ("11", "Nov"), ("12", "Dec")])
    return random.choice([
        f"{day:02d}-{number}-2026",
        f"{day:02d}/{number}/26",
        f"{day} {name} 2026",
        f"{name} {day}, 2026",
    ])


def create_email(sender, label, subject, body):
    category = random.choice(list(MERCHANTS))
    merchant = random.choice(MERCHANTS[category])
    if random.random() < 0.3:
        merchant = merchant.upper()

    amount = random_amount()
    date = random_date()

    values = {
        "amount": amount,
        "date": date,
        "merchant": merchant,
        "offer": f"{random.randint(1, 400) * 50:,}",
        "shop": random.choice(MERCHANTS["Shopping"] + MERCHANTS["Food"]),
        "day": random_date(),
        "number": random.randint(100000, 999999),
    }

    has_details = label in ["transaction", "refund", "bill"]
    return {
        "sender": sender,
        "subject": subject.format(**values),
        "body": body.format(**values),
        "label": label,
        "amount": amount if has_details else "",
        "date": date if has_details else "",
        "merchant": merchant if has_details else "",
        "category": category if has_details else "",
    }


def main():
    emails = []
    used_bodies = set()

    for label, count in COUNTS.items():
        # Collect all templates for this label
        choices = []
        for sender, templates in TEMPLATES.items():
            for template_label, subject, body in templates:
                if template_label == label:
                    choices.append((sender, subject, body))

        created = 0
        while created < count:
            # Go through the templates one by one, so each is used equally
            sender, subject, body = choices[created % len(choices)]
            email = create_email(sender, label, subject, body)

            if email["body"] in used_bodies:
                continue

            used_bodies.add(email["body"])
            emails.append(email)
            created += 1

    random.shuffle(emails)

    OUTPUT_FILE.parent.mkdir(exist_ok=True)
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=emails[0].keys())
        writer.writeheader()
        writer.writerows(emails)

    print(f"Created {len(emails)} emails")
    for label, count in COUNTS.items():
        print(f"  {label}: {count}")


if __name__ == "__main__":
    main()