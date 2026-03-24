#!/usr/bin/env python3
"""
seed_data.py – Populate sentiment_db with a representative sample dataset.

Usage:
    python seed_data.py                    # uses localhost:27017
    MONGODB_URL=mongodb://... python seed_data.py
"""
import asyncio
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
import random

from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DB_NAME   = "sentiment_db"

# ---------------------------------------------------------------------------
REVIEWS = [
    # Positive – Electronics
    ("AirPods Pro", "Incredible sound quality! Noise cancellation is top-notch. Battery lasts all day.", 5.0, "en"),
    ("AirPods Pro", "Great product, very comfortable fit. Worth every penny.", 4.5, "en"),
    ("Samsung TV 4K", "Picture quality is stunning. Setup was easy and delivery was on time.", 5.0, "en"),
    ("Samsung TV 4K", "Brilliant display. The smart features work flawlessly.", 4.0, "en"),
    ("MacBook Air M2", "Blazing fast performance and battery life is exceptional.", 5.0, "en"),

    # Negative – Electronics
    ("AirPods Pro", "One earbud stopped working after a week. Very disappointing.", 1.0, "en"),
    ("Samsung TV 4K", "Remote stopped responding after 2 days. Customer service was unhelpful.", 1.5, "en"),
    ("MacBook Air M2", "Overpriced for what you get. The keyboard feels cheap.", 2.0, "en"),

    # Positive – Fashion
    ("Nike Air Max", "Super comfortable running shoes. Delivery was faster than expected.", 5.0, "en"),
    ("Levi's Jeans 501", "Perfect fit, durable material, great value for money.", 4.5, "en"),
    ("Zara Jacket", "Stylish and warm. Great quality for the price.", 4.0, "en"),

    # Negative – Fashion
    ("Nike Air Max", "Sole came off after only 3 runs. Terrible quality control.", 1.0, "en"),
    ("Levi's Jeans 501", "Sizing is way off. Runs very small, no return label included.", 2.0, "en"),

    # Positive – Home
    ("Dyson V12", "Best vacuum I've ever owned. Lightweight and incredibly powerful.", 5.0, "en"),
    ("Instant Pot Duo", "Life-changing kitchen gadget. Cooks everything perfectly.", 5.0, "en"),

    # Negative – Home
    ("Dyson V12", "Expensive and the attachment clips break easily. Expected better.", 2.0, "en"),

    # Sarcasm examples
    ("AirPods Pro", "Oh sure, 'premium audio' if your idea of premium is cutting out every 5 minutes. Amazing!", 1.0, "en"),
    ("Samsung TV 4K", "Wonderful product. Stopped working on day 3. Best $800 I've ever wasted!", 1.5, "en"),

    # Multilingual
    ("Nike Air Max", "Très confortable, livraison rapide, je recommande vivement!", 5.0, "fr"),
    ("Dyson V12", "Sehr leistungsstärker Staubsauger. Schnelle Lieferung, gute Verpackung.", 4.5, "de"),
    ("Instant Pot Duo", "Excelente producto. Llegó antes de lo esperado y funciona perfecto.", 5.0, "es"),
    ("MacBook Air M2", "Prodotto fantastico, qualità costruttiva impeccabile e batteria eccellente.", 5.0, "it"),

    # Neutral
    ("Samsung TV 4K", "It's fine. Does what it says. Nothing special.", 3.0, "en"),
    ("Zara Jacket", "Average quality. Looks good but not sure about durability yet.", 3.0, "en"),
    ("Instant Pot Duo", "Arrived in good condition. Still figuring out how to use it.", 3.0, "en"),
]

DEMO_USER = {
    "user_id":   "demo-user-seed-001",
    "username":  "demo",
    "email":     "demo@example.com",
    "hashed_pw": "$2b$12$hkr3bBu.p.mH3OJHGOYCoOlBh1vHvOUAIJ6Kq7yFRYFXXXXXXXXXX",  # placeholder
    "created_at": datetime.now(timezone.utc),
}


async def seed():
    print(f"Connecting to {MONGO_URL} …")
    client = AsyncIOMotorClient(MONGO_URL)
    db     = client[DB_NAME]

    # ── Ensure demo user ──────────────────────────────────────────────────────
    if not await db["users"].find_one({"user_id": DEMO_USER["user_id"]}):
        await db["users"].insert_one(DEMO_USER)
        print("  ✓ Demo user created.")
    else:
        print("  ✓ Demo user exists, skipping.")

    # ── Check for existing reviews ────────────────────────────────────────────
    existing = await db["reviews"].count_documents({})
    if existing >= len(REVIEWS):
        print(f"  ✓ {existing} reviews already present, skipping seed.")
        client.close()
        return

    # ── Insert reviews + analysis results ────────────────────────────────────
    # Import NLP lazily so the script can run without GPU dependencies installed
    try:
        import sys, os
        sys.path.insert(0, os.path.dirname(__file__))
        from services.nlp_service import analyse_text, build_analysis_doc
        nlp_available = True
        print("  ✓ NLP service loaded, running real analysis …")
    except Exception as exc:
        print(f"  ⚠ NLP not available ({exc}), using synthetic labels …")
        nlp_available = False

    now        = datetime.now(timezone.utc)
    inserted   = 0
    review_ops = []
    analysis_ops = []

    for i, (product, text, rating, lang) in enumerate(REVIEWS):
        review_id = str(uuid.uuid4())
        ts        = now - timedelta(days=random.randint(0, 29), hours=random.randint(0, 23))

        review_ops.append({
            "review_id": review_id,
            "text":      text,
            "product":   product,
            "language":  lang,
            "rating":    rating,
            "timestamp": ts,
            "user_id":   DEMO_USER["user_id"],
        })

        if nlp_available:
            try:
                ana = analyse_text(text, lang)
                analysis_ops.append(build_analysis_doc(review_id, ana))
            except Exception as exc:
                print(f"    ⚠ NLP failed for review {i}: {exc}")
                analysis_ops.append(_synthetic_analysis(review_id, rating, lang, ts))
        else:
            analysis_ops.append(_synthetic_analysis(review_id, rating, lang, ts))

        inserted += 1
        print(f"  [{i+1}/{len(REVIEWS)}] {product[:20]:20s} {rating}★  {lang}", end='\r')

    print()

    if review_ops:
        await db["reviews"].insert_many(review_ops, ordered=False)
    if analysis_ops:
        await db["analysis_results"].insert_many(analysis_ops, ordered=False)

    print(f"\n✅ Seeded {inserted} reviews into '{DB_NAME}'.")
    client.close()


def _synthetic_analysis(review_id, rating, lang, ts):
    """Fallback: infer sentiment from star rating."""
    if rating >= 4:
        sentiment, conf = "positive", 0.88
    elif rating <= 2:
        sentiment, conf = "negative", 0.85
    else:
        sentiment, conf = "neutral",  0.65

    return {
        "review_id":   review_id,
        "sentiment":   sentiment,
        "confidence":  conf,
        "label_scores": {
            "POSITIVE": conf if sentiment == "positive" else 1 - conf,
            "NEGATIVE": conf if sentiment == "negative" else 1 - conf,
        },
        "aspects":     [],
        "sarcasm_flag": False,
        "language":    lang,
        "analysed_at": ts,
    }


if __name__ == "__main__":
    asyncio.run(seed())
