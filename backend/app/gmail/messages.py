import base64
from datetime import datetime, timezone
from email.utils import parseaddr

import requests
from bs4 import BeautifulSoup

MESSAGES_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages"
MAX_TEXT = 5000


def find_message_ids(access_token, query):
    headers = {"Authorization": f"Bearer {access_token}"}
    params = {"q": query, "maxResults": 500}
    ids = []

    # Gmail sends the results in pages, so we ask until there are no more
    while True:
        response = requests.get(MESSAGES_URL, headers=headers, params=params, timeout=20)
        response.raise_for_status()
        data = response.json()

        ids.extend(message["id"] for message in data.get("messages", []))
        if "nextPageToken" not in data:
            return ids
        params["pageToken"] = data["nextPageToken"]


def get_message(access_token, gmail_id):
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.get(f"{MESSAGES_URL}/{gmail_id}", headers=headers, timeout=20)
    response.raise_for_status()
    return response.json()


def find_part(part, mime_type):
    # An email can have parts inside parts, so this function calls itself
    if part.get("mimeType") == mime_type and part.get("body", {}).get("data"):
        data = part["body"]["data"] + "=="
        return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")

    for child in part.get("parts", []):
        text = find_part(child, mime_type)
        if text:
            return text
    return None


def get_text(payload):
    html = find_part(payload, "text/html")

    if html:
        page = BeautifulSoup(html, "html.parser")
        for tag in page(["style", "script", "head"]):
            tag.decompose()
        text = page.get_text("\n")
    else:
        text = find_part(payload, "text/plain") or ""

    # Keep the lines, so we can read "Merchant Name:" and the shop below it
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return "\n".join(line for line in lines if line)[:MAX_TEXT]


def read_message(message):
    headers = {}
    for header in message["payload"].get("headers", []):
        headers[header["name"].lower()] = header["value"]

    # "AJIO <refund@ajio.com>" becomes "AJIO" and "refund@ajio.com"
    sender_name, sender = parseaddr(headers.get("from", ""))

    return {
        "gmail_id": message["id"],
        "message_id": headers.get("message-id", "")[:1000] or None,
        "sender": sender.lower()[:320],
        "sender_name": sender_name.strip(),
        "subject": headers.get("subject", ""),
        "received_at": datetime.fromtimestamp(int(message["internalDate"]) / 1000, timezone.utc),
        "text": get_text(message["payload"]),
    }