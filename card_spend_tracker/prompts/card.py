CARD_CHOICES = [
    ("amex", "Amex"),
    ("discover", "Discover"),
    ("bofa travel", "BofA Travel"),
    ("bofa credit", "BofA Credit"),
    ("bofa savings", "BofA Savings"),
    ("citi", "Citi"),
    ("apple", "Apple"),
]


def normalize_card_name(raw: str) -> str:
    text = str(raw).strip().lower()
    aliases = {
        "amex": "Amex",
        "american express": "Amex",
        "discover": "Discover",
        "bofa travel": "BofA Travel",
        "bofa travel card": "BofA Travel",
        "bofa credit": "BofA Credit",
        "bofa credit card": "BofA Credit",
        "bofa savings": "BofA Savings",
        "bofa savings account": "BofA Savings",
        "citi": "Citi",
        "citi bank": "Citi",
        "apple": "Apple",
        "apple card": "Apple",
    }
    return aliases.get(text, text.title())


def prompt_for_card() -> str:
    print("Select a card:")
    for index, (value, label) in enumerate(CARD_CHOICES, start=1):
        print(f"{index}. {label}")

    while True:
        choice = input("Enter the number or name of the card: ").strip()
        if not choice:
            continue
        try:
            if choice.isdigit():
                selected = CARD_CHOICES[int(choice) - 1][1]
                return selected
        except (IndexError, ValueError):
            pass

        normalized = normalize_card_name(choice)
        if normalized in {label for _, label in CARD_CHOICES}:
            return normalized
        print("Please choose one of the supported cards.")
