"""
routes/reviews.py – CRUD for reviews with pagination, search, filter
"""
from __future__ import annotations

import math
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Depends, Query, status

from database import reviews_col, analysis_col
from models.schemas import (
    ReviewCreate, ReviewOut, ReviewWithAnalysis,
    AnalysisOut, PaginatedReviews, AspectSentiment, Sentiment,
)
from services.nlp_service import analyse_text, build_analysis_doc
from utils.auth_utils import get_current_user

router = APIRouter(prefix="/api/reviews", tags=["Reviews"])


# ── Helper: serialise MongoDB doc ─────────────────────────────────────────────

def _review_out(doc: dict) -> ReviewOut:
    return ReviewOut(
        review_id=doc["review_id"],
        text=doc["text"],
        product=doc["product"],
        language=doc.get("language", "en"),
        rating=doc.get("rating"),
        timestamp=doc["timestamp"],
    )


def _analysis_out(doc: dict) -> AnalysisOut:
    return AnalysisOut(
        review_id=doc["review_id"],
        sentiment=Sentiment(doc["sentiment"]),
        confidence=doc["confidence"],
        label_scores=doc.get("label_scores", {}),
        aspects=[
            AspectSentiment(**a) for a in doc.get("aspects", [])
        ],
        sarcasm_flag=doc.get("sarcasm_flag", False),
        language=doc.get("language", "en"),
        analysed_at=doc["analysed_at"],
    )


# ── POST /add-review ──────────────────────────────────────────────────────────

@router.post("/add-review", response_model=ReviewWithAnalysis, status_code=201)
async def add_review(
    payload: ReviewCreate,
    current: dict = Depends(get_current_user),
):
    review_id = str(uuid.uuid4())
    now       = datetime.now(timezone.utc)

    # Run NLP
    analysis  = analyse_text(payload.text, payload.language)

    review_doc = {
        "review_id": review_id,
        "text":      payload.text,
        "product":   payload.product,
        "language":  analysis.language,
        "rating":    payload.rating,
        "timestamp": now,
        "user_id":   current["user_id"],
    }
    analysis_doc = build_analysis_doc(review_id, analysis)

    await reviews_col().insert_one(review_doc)
    await analysis_col().insert_one(analysis_doc)

    return ReviewWithAnalysis(
        **_review_out(review_doc).model_dump(),
        analysis=_analysis_out(analysis_doc),
    )


# ── GET /reviews ──────────────────────────────────────────────────────────────

@router.get("/reviews", response_model=PaginatedReviews)
async def list_reviews(
    page:       int   = Query(1, ge=1),
    page_size:  int   = Query(10, ge=1, le=100),
    product:    str   = Query(None),
    sentiment:  str   = Query(None),
    search:     str   = Query(None),
    _: dict = Depends(get_current_user),
):
    rev_col  = reviews_col()
    ana_col  = analysis_col()

    # Build filter for reviews collection
    rev_filter: dict = {}
    if product:
        rev_filter["product"] = {"$regex": product, "$options": "i"}
    if search:
        rev_filter["$text"] = {"$search": search}

    # Build filter for analysis collection (sentiment filter)
    ana_ids: set | None = None
    if sentiment:
        cursor = ana_col.find({"sentiment": sentiment}, {"review_id": 1})
        ana_ids = {d["review_id"] async for d in cursor}
        if not ana_ids:
            return PaginatedReviews(total=0, page=page, page_size=page_size, pages=0, items=[])
        rev_filter["review_id"] = {"$in": list(ana_ids)}

    total = await rev_col.count_documents(rev_filter)
    pages = math.ceil(total / page_size) if total else 0
    skip  = (page - 1) * page_size

    cursor = rev_col.find(rev_filter).sort("timestamp", -1).skip(skip).limit(page_size)
    items: list[ReviewWithAnalysis] = []

    async for doc in cursor:
        ana_doc = await ana_col.find_one({"review_id": doc["review_id"]})
        rwa     = ReviewWithAnalysis(
            **_review_out(doc).model_dump(),
            analysis=_analysis_out(ana_doc) if ana_doc else None,
        )
        items.append(rwa)

    return PaginatedReviews(
        total=total, page=page, page_size=page_size, pages=pages, items=items
    )


# ── GET /reviews/{review_id} ──────────────────────────────────────────────────

@router.get("/reviews/{review_id}", response_model=ReviewWithAnalysis)
async def get_review(review_id: str, _: dict = Depends(get_current_user)):
    doc = await reviews_col().find_one({"review_id": review_id})
    if not doc:
        raise HTTPException(404, "Review not found.")
    ana_doc = await analysis_col().find_one({"review_id": review_id})
    return ReviewWithAnalysis(
        **_review_out(doc).model_dump(),
        analysis=_analysis_out(ana_doc) if ana_doc else None,
    )


# ── DELETE /reviews/{review_id} ───────────────────────────────────────────────

@router.delete("/reviews/{review_id}", status_code=204)
async def delete_review(review_id: str, current: dict = Depends(get_current_user)):
    doc = await reviews_col().find_one({"review_id": review_id})
    if not doc:
        raise HTTPException(404, "Review not found.")
    if doc.get("user_id") != current["user_id"]:
        raise HTTPException(403, "Not authorised to delete this review.")
    await reviews_col().delete_one({"review_id": review_id})
    await analysis_col().delete_one({"review_id": review_id})
