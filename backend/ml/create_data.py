import csv
import random
from pathlib import Path

random.seed(42)

OUTPUT_FILE = Path(__file__).parent / "data" / "emails.csv"

# How many emails we want of each type
COUNTS = {"transaction": 800, "refund": 400, "bill": 350, "promotion": 400, "other": 550}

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

# Small shops and people paid by UPI. The category can't be guessed from the name
MERCHANTS["Other"] = [
    "ASHOK GENERAL STORE", "LAKSHMI ENTERPRISES", "SRI SAI TRADERS", "Asha Verma", "RAVI KUMAR DAS",
    "Imran Shaikh", "GEETA DEVI", "NEW BHARAT STORES", "KAVERI TECH PRIVATE LIMITED", "MOHAN LAL",
]

GREETINGS = ["", "", "Dear Customer, ", "Dear Sir/Madam, ", "Hi, ", "Hey Neha, ", "Hi Arjun, ", "Greetings! "]

# Added to every type of email, so words like OTP in a footer mean nothing to the model
FOOTERS = [
    "",
    " If this was not you, call us on 1800 000 0000 immediately.",
    " Never share your OTP, PIN, CVV or password with anyone. We will never ask for them.",
    " This is an automated email. Please do not reply. Regards, Customer Care Team",
    " For any help, write to help@support.example © 2026 All rights reserved.",
    " If you have not done this transaction, report it now. Do not share your OTP or card details."
    " This is a system generated message. Warm regards, Your Bank",
    " Terms and conditions apply. Download our app. Follow us for updates. Privacy policy.",
]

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

    # Realistic senders added in Phase 3, written like real bank, shopping and travel emails
    "alerts@lotusbank.example": [
        ("transaction", "INR {amount} was debited from your account", "INR {amount} was debited from your A/c no. XX0417. Date: {date} Info: UPI/P2M/{rrn}/{merchant}"),
        ("transaction", "Debit alert for your account", "A debit of INR {amount} has happened in your A/c no. XX0417 on {date} at {time}. Transaction details: UPI/P2A/{rrn}/{merchant}/Bank."),
        ("transaction", "Amount debited", "Amount: INR {amount} Date and time: {date}, {time} IST Account: XX0417 Details: POS/{merchant}/{rrn}"),
        ("refund", "INR {amount} was credited to your account", "INR {amount} was credited to your A/c no. XX0417 on {date} at {time}. Info: REFUND/{rrn}/{merchant}"),
        ("bill", "Credit card statement is generated", "The statement for your card XX0417 is here. Total payment due INR {amount}. Payee: {merchant}. Pay on or before {date}."),
        ("promotion", "Pre-approved loan offer", "Get a pre-approved loan of up to INR {offer} credited to your account in minutes. Apply in the app."),
        ("other", "Successful login", "You have logged in to internet banking on {day} at {time}. Your last login was on a known device."),
        ("other", "Account statement", "Your account statement is attached to this email. Open it with the password you use for statements."),
        ("other", "Transaction failed", "Your UPI transaction of INR {offer} to {shop} has failed. If the amount was debited, it will be returned. Ref {rrn}."),
    ],
    "care@riverbank.example": [
        ("transaction", "You have done a UPI txn", "Rs.{amount} is debited from your account ending 5521 towards VPA pay{number}@okriver ({merchant}) on {date}. UPI transaction reference no.: {rrn}."),
        ("transaction", "Account update", "We wish to inform you that Rs. {amount} is debited from your account **5521 on {date} for a payment to {merchant}."),
        ("transaction", "Fund transfer done", "You have transferred Rs {amount} to {merchant} by NEFT on {date}. The reference number is {rrn}."),
        ("refund", "Account credited", "Rs. {amount} is credited to your account **5521 on {date} by {merchant} towards a refund. Ref no. {rrn}."),
        ("bill", "Standing instruction notice", "Rs. {amount} will be debited from your account on {date} for {merchant}. Keep enough balance."),
        ("promotion", "Offers for you", "Use your River Bank card and get up to Rs {offer} off on flights, food and shopping. View all offers."),
        ("other", "OTP for your payment", "{number} is your OTP to pay Rs {offer} at {shop}. It is valid for 5 minutes."),
        ("other", "Profile updated", "The mobile number in your bank profile was changed on {day}. Visit a branch if you did not ask for this."),
        ("other", "Payment declined", "We could not complete your card payment of Rs {offer} at {shop} on {day}. Your card has not been charged."),
    ],
    "hello@quickpay.example": [
        ("transaction", "Payment of ₹{amount} successful", "You've paid ₹{amount} to {merchant} RRN {rrn} from your account on {date}. See all your payments in the app."),
        ("transaction", "Sent ₹{amount}", "₹{amount} sent to {merchant} RRN: {rrn} Date: {date} Status: Successful"),
        ("transaction", "Payment receipt", "Paid to {merchant} UPI Ref {rrn} Amount ₹{amount} Date {date} From: Savings account"),
        ("refund", "Refund received", "You've got a refund of ₹{amount} from {merchant} RRN {rrn} on {date}. It is now in your account."),
        ("bill", "Payment due", "Your {merchant} payment of ₹{amount} is due on {date}. Pay now to avoid extra charges."),
        ("promotion", "Win rewards", "Make a UPI payment today and stand a chance to win ₹{offer}. Rewards are credited every week."),
        ("other", "Request expired", "{shop} asked you for ₹{offer}. The request has expired and no money was paid."),
        ("other", "New features", "Our app has a new look. Update it to see your payments and account in one place."),
    ],
    "cards@peakcard.example": [
        ("transaction", "Card transaction alert", "Your Peak credit card ending 7745 was used for a payment of Rs {amount} at {merchant} on {date} at {time}."),
        ("transaction", "Spend alert", "Rs. {amount} spent on your Peak card 7745 at {merchant} on {date}. Available limit is shown in the app."),
        ("transaction", "Credit card used", "Thanks for using your Peak card. Transaction amount: INR {amount} Merchant name: {merchant} Date: {date} Time: {time}"),
        ("refund", "Refund on your card", "A refund of Rs {amount} from {merchant} has been posted to your Peak card 7745 on {date}."),
        ("bill", "Your card statement", "Total amount due for {merchant}: Rs {amount}. Minimum due can be paid by {date}. View statement."),
        ("promotion", "Spend and earn", "Spend Rs {offer} on your Peak card this month and earn bonus points. Cashback is credited in 60 days."),
        ("promotion", "Convert to EMI", "Pay for your big purchases in small parts. EMIs start from Rs {offer}. Know more."),
        ("other", "Limit changed", "The limit on your Peak card was changed to Rs {offer} on {day}, as you asked."),
    ],
    "orders@bigbazaar24.example": [
        ("transaction", "Order placed", "Thanks for shopping with us. Order ID OD{rrn}. Seller: {merchant}. Order total: ₹{amount}. Paid online on {date}. Track your order in the app. Return within 7 days."),
        ("transaction", "Your order receipt", "Receipt for order {rrn}. Order date: {date}. Item price, taxes and delivery. Total: ₹{amount}. Sold by {merchant}. Need help? Visit our help page."),
        ("refund", "Refund completed", "Great news! The refund for your return {rrn} is complete. Refund amount: ₹{amount}. Seller: {merchant}. Refunded on {date}. View return details."),
        ("refund", "We have sent your refund", "₹{amount} for your {merchant} order has been refunded on {date}. Return ID {rrn}. Banks may take a few days to show it."),
        ("bill", "Complete your payment", "Your {merchant} order {rrn} is waiting. Pay ₹{amount} by {date} or it will be cancelled."),
        ("promotion", "Sale is live", "Up to 70% off on shoes, clothes and more. Extra ₹{offer} off with code SAVE{number}. Shop now. Unsubscribe"),
        ("promotion", "Picked for you", "New styles you may like. See what is trending this week. Free delivery on your next order. Unsubscribe"),
        ("other", "Out for delivery", "Your order {rrn} from {shop} is out for delivery and will reach you by {day}. Keep your phone near you."),
        ("other", "Return requested", "We have your return request {rrn} for the {shop} order. Pickup is planned on {day}. The refund starts after pickup."),
        ("other", "How was your order?", "Your order from {shop} arrived on {day}. Tell us how it was. It takes one minute."),
    ],
    "tickets@gotrip.example": [
        ("transaction", "Your ticket is booked", "Booking confirmed with {merchant}. Booking ID {rrn}. Bengaluru to Chennai, seat 14. Total fare paid: Rs. {amount} on {date}. Carry an ID card."),
        ("transaction", "Payment received for your trip", "We have received Rs. {amount} from you for {merchant} on {date}. PNR {number}. Your e-ticket is attached."),
        ("refund", "Cancellation refund", "Your ticket with {merchant} is cancelled. Refund of Rs. {amount} was made on {date}. Booking ID {rrn}."),
        ("bill", "Hold your fare", "Your fare with {merchant} is on hold. Pay Rs. {amount} before {date} to confirm the seat."),
        ("promotion", "Weekend trips", "Buses and flights from Rs. {offer}. Book this weekend and save more with bank offers. Unsubscribe"),
        ("other", "Trip reminder", "Your trip starts on {day}. Boarding begins at {time}. Reach 30 minutes early. PNR {number}."),
    ],
    "receipts@appmarket.example": [
        ("transaction", "Your order receipt from App Market", "Thank you. You bought an item from {merchant} on App Market. Order number: {rrn} Order date: {date} Item Price Total: ₹{amount} Payment method: UPI"),
        ("transaction", "Subscription receipt", "Your {merchant} subscription on App Market was renewed on {date}. Total charged: ₹{amount} including tax. Manage subscriptions at any time."),
        ("refund", "Your refund", "Your refund for {merchant} is processed. Amount: ₹{amount} Date: {date} Order number: {rrn}"),
        ("bill", "Subscription renews soon", "Your {merchant} subscription renews on {date} for ₹{amount}. Cancel before that day if you do not want it."),
        ("promotion", "Deals this week", "Games and apps at a lower price. Get ₹{offer} off your next purchase. See deals."),
        ("other", "Subscription cancelled", "You cancelled your {shop} subscription. You can use it until {day}. You will not be charged again."),
    ],
    "news@socialhub.example": [
        ("promotion", "New ideas for you", "We found {number} new ideas you might love. See more like this. Unsubscribe"),
        ("promotion", "Free credits", "Start your free trial and get ₹{offer} in credits. No card needed. Unsubscribe"),
        ("other", "Security alert", "A new sign-in to your account was noticed on {day}. If it was you, you do not need to do anything."),
        ("other", "Policy update", "We are updating our terms on {day}. Nothing changes in how you use your account."),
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
        f"{day:02d}-{number}-26",
        f"{day:02d}/{number}/2026",
        f"{day:02d} {name} 2026",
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
        "rrn": random.randint(100000000000, 999999999999),
        "time": f"{random.randint(1, 23):02d}:{random.randint(0, 59):02d}:{random.randint(0, 59):02d}",
    }

    has_details = label in ["transaction", "refund", "bill"]
    return {
        "sender": sender,
        "subject": subject.format(**values),
        "body": random.choice(GREETINGS) + body.format(**values) + random.choice(FOOTERS),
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

            # spaCy needs to know exactly where each answer is, so it must appear only once
            answers = [email["amount"], email["date"], email["merchant"]]
            if any(answer and email["body"].count(answer) != 1 for answer in answers):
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