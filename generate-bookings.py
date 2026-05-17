import csv
import random
import os
from datetime import date, timedelta

random.seed(42)

N_TOTAL       = 5000
PCT_CLEAN     = 0.88
PCT_DATE_BUG  = 0.07
PCT_HONEY_BUG = 0.05

PACKAGE_TYPES = ["Standard", "Business", "Honeymoon", "Family", "Adventure"]
DESTINATIONS  = ["Zurich", "Lucerne", "Interlaken", "Geneva", "Bern",
                 "Paris", "Rome", "Barcelona", "Lisbon", "Amsterdam"]
AIRLINES      = ["British Airways", "Lufthansa", "Swiss Air", "KLM", "Air France"]


def rand_date(start: date, end: date) -> date:
    return start + timedelta(days=random.randint(0, (end - start).days))


def fmt_iso(d: date) -> str:
    return d.strftime("%Y-%m-%d")


def clean_row(i: int) -> dict:
    wedding_date = rand_date(date(2025, 1, 1), date(2026, 12, 31))
    travel_date  = wedding_date + timedelta(days=random.randint(1, 30))
    booking_date = wedding_date - timedelta(days=random.randint(30, 180))
    return {
        "booking_id"    : f"BKG{i:05d}",
        "booking_date"  : fmt_iso(booking_date),
        "travel_date"   : fmt_iso(travel_date),
        "wedding_date"  : fmt_iso(wedding_date),
        "package_type"  : random.choice(PACKAGE_TYPES),
        "destination"   : random.choice(DESTINATIONS),
        "airline"       : random.choice(AIRLINES),
        "price_gbp"     : round(random.uniform(800, 12000), 2),
        "num_passengers": random.randint(1, 4),
        "bug_type"      : "CLEAN",
    }


def date_format_bug_row(i: int) -> dict:
    row = clean_row(i)
    base = rand_date(date(2025, 3, 1), date(2026, 6, 30))
    while base.day > 12:
        base = rand_date(date(2025, 3, 1), date(2026, 6, 30))
    swapped = date(base.year, base.day, base.month)
    row["booking_date"] = fmt_iso(swapped)
    row["bug_type"]     = "BUG_DATE_FMT"
    return row


def honeymoon_bug_row(i: int) -> dict:
    row = clean_row(i)
    wedding_date = rand_date(date(2025, 1, 1), date(2026, 6, 30))
    travel_date  = wedding_date + timedelta(days=random.randint(150, 180))
    booking_date = wedding_date - timedelta(days=random.randint(30, 180))
    row["package_type"] = "Honeymoon"
    row["wedding_date"] = fmt_iso(wedding_date)
    row["travel_date"]  = fmt_iso(travel_date)
    row["booking_date"] = fmt_iso(booking_date)
    row["bug_type"]     = "BUG_HONEYMOON"
    return row


def generate(n: int = N_TOTAL) -> list[dict]:
    n_clean = int(n * PCT_CLEAN)
    n_date  = int(n * PCT_DATE_BUG)
    n_honey = n - n_clean - n_date
    rows = (
        [clean_row(i)           for i in range(1, n_clean + 1)] +
        [date_format_bug_row(i) for i in range(n_clean + 1, n_clean + n_date + 1)] +
        [honeymoon_bug_row(i)   for i in range(n_clean + n_date + 1, n + 1)]
    )
    random.shuffle(rows)
    return rows


def main():
    os.makedirs("data", exist_ok=True)
    rows = generate()
    fieldnames = [
        "booking_id", "booking_date", "travel_date", "wedding_date",
        "package_type", "destination", "airline", "price_gbp",
        "num_passengers", "bug_type",
    ]
    with open("data/bookings_raw.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()