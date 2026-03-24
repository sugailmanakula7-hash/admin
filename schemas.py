"""
models/schemas.py – Pydantic v2 request/response models
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, Field, EmailStr, field_validator
import uuid


# ── Enums ─────────────────────────────────────────────────────────────────────

class Sentiment(str, Enum):
    positive = "positive"
    negative = "negative"
    neutral  = "neutral"


# ── Auth ──────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=30)
    email: EmailStr
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    user_id: str
    username: str
    email: str
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ── Reviews ───────────────────────────────────────────────────────────────────

class ReviewCreate(BaseModel):
    text: str = Field(..., min_length=5, max_length=5000)
    product: str = Field(..., min_length=1, max_length=120)
    language: Optional[str] = None   # auto-detected if omitted
    rating: Optional[float] = Field(None, ge=1, le=5)

    @field_validator("text")
    @classmethod
    def strip_text(cls, v: str) -> str:
        return v.strip()


class ReviewOut(BaseModel):
    review_id: str
    text: str
    product: str
    language: str
    rating: Optional[float]
    timestamp: datetime


class ReviewWithAnalysis(ReviewOut):
    analysis: Optional[AnalysisOut] = None


# ── Analysis ──────────────────────────────────────────────────────────────────

class AspectSentiment(BaseModel):
    aspect: str
    sentiment: Sentiment
    score: float


class AnalysisOut(BaseModel):
    review_id: str
    sentiment: Sentiment
    confidence: float
    label_scores: Dict[str, float]
    aspects: List[AspectSentiment]
    sarcasm_flag: bool
    language: str
    analysed_at: datetime


# ── Analyze request (ad-hoc, without saving) ─────────────────────────────────

class AnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=3, max_length=5000)
    language: Optional[str] = None


class AnalyzeResponse(BaseModel):
    sentiment: Sentiment
    confidence: float
    label_scores: Dict[str, float]
    aspects: List[AspectSentiment]
    sarcasm_flag: bool
    language: str
    preprocessed_text: str


# ── Insights / analytics ──────────────────────────────────────────────────────

class SentimentCounts(BaseModel):
    positive: int = 0
    negative: int = 0
    neutral:  int = 0


class ProductInsight(BaseModel):
    product: str
    total: int
    sentiments: SentimentCounts
    avg_confidence: float
    avg_rating: Optional[float]


class InsightsOut(BaseModel):
    total_reviews: int
    overall: SentimentCounts
    products: List[ProductInsight]
    top_positive: List[ReviewOut]
    top_negative: List[ReviewOut]
    recent_trend: List[Dict[str, Any]]   # [{date, positive, negative, neutral}]


# ── Pagination wrapper ────────────────────────────────────────────────────────

class PaginatedReviews(BaseModel):
    total: int
    page: int
    page_size: int
    pages: int
    items: List[ReviewWithAnalysis]
