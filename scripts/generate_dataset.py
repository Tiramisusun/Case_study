"""Create tables and seed the local Postgres with mock store-onboarding data.

Usage:
    python scripts/generate_dataset.py            # full dataset (100k+ site_applications)
    python scripts/generate_dataset.py --fixture   # small dataset (~100 rows) for fast tests
"""

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from faker import Faker

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import (
    FormType,
    Merchant,
    MerchantInfoForm,
    Product,
    Report,
    SiteApplication,
    SubmissionLog,
)

fake = Faker()

# Candidate cities to cluster site applications around, mimicking real demand
# concentration instead of uniform-random coordinates.
CITY_CENTERS = [
    ("Beijing", 39.9042, 116.4074),
    ("Shanghai", 31.2304, 121.4737),
    ("Shenzhen", 22.5431, 114.0579),
    ("Chengdu", 30.5728, 104.0668),
    ("Hangzhou", 30.2741, 120.1551),
]

PRODUCT_CATEGORIES = ["food", "retail", "electronics", "apparel", "home"]
REPORT_PERIODS = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05"]


def jittered_coordinate(lat, lng, spread=0.3):
    return lat + random.uniform(-spread, spread), lng + random.uniform(-spread, spread)


def seed(num_merchants: int, num_site_applications: int, if_empty: bool = False) -> None:
    Base.metadata.create_all(engine)
    session = SessionLocal()

    try:
        if if_empty and session.query(Merchant).count() > 0:
            print("Database already has data, skipping seed (--if-empty).")
            return

        merchants = [Merchant(name=fake.company()) for _ in range(num_merchants)]
        session.add_all(merchants)
        session.flush()

        # site_applications: the high-volume geo table, clustered around cities
        site_applications = []
        for _ in range(num_site_applications):
            merchant = random.choice(merchants)
            _, city_lat, city_lng = random.choice(CITY_CENTERS)
            lat, lng = jittered_coordinate(city_lat, city_lng)
            site_applications.append(
                SiteApplication(
                    merchant_id=merchant.id,
                    lat=lat,
                    lng=lng,
                    address=fake.address(),
                    status=random.choice(["pending", "approved", "rejected"]),
                )
            )
        session.add_all(site_applications)

        # smaller, realistic counts for the other 3 form types
        merchant_info_forms = [
            MerchantInfoForm(
                merchant_id=merchant.id,
                business_name=merchant.name,
                license_no=fake.bothify(text="LIC-########"),
                contact=fake.phone_number(),
                status=random.choice(["pending", "approved", "rejected"]),
            )
            for merchant in merchants
        ]
        session.add_all(merchant_info_forms)

        products = [
            Product(
                merchant_id=random.choice(merchants).id,
                name=fake.word().title() + " " + fake.word().title(),
                category=random.choice(PRODUCT_CATEGORIES),
                price=round(random.uniform(5, 500), 2),
            )
            for _ in range(num_merchants * 3)
        ]
        session.add_all(products)

        reports = [
            Report(
                merchant_id=merchant.id,
                period=period,
                metrics={
                    "orders": random.randint(0, 1000),
                    "revenue": round(random.uniform(0, 50000), 2),
                },
            )
            for merchant in merchants
            for period in REPORT_PERIODS
        ]
        session.add_all(reports)

        # submission_logs: one row per attempt across all 4 form types, mix of success/failure
        all_submissions = (
            [(FormType.site_application, sa.merchant_id) for sa in site_applications]
            + [(FormType.merchant_info, f.merchant_id) for f in merchant_info_forms]
            + [(FormType.product, p.merchant_id) for p in products]
            + [(FormType.report, r.merchant_id) for r in reports]
        )
        logs = []
        for form_type, merchant_id in all_submissions:
            success = random.random() > 0.05  # ~95% success rate
            logs.append(
                SubmissionLog(
                    form_type=form_type,
                    merchant_id=str(merchant_id),
                    success=success,
                    error_message=None if success else fake.sentence(),
                )
            )
        session.add_all(logs)

        session.commit()
        print(
            f"Seeded {num_merchants} merchants, {num_site_applications} site_applications, "
            f"{len(merchant_info_forms)} merchant_info_forms, {len(products)} products, "
            f"{len(reports)} reports, {len(logs)} submission_logs."
        )
    finally:
        session.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--fixture",
        action="store_true",
        help="generate a small fixture dataset (~100 rows) instead of the full 100k+ dataset",
    )
    parser.add_argument(
        "--if-empty",
        action="store_true",
        help="only seed if the database has no merchants yet (skip otherwise, avoids accumulation)",
    )
    args = parser.parse_args()

    if args.fixture:
        seed(num_merchants=20, num_site_applications=100, if_empty=args.if_empty)
    else:
        seed(num_merchants=2000, num_site_applications=100_000, if_empty=args.if_empty)
