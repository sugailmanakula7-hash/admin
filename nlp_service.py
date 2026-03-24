"""
services/nlp_service.py – HuggingFace DistilBERT sentiment pipeline
                          + aspect-level scoring + language detection
"""
from __future__ import annotations

import logging
from typing import Optional
from datetime import datetime, timezone

from transformers import pipeline, Pipeline
from langdetect import detect, LangDetectException

from config import get_settings
from models.schemas import (
    AnalyzeResponse, AnalysisOut, AspectSentiment, Sentiment
)
from utils.nlp_utils import (
    preprocess, extract_aspects, detect_sarcasm,
    get_sentiment_from_label
)

logger   = logging.getLogger(__name__)
settings = get_settings()

# ---------------------------------------------------------------------------
# Singleton model loader
# ---------------------------------------------------------------------------
_pipeline: Pipeline | None = None


def get_pipeline() -> Pipeline:
    global _pipeline
    if _pipeline is None:
        logger.info("Loading NLP model: %s …", settings.model_name)
        _pipeline = pipeline(
            "text-classification",
            model=settings.model_name,
            return_all_scores=True,
            truncation=True,
            max_length=512,
        )
        logger.info("NLP model loaded successfully.")
    return _pipeline


# ---------------------------------------------------------------------------
# Language detection
# ---------------------------------------------------------------------------

def detect_language(text: str) -> str:
    try:
        return detect(text)
    except LangDetectException:
        return "en"


# ---------------------------------------------------------------------------
# Aspect-level sentiment scoring
# ---------------------------------------------------------------------------

def score_aspects(aspects_raw: list, pipe: Pipeline) -> list[AspectSentiment]:
    """Run the model on each extracted aspect snippet."""
    result = []
    for item in aspects_raw:
        snippet = item["snippet"]
        if len(snippet) < 5:
            continue
        try:
            raw = pipe(snippet)[0]   # list of {label, score}
            scores = {r["label"].upper(): r["score"] for r in raw}
            pos_score = scores.get("POSITIVE", 0.5)
            neg_score = scores.get("NEGATIVE", 0.5)

            if pos_score > 0.62:
                sent, conf = Sentiment.positive, pos_score
            elif neg_score > 0.62:
                sent, conf = Sentiment.negative, neg_score
            else:
                sent, conf = Sentiment.neutral, max(pos_score, neg_score)

            result.append(AspectSentiment(
                aspect=item["aspect"],
                sentiment=sent,
                score=round(conf, 4),
            ))
        except Exception as exc:
            logger.warning("Aspect scoring failed for '%s': %s", item["aspect"], exc)
    return result


# ---------------------------------------------------------------------------
# Main analysis entry point
# ---------------------------------------------------------------------------

def analyse_text(text: str, language: Optional[str] = None) -> AnalyzeResponse:
    """
    Full NLP analysis pipeline:
      1. Language detection
      2. Text preprocessing
      3. Sentiment classification (DistilBERT)
      4. Aspect extraction + scoring
      5. Sarcasm detection
    """
    pipe = get_pipeline()

    # 1. Language
    lang = language or detect_language(text)

    # 2. Pre-process for aspect / sarcasm (keep original for model)
    preprocessed = preprocess(text)

    # 3. Sentiment (run on original text – preserves context for BERT)
    raw_scores: list[dict] = pipe(text[:512])[0]   # single call
    scores_map = {r["label"].upper(): round(r["score"], 4) for r in raw_scores}

    pos = scores_map.get("POSITIVE", 0.0)
    neg = scores_map.get("NEGATIVE", 0.0)
    top_label = "POSITIVE" if pos >= neg else "NEGATIVE"
    top_score = max(pos, neg)

    sentiment_str, confidence = get_sentiment_from_label(top_label, top_score)
    sentiment = Sentiment(sentiment_str)

    # 4. Aspects
    aspects_raw    = extract_aspects(text)
    aspect_results = score_aspects(aspects_raw, pipe)

    # 5. Sarcasm
    sarcasm = detect_sarcasm(text)
    if sarcasm and sentiment == Sentiment.positive:
        # Flip confidence down to reflect uncertainty
        confidence = max(0.5, confidence - 0.15)

    return AnalyzeResponse(
        sentiment=sentiment,
        confidence=round(confidence, 4),
        label_scores=scores_map,
        aspects=aspect_results,
        sarcasm_flag=sarcasm,
        language=lang,
        preprocessed_text=preprocessed,
    )


def build_analysis_doc(review_id: str, analysis: AnalyzeResponse) -> dict:
    """Convert AnalyzeResponse into a MongoDB-ready dict."""
    return {
        "review_id":   review_id,
        "sentiment":   analysis.sentiment.value,
        "confidence":  analysis.confidence,
        "label_scores": analysis.label_scores,
        "aspects":     [a.model_dump() for a in analysis.aspects],
        "sarcasm_flag": analysis.sarcasm_flag,
        "language":    analysis.language,
        "analysed_at": datetime.now(timezone.utc),
    }
