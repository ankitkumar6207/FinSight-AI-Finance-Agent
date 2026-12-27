import csv
import random
from pathlib import Path

random.seed(42)

OUTPUT_FILE = Path(__file__).parent / "data" / "emails.csv"

# How many emails we want of each type
COUNTS = {"transaction": 360, "refund": 160, "bill": 160, "promotion": 160, "other": 160}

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

    # Senders added in Step 4B, to teach the model more writing styles
    "alerts@unitybank.example": [
        ("transaction", "Txn alert", "Txn alert: INR {amount} spent at {merchant} on {date} from a/c ending 9054."),
        ("transaction", "Account debited", "Your a/c ending 9054 is debited by INR {amount} on {date}. Info: {merchant}."),
        ("transaction", "Card swipe alert", "Card swiped at {merchant} for INR {amount} on {date}. Call us if this was not you."),
        ("refund", "Refund initiated", "Refund of INR {amount} by {merchant} was initiated and credited to a/c ending 9054 on {date}."),
        ("refund", "Amount returned", "Amount returned to source account: INR {amount}. From: {merchant}. Date: {date}."),
        ("bill", "Amount payable", "INR {amount} is payable to {merchant}. Due date is {date}. Late payment may attract charges."),
        ("bill", "Scheduled payment", "A payment of INR {amount} to {merchant} is scheduled for {date}. Keep your account funded."),
        ("promotion", "Low interest loan for you", "Get a home loan at a low interest rate. Save INR {offer} on processing fees if you apply this week."),
        ("promotion", "Exclusive card benefits", "Enjoy lounge access and vouchers worth INR {offer} with your new credit card. Apply now."),
        ("other", "Txn not completed", "Txn of INR {offer} at {shop} was unsuccessful due to low balance. Your account has not been debited."),
        ("other", "Verification code", "Use {number} as the verification code to approve INR {offer}. It is valid for ten minutes."),
    ],
    "info@swiftpay.example": [
        ("transaction", "Money sent", "₹{amount} is on its way to {merchant}. Sent on {date} from your linked bank account."),
        ("transaction", "Payment to {merchant}", "Your payment to {merchant} went through on {date}. Amount: ₹{amount}."),
        ("transaction", "Payment confirmation", "We confirm your payment of ₹{amount} at {merchant} dated {date}. Transaction ID {number}."),
        ("refund", "You got a refund", "You got ₹{amount} back from {merchant} on {date}. Check your bank balance."),
        ("refund", "Failed order refunded", "Your order at {merchant} failed, so we refunded ₹{amount} on {date}."),
        ("bill", "Your bill has arrived", "New bill from {merchant}: ₹{amount}. Last day to pay is {date}."),
        ("bill", "Do not miss your due date", "Only a few days left. Pay ₹{amount} to {merchant} by {date}."),
        ("promotion", "Invite and earn", "Invite a friend to SwiftPay and both of you earn ₹{offer}. The more you invite, the more you earn."),
        ("promotion", "Lucky draw", "Make three payments this week for a chance to win ₹{offer} in our lucky draw."),
        ("other", "Payment is pending", "Your payment of ₹{offer} to {shop} is still pending. We will tell you when the status changes."),
        ("other", "Bank account linked", "A new bank account was linked to your SwiftPay profile on {day}. Contact us if this was not you."),
    ],
    "care@metrocredit.example": [
        ("transaction", "Credit card transaction", "A transaction of Rs {amount} was made on your MetroCredit card at {merchant} on {date}."),
        ("transaction", "Your card was charged", "{merchant} has charged Rs {amount} to your MetroCredit card. Transaction date: {date}."),
        ("transaction", "Contactless payment", "Tap and pay used at {merchant}. Rs {amount} was billed to your card on {date}."),
        ("refund", "Refund posted to your card", "Rs {amount} was refunded by {merchant} and posted to your card account on {date}."),
        ("refund", "Merchant credit received", "We received a merchant credit of Rs {amount} from {merchant} on {date}. Your outstanding is now lower."),
        ("bill", "Minimum amount due", "The amount due for {merchant} is Rs {amount}. Please pay on or before {date}."),
        ("bill", "Upcoming charge", "{merchant} will charge Rs {amount} to your card on {date}. Cancel before that date if you do not want it."),
        ("promotion", "Increase your credit limit", "You can now increase your credit limit by Rs {offer}. Reply YES to accept this offer."),
        ("promotion", "Dining delights", "Eat out at {shop} and save Rs {offer} with your MetroCredit card every weekend."),
        ("other", "Transaction not approved", "We did not approve a transaction of Rs {offer} at {shop} for your safety. Nothing was charged."),
        ("other", "Card settings changed", "International use was turned off for your card on {day}. You can change this in the app."),
    ],
    "orders@shopsquare.example": [
        ("transaction", "Order confirmed", "Thanks for your order. {merchant} received your payment of ₹{amount} on {date}. Order ID {number}."),
        ("transaction", "Invoice from {merchant}", "Invoice {number}. Sold by {merchant}. Grand total ₹{amount}, paid on {date}."),
        ("transaction", "Thank you for shopping", "You bought items from {merchant} worth ₹{amount} on {date}. Your payment was successful."),
        ("refund", "Your refund has been processed", "We have processed your refund of ₹{amount} for the {merchant} order on {date}."),
        ("refund", "Item returned", "We got your returned item from {merchant}. ₹{amount} was sent back to your payment method on {date}."),
        ("bill", "Payment needed for your order", "Your {merchant} order is on hold. Please pay ₹{amount} by {date} to confirm it."),
        ("bill", "Membership renewal", "Your {merchant} membership ends on {date}. Renewal amount: ₹{amount}."),
        ("promotion", "Price drop alert", "Prices dropped at {shop}. Save as much as ₹{offer} on items you viewed."),
        ("promotion", "Coupon inside", "Here is a coupon worth ₹{offer} for your next order at {shop}. Hurry, it expires soon."),
        ("other", "Your order has shipped", "Your {shop} order {number} has shipped and should arrive by {day}."),
        ("other", "Payment unsuccessful", "Your payment of ₹{offer} for the {shop} order did not succeed. Please try another method."),
    ],
    "notify@bluebank.example": [
        ("transaction", "BlueBank alert: money out", "Money out: Rs. {amount}. To: {merchant}. On: {date}. Account ending 6178."),
        ("transaction", "Auto payment completed", "Your auto payment to {merchant} was completed on {date}. Rs. {amount} was taken from your account."),
        ("transaction", "Online payment made", "You made an online payment of Rs. {amount} to {merchant} on {date} through BlueBank."),
        ("refund", "BlueBank alert: money in", "Money in: Rs. {amount}. Refund from: {merchant}. On: {date}. Account ending 6178."),
        ("refund", "Chargeback completed", "Your chargeback against {merchant} was successful. Rs. {amount} was given back to you on {date}."),
        ("bill", "Bill reminder", "Your {merchant} bill is unpaid. Rs. {amount} should be paid by {date}."),
        ("bill", "Mandate notice", "As per your mandate, {merchant} will collect Rs. {amount} from your account on {date}."),
        ("promotion", "Save more with a fixed deposit", "Open a fixed deposit of Rs. {offer} or more and earn a higher interest rate."),
        ("promotion", "Insurance offer", "Protect your family with cover starting at Rs. {offer} a year. Limited period offer."),
        ("other", "Payment returned", "Your payment of Rs. {offer} to {shop} was rejected by the bank. The money stayed in your account."),
        ("other", "Password changed", "Your BlueBank password was changed on {day}. If you did not do this, contact us."),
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