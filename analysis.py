"""
routes/analysis.py – POST /analyze (ad-hoc) + GET /insights
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query

from database import reviews_col, analysis_col
from models.schemas import (
    AnalyzeRequest, AnalyzeResponse,
    InsightsOut, SentimentCounts, ProductInsight, ReviewOut,
)
from services.nlp_service import analyse_text
from utils.auth_utils import get_current_user

router = APIRouter(prefix="/api", tags=["Analysis"])


# ── POST /analyze ─────────────────────────────────────────────────────────────

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_ad_hoc(
    payload: AnalyzeRequest,
    _: dict = Depends(get_current_user),
):
    """Analyse text on-the-fly without persisting to DB."""
    return analyse_text(payload.text, payload.language)


# ── GET /insights ─────────────────────────────────────────────────────────────

@router.get("/insights", response_model=InsightsOut)
async def get_insights(
    days: int = Query(30, ge=1, le=365, description="Look-back window in days"),
    _: dict = Depends(get_current_user),
):
    rev_col = reviews_col()
    ana_col = analysis_col()

    since = datetime.now(timezone.utc) - timedelta(days=days)
    rev_filter = {"timestamp": {"$gte": since}}

    # ── Load all reviews in window ─────────────────────────────────────────
    all_reviews: list[dict] = []
    async for doc in rev_col.find(rev_filter).sort("timestamp", -1):
        all_reviews.append(doc)

    review_ids = [r["review_id"] for r in all_reviews]

    # ── Load matching analyses ─────────────────────────────────────────────
    analyses: dict[str, dict] = {}
    async for doc in ana_col.find({"review_id": {"$in": review_ids}}):
        analyses[doc["review_id"]] = doc

    # ── Overall sentiment counts ───────────────────────────────────────────
    overall = SentimentCounts()
    for rid in review_ids:
        a = analyses.get(rid)
        if a:
            s = a["sentiment"]
            if s == "positive":   overall.positive += 1
            elif s == "negative": overall.negative += 1
            else:                 overall.neutral  += 1

    # ── Per-product aggregation ────────────────────────────────────────────
    product_data: dict[str, dict] = defaultdict(lambda: {
        "total": 0,
        "sentiments": {"positive": 0, "negative": 0, "neutral": 0},
        "confidence_sum": 0.0,
        "ratings": [],
    })

    for rev in all_reviews:
        p = rev.get("product", "Unknown")
        a = analyses.get(rev["review_id"])
        pd = product_data[p]
        pd["total"] += 1
        if rev.get("rating"):
            pd["ratings"].append(rev["rating"])
        if a:
            s = a["sentiment"]
            pd["sentiments"][s] = pd["sentiments"].get(s, 0) + 1
            pd["confidence_sum"] += a.get("confidence", 0.0)

    product_insights: list[ProductInsight] = []
    for prod, pd in product_data.items():
        avg_conf   = pd["confidence_sum"] / pd["total"] if pd["total"] else 0
        avg_rating = sum(pd["ratings"]) / len(pd["ratings"]) if pd["ratings"] else None
        product_insights.append(ProductInsight(
            product=prod,
            total=pd["total"],
            sentiments=SentimentCounts(**pd["sentiments"]),
            avg_confidence=round(avg_conf, 4),
            avg_rating=round(avg_rating, 2) if avg_rating else None,
        ))

    product_insights.sort(key=lambda x: x.total, reverse=True)

    # ── Top positive / negative reviews ───────────────────────────────────
    def _rev_out(doc: dict) -> ReviewOut:
        return ReviewOut(
            review_id=doc["review_id"],
            text=doc["text"],
            product=doc["product"],
            language=doc.get("language", "en"),
            rating=doc.get("rating"),
            timestamp=doc["timestamp"],
        )

    top_positive = [
        _rev_out(r) for r in all_reviews
        if analyses.get(r["review_id"], {}).get("sentiment") == "positive"
    ][:5]

    top_negative = [
        _rev_out(r) for r in all_reviews
        if analyses.get(r["review_id"], {}).get("sentiment") == "negative"
    ][:5]

    # ── Daily trend ────────────────────────────────────────────────────────
    trend_map: dict[str, dict] = defaultdict(
        lambda: {"positive": 0, "negative": 0, "neutral": 0}
    )
    for rev in all_reviews:
        date_key = rev["timestamp"].strftime("%Y-%m-%d")
        a        = analyses.get(rev["review_id"])
        if a:
            trend_map[date_key][a["sentiment"]] += 1

    recent_trend = [
        {"date": d, **counts}
        for d, counts in sorted(trend_map.items())
    ]

    return InsightsOut(
        total_reviews=len(all_reviews),
        overall=overall,
        products=product_insights[:10],
        top_positive=top_positive,
        top_negative=top_negative,
        recent_trend=recent_trend,
    )
