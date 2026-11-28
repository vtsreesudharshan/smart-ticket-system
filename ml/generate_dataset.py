"""
Generates a synthetic, labelled support-ticket dataset (data/tickets_dataset.csv).

Why synthetic? No public dataset matches this exact 5-category / 3-priority schema.
Each ticket is built from realistic sentence templates, and priority is derived from
urgency cues (outage, charged twice, locked out ...) with a little label noise so the
model must generalise rather than memorise.

Run:  python ml/generate_dataset.py
"""
import random
from pathlib import Path
import pandas as pd

random.seed(42)

PRODUCTS = ["dashboard", "mobile app", "API", "checkout page", "reports module",
            "login page", "export tool", "notification service", "web portal", "sync feature"]

CATEGORIES = {
    "Technical Issue": {
        "core": [
            "The {p} keeps crashing when I open it",
            "I am getting a 500 error on the {p}",
            "The {p} is not loading and shows a blank screen",
            "Our {p} is extremely slow and times out",
            "There is a bug in the {p}, the data is not saving",
            "The {p} throws an exception after the latest update",
            "File upload fails with an error message in the {p}",
            "The {p} freezes and I have to restart the application",
            "Integration with the {p} stopped working suddenly",
            "Page keeps showing a server error when I use the {p}",
        ],
        "high": ["The whole system is down", "This is blocking our production environment",
                 "We are losing data because of this", "Critical outage affecting all users"],
        "low": ["Minor glitch, not urgent", "Small display issue when resizing the window",
                "Cosmetic bug in the {p}"],
    },
    "Billing": {
        "core": [
            "I was charged twice for my subscription this month",
            "My invoice shows the wrong amount",
            "I need a refund for an unused plan",
            "The payment failed but money was deducted from my card",
            "Please update the billing address on my invoice",
            "I did not receive my receipt for the last payment",
            "Why was I billed for the premium plan? I am on the basic plan",
            "Can you explain the extra tax charge on my invoice",
            "My credit card was declined when renewing my subscription",
            "I want to cancel my subscription and stop future charges",
        ],
        "high": ["Money was deducted twice and I need it refunded immediately",
                 "Unauthorized charge on my card, urgent",
                 "Our payment is failing and service will be suspended"],
        "low": ["Just curious about the invoice format",
                "Would like a copy of last year's invoice when possible"],
    },
    "Account Access": {
        "core": [
            "I cannot log in to my account",
            "I forgot my password and the reset email never arrives",
            "My account is locked after too many login attempts",
            "Two factor authentication code is not working",
            "I want to change the email address linked to my account",
            "Please deactivate my old user account",
            "I am unable to access my profile, it says permission denied",
            "My login keeps redirecting back to the sign in page",
            "I need to add a new team member with admin access",
            "The verification link for my account has expired",
        ],
        "high": ["I am completely locked out and have a deadline today",
                 "Suspect someone hacked my account, urgent",
                 "Whole team cannot log in right now"],
        "low": ["Would like to update my display name sometime",
                "Not urgent, want to change my profile picture"],
    },
    "Feature Request": {
        "core": [
            "It would be great if the {p} supported dark mode",
            "Please add an option to export data to Excel from the {p}",
            "Can you add a bulk edit feature to the {p}",
            "I would love to see integration with Slack",
            "Suggestion: add keyboard shortcuts to the {p}",
            "Please consider adding multi language support",
            "A scheduled report feature would be really useful",
            "It would help if the {p} had customizable filters",
            "Feature request: allow custom roles and permissions",
            "Could you add an option to sort by date in the {p}",
        ],
        "high": ["This feature is critical for our upcoming contract renewal",
                 "We will have to switch vendors if this is not added soon"],
        "low": ["Just a nice to have idea", "No rush, only a suggestion for the future"],
    },
    "General Query": {
        "core": [
            "How do I get started with the {p}",
            "What are your support hours",
            "Where can I find the documentation for the {p}",
            "Do you offer a student discount",
            "Can you tell me more about your pricing plans",
            "Is there a training webinar available for new users",
            "What is the difference between the basic and premium plans",
            "How can I contact the sales team",
            "Do you have a mobile version of the {p}",
            "Is my data stored in the European region",
        ],
        "high": ["Need this information urgently for a meeting in one hour"],
        "low": ["Just wondering, no hurry", "Whenever you get a chance, thanks"],
    },
}

CLOSERS = ["Please help.", "Thanks in advance.", "Looking forward to your reply.",
           "Kindly assist.", "Let me know what you need from my side.", "", "", ""]
URGENT_EXTRAS = ["This is urgent.", "Please respond ASAP.", "Need immediate help.", "This is critical."]


def make_ticket(category: str) -> dict:
    spec = CATEGORIES[category]
    p = random.choice(PRODUCTS)
    roll = random.random()
    if roll < 0.28:          # High
        opener = random.choice(spec["high"]).format(p=p)
        text = f"{opener}. {random.choice(spec['core']).format(p=p)}. {random.choice(URGENT_EXTRAS)}"
        priority = "High"
    elif roll < 0.55:        # Low
        text = f"{random.choice(spec['core']).format(p=p)}. {random.choice(spec['low']).format(p=p)}"
        priority = "Low"
    else:                    # Medium
        text = f"{random.choice(spec['core']).format(p=p)}. {random.choice(CLOSERS)}"
        priority = "Medium"
    # Feature requests / general queries are rarely Medium+ by default (realistic prior)
    if category in ("Feature Request", "General Query") and priority == "Medium" and random.random() < 0.5:
        priority = "Low"
    # 4% label noise so the model cannot simply memorise the rules
    if random.random() < 0.04:
        priority = random.choice(["Low", "Medium", "High"])
    return {"text": text.strip(), "category": category, "priority": priority}


def main(rows_per_category: int = 300):
    rows = [make_ticket(c) for c in CATEGORIES for _ in range(rows_per_category)]
    df = pd.DataFrame(rows).sample(frac=1, random_state=42).reset_index(drop=True)
    out = Path(__file__).resolve().parent.parent / "data" / "tickets_dataset.csv"
    df.to_csv(out, index=False)
    print(f"Saved {len(df)} rows -> {out}")
    print(df["category"].value_counts().to_string())
    print(df["priority"].value_counts().to_string())


if __name__ == "__main__":
    main()
