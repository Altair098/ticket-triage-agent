"""
Generates a synthetic customer support ticket dataset.

This project does not use a live support desk export. Real ticket datasets
(Kaggle, Zendesk trial) either lack matching knowledge-base documents or
require live API access this environment cannot reach. Tickets below are
authored to reflect realistic phrasing and category distribution for a
mid-size SaaS support queue, with a held-out test split for evaluation.
"""

import csv
import random

random.seed(42)

CATEGORIES = {
    "account_access": [
        "I can't log into my account, it keeps saying my password is wrong even after I reset it.",
        "Locked out of my account after too many failed login attempts. Need help getting back in.",
        "The password reset email never arrived. Can you resend it or reset it manually?",
        "My account shows 'suspended' when I try to log in but I never got a reason why.",
        "Two-factor authentication code isn't being sent to my phone, I can't access my account.",
        "I changed my email address and now I can't log in with either the old or new one.",
        "Getting 'invalid credentials' even though I'm sure I'm typing the right password.",
        "My session keeps logging me out every few minutes, is something wrong with my account?",
        "I need to reset my password but the reset link in the email is expired.",
        "Can you unlock my account, I think it got flagged for suspicious activity by mistake.",
        "I forgot the email I signed up with and can't find a way to recover my account.",
        "Login page just spins and never lets me in, tried three different browsers.",
    ],
    "billing": [
        "I was charged twice for my subscription this month, can you refund the duplicate?",
        "My card was charged but my account still shows as unpaid, please check.",
        "I cancelled my plan last week but got billed again today.",
        "Can you explain why my invoice this month is higher than usual?",
        "I want to downgrade my plan but I'm not sure how it affects my current billing cycle.",
        "The discount code I used at signup wasn't applied to my invoice.",
        "I need an itemized receipt for my last payment for expense reporting.",
        "My payment failed but I have sufficient funds, not sure why it's being declined.",
        "I'd like to switch from monthly to annual billing, will I get a prorated credit?",
        "There's a charge on my card from you that I don't recognize.",
        "How do I update my billing address and VAT number on file?",
        "I was charged in the wrong currency, can this be corrected?",
    ],
    "technical_issue": [
        "The dashboard has been throwing a 500 error every time I try to load my reports.",
        "File uploads keep failing at random points, no error message shown.",
        "The API is returning inconsistent results for the same query, is there an outage?",
        "Integration with our CRM stopped syncing two days ago with no error logs.",
        "Export to CSV produces a corrupted file that won't open in Excel.",
        "The mobile app crashes immediately after opening the settings page.",
        "Webhooks aren't firing anymore even though the endpoint is confirmed working.",
        "Search results are returning stale data that doesn't match the current dataset.",
        "The bulk import tool times out on files larger than 5MB.",
        "SSO login redirects to an error page after successful authentication with our IdP.",
        "Notifications stopped sending entirely as of this morning.",
        "The rate limit seems to be triggering far earlier than what's documented.",
    ],
    "feature_request": [
        "It would help a lot if we could bulk-edit tags instead of one at a time.",
        "Any plans to add dark mode to the dashboard?",
        "Could you add support for exporting reports directly to Google Sheets?",
        "We'd like the ability to set custom roles beyond admin and viewer.",
        "Please consider adding a way to schedule recurring reports by email.",
        "It would be great to have an audit log of who changed what and when.",
        "Can you add keyboard shortcuts for common actions in the editor?",
        "We need multi-language support for the customer-facing widget.",
        "Would love an option to white-label the client-facing portal.",
        "Requesting an undo option for accidental bulk deletions.",
    ],
    "general_inquiry": [
        "What's the difference between the Pro and Business plans?",
        "Do you offer a discount for nonprofit organizations?",
        "Is there a limit on how many team members I can add?",
        "What are your support hours and response time targets?",
        "Do you have an API rate limit, and where is it documented?",
        "Can I try the Business plan before committing to an annual contract?",
        "Where can I find your data processing agreement for compliance review?",
        "Is there a mobile app available for iOS and Android?",
        "How do I add a new team member to my workspace?",
        "What regions do you have data centers in?",
        "Do you integrate with Slack for notifications?",
        "Where can I download past invoices?",
    ],
}

URGENCY_HINTS = {
    "account_access": "high",
    "billing": "medium",
    "technical_issue": "high",
    "feature_request": "low",
    "general_inquiry": "low",
}

OPENERS = [
    "", "Hi, ", "Hello team, ", "Hey, ", "Quick question - ", "Hi there, ",
    "Support request: ", "Hi, hope you can help. ",
]

CLOSERS = [
    "", " Thanks.", " Appreciate the help.", " Let me know.",
    " This is a bit urgent for us.", " Thanks in advance.",
]


def augment(text, n_variants):
    seen = {text}
    variants = []
    attempts = 0
    while len(variants) < n_variants and attempts < n_variants * 10:
        attempts += 1
        opener = random.choice(OPENERS)
        closer = random.choice(CLOSERS)
        body = text[0].lower() + text[1:] if opener else text
        variant = f"{opener}{body}{closer}".strip()
        if variant not in seen:
            seen.add(variant)
            variants.append(variant)
    return [text] + variants


def build_rows(variants_per_template=6):
    rows = []
    ticket_id = 1000
    for category, templates in CATEGORIES.items():
        for template in templates:
            for text in augment(template, variants_per_template):
                ticket_id += 1
                urgency = URGENCY_HINTS[category]
                if random.random() < 0.15:
                    levels = ["low", "medium", "high"]
                    urgency = random.choice(levels)
                rows.append({
                    "ticket_id": ticket_id,
                    "text": text,
                    "true_category": category,
                    "true_urgency": urgency,
                })
    random.shuffle(rows)
    return rows


def main():
    rows = build_rows()
    split_idx = int(len(rows) * 0.8)
    train_rows = rows[:split_idx]
    test_rows = rows[split_idx:]

    for name, subset in [("train", train_rows), ("test", test_rows)]:
        path = f"data/tickets_{name}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["ticket_id", "text", "true_category", "true_urgency"])
            writer.writeheader()
            writer.writerows(subset)
        print(f"wrote {len(subset)} rows to {path}")


if __name__ == "__main__":
    main()
