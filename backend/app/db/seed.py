import json
from app.db.connection import get_db

CATEGORIES = [
    {
        "name": "Groceries",
        "subcategories": ["Supermarket", "Warehouse", "Specialty"],
        "rules": ["SAFEWAY", "WEGMANS", "GIANT", "WHOLEFDS", "WHOLE FOODS", "H MART",
                  "TRADER JOE", "HARRIS TEETER", "PUBLIX", "KROGER", "ALDI", "LIDL"],
    },
    {
        "name": "Dining",
        "subcategories": ["Restaurants", "Fast Food", "Coffee"],
        "rules": ["TST*", "SQ *", "MCDONALD", "TACO", "PANERA", "DOMINO", "SUBWAY",
                  "CHIPOTLE", "UBER   *EATS", "DOORDASH", "GRUBHUB", "STARBUCKS",
                  "DUNKIN", "TIM HORTONS", "PARIS BAGUETTE", "KUNGFUTEA"],
    },
    {
        "name": "Shopping",
        "subcategories": ["Amazon", "Clothing", "Electronics", "General"],
        "rules": ["AMAZON MKTPL", "AMAZON.COM", "AMZ*", "AMZN", "AMAZON RETA",
                  "COSTCO", "TARGET", "WALMART", "WAL-MART", "BEST BUY", "MICHAELS",
                  "DSW", "BATH & BODY", "PRIMARK", "IKEA", "CRICUT"],
    },
    {
        "name": "Home",
        "subcategories": ["Mortgage", "Utilities", "Maintenance", "Furnishings"],
        "rules": ["WWP*", "HOME DEPOT", "LOWES", "DOMINION ENERGY", "PEPCO",
                  "MEADES HEATING", "PEST", "PRO MOW", "MY APPLIANCES"],
    },
    {
        "name": "Auto",
        "subcategories": ["Gas", "Insurance", "Maintenance", "Parking"],
        "rules": ["EXXON", "SUNOCO", "ESSO", "SHELL", "BP ", "CHEVRON",
                  "SOUTH LAKES AUTO", "COLPARK", "GEICO", "PROGRESSIVE"],
    },
    {
        "name": "Health",
        "subcategories": ["Insurance", "Pharmacy", "Medical", "Fitness"],
        "rules": ["CVS", "WALGREENS", "RITE AID", "VSI*RESTON", "SHOPPERS DRUG",
                  "RETINA", "MEDICAL", "DENTAL", "OPTOM"],
    },
    {
        "name": "Entertainment",
        "subcategories": ["Streaming", "Events", "Hobbies"],
        "rules": ["NETFLIX", "SPOTIFY", "APPLE ONE", "DISNEY+", "HBO", "HULU",
                  "GOOGLE *YOUTUBE", "SKATEQUEST", "TDC*WOLF TRAP", "EB *"],
    },
    {
        "name": "Travel",
        "subcategories": ["Flights", "Car Rentals", "Hotels"],
        "rules": ["UNITED ", "DELTA ", "AMERICAN AIR", "SOUTHWEST", "UBER   *TRIP",
                  "UBER CANADA", "LYFT", "VAL*", "HERTZ", "ENTERPRISE", "MARRIOTT",
                  "HILTON", "HYATT"],
    },
    {
        "name": "Services",
        "subcategories": ["Subscriptions", "Professional", "Banking Fees"],
        "rules": ["COMCAST", "XFINITY", "VERIZON", "AT&T", "WCI*", "ANNUAL MEMBERSHIP FEE",
                  "INTUIT", "TURBOTAX", "PAYPAL", "ADOBE", "DROPBOX", "ICLOUD"],
    },
    {
        "name": "Uncategorized",
        "subcategories": [],
        "rules": [],
        "protected": True,
    },
]

# Chase source_category → our category name
CHASE_CATEGORY_MAP = {
    "Groceries":        "Groceries",
    "Food & Drink":     "Dining",
    "Shopping":         "Shopping",
    "Gas":              "Auto",
    "Automotive":       "Auto",
    "Travel":           "Travel",
    "Entertainment":    "Entertainment",
    "Home":             "Home",
    "Health & Wellness":"Health",
    "Bills & Utilities":"Services",   # broad — rules refine further
    "Gifts & Donations":"Uncategorized",
    "Fees & Adjustments":"Services",
    "Education":        "Uncategorized",
    "Personal":         "Uncategorized",
}


def seed_categories(conn) -> None:
    cur = conn.cursor()
    for cat in CATEGORIES:
        protected = 1 if cat.get("protected") else 0
        rules_json = json.dumps(cat["rules"])
        cur.execute(
            "INSERT OR IGNORE INTO categories (name, parent_id, rules_json, protected) VALUES (?,?,?,?)",
            (cat["name"], None, rules_json, protected),
        )
        parent_id = cur.execute(
            "SELECT id FROM categories WHERE name=? AND parent_id IS NULL", (cat["name"],)
        ).fetchone()[0]
        for sub in cat["subcategories"]:
            cur.execute(
                "INSERT OR IGNORE INTO categories (name, parent_id, rules_json) VALUES (?,?,?)",
                (sub, parent_id, "[]"),
            )
    conn.commit()


def seed_accounts(conn) -> None:
    """Seed initial accounts only if no accounts exist yet."""
    existing = conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
    if existing > 0:
        return
    initial = [
        ("Chase Sapphire (Joint)", "0000", "credit",   "joint"),
        ("BofA Credit (Joint)",    "0000", "credit",   "joint"),
        ("Joint Checking 1",       "0000", "checking", "joint"),
        ("Joint Savings 1",        "0000", "savings",  "joint"),
        ("Amazon (Person 1)",      "0000", "amazon",   "joint"),
        ("Amazon (Person 2)",      "0000", "amazon",   "joint"),
    ]
    cur = conn.cursor()
    for nickname, last4, acct_type, owner in initial:
        cur.execute(
            "INSERT INTO accounts (nickname, last4, type, owner) VALUES (?,?,?,?)",
            (nickname, last4, acct_type, owner),
        )
    conn.commit()


def run_seed(conn) -> None:
    seed_categories(conn)
    seed_accounts(conn)
