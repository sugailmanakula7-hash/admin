"""
utils/nlp_utils.py – text pre-processing, aspect extraction, sarcasm detection
"""
import re
import string
from typing import List, Dict, Tuple

# ---------------------------------------------------------------------------
# Minimal stopword list (avoids NLTK download in container)
# ---------------------------------------------------------------------------
STOPWORDS = {
    "i","me","my","myself","we","our","ours","ourselves","you","your","yours",
    "yourself","yourselves","he","him","his","himself","she","her","hers",
    "herself","it","its","itself","they","them","their","theirs","themselves",
    "what","which","who","whom","this","that","these","those","am","is","are",
    "was","were","be","been","being","have","has","had","having","do","does",
    "did","doing","a","an","the","and","but","if","or","because","as","until",
    "while","of","at","by","for","with","about","against","between","into",
    "through","during","before","after","above","below","to","from","up","down",
    "in","out","on","off","over","under","again","further","then","once","here",
    "there","when","where","why","how","all","both","each","few","more","most",
    "other","some","such","no","nor","not","only","own","same","so","than",
    "too","very","s","t","can","will","just","don","should","now","d","ll",
    "m","o","re","ve","y","ain","aren","couldn","didn","doesn","hadn","hasn",
    "haven","isn","ma","mightn","mustn","needn","shan","shouldn","wasn",
    "weren","won","wouldn",
}

# ---------------------------------------------------------------------------
# Aspect keyword mapping
# ---------------------------------------------------------------------------
ASPECT_KEYWORDS: Dict[str, List[str]] = {
    "price": [
        "price","cost","expensive","cheap","affordable","value","worth","money",
        "budget","overpriced","pricey","deal","discount","fee","rate",
    ],
    "quality": [
        "quality","durable","sturdy","fragile","broken","strong","weak","build",
        "material","craftsmanship","finish","texture","premium","poor","excellent",
        "defective","flimsy","robust","reliable","solid",
    ],
    "delivery": [
        "delivery","shipping","arrived","late","fast","slow","package","courier",
        "dispatch","tracking","damaged","on time","delay","quick","prompt",
        "packaging","wrapped","transit",
    ],
    "customer_service": [
        "service","support","staff","helpful","rude","response","refund","return",
        "complaint","assist","team","agent","representative","polite",
    ],
    "usability": [
        "easy","difficult","use","user","interface","setup","install","intuitive",
        "confusing","simple","complex","learn","instructions","manual",
    ],
}

# ---------------------------------------------------------------------------
# Sarcasm signals
# ---------------------------------------------------------------------------
SARCASM_PATTERNS = [
    r"\bsure\b.*\bgreat\b",
    r"\bthanks\b.*\bnothing\b",
    r"\bwow\b.*\bamazing\b.*!{2,}",   # over-enthusiastic
    r"\breally\b.*\bwonderful\b",
    r"\bjust\b.*\bperfect\b",
    r"(oh|oh wow|great|wonderful).*\byeah\b",
    r"\b(not|never)\b.{0,30}\b(disappoint|fail|break)\b",
    r"(best|worst).*(ever|always|every time)",
]

SARCASM_REGEX = re.compile("|".join(SARCASM_PATTERNS), re.IGNORECASE)

# Contrast signal: strong positive words paired with very negative rating context
POSITIVE_WORDS = {"love", "great", "excellent", "amazing", "fantastic", "perfect", "best"}
NEGATIVE_WORDS = {"terrible", "awful", "horrible", "worst", "disgusting", "pathetic"}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def preprocess(text: str) -> str:
    """Lowercase, remove punctuation (keep apostrophes), strip stopwords."""
    text = text.lower()
    # Remove URLs
    text = re.sub(r"https?://\S+|www\.\S+", "", text)
    # Remove HTML tags
    text = re.sub(r"<[^>]+>", "", text)
    # Remove punctuation except apostrophes
    text = text.translate(str.maketrans("", "", string.punctuation.replace("'", "")))
    # Tokenise, remove stopwords
    tokens = [t for t in text.split() if t and t not in STOPWORDS]
    return " ".join(tokens)


def extract_aspects(text: str) -> List[Dict]:
    """
    Simple keyword-in-text aspect extraction.
    Returns list of {aspect, snippet} dicts.
    Each aspect appears at most once.
    """
    text_lower = text.lower()
    found: Dict[str, str] = {}

    for aspect, keywords in ASPECT_KEYWORDS.items():
        for kw in keywords:
            idx = text_lower.find(kw)
            if idx != -1:
                # Extract surrounding snippet (±40 chars)
                start = max(0, idx - 40)
                end   = min(len(text), idx + len(kw) + 40)
                snippet = text[start:end].strip()
                found[aspect] = snippet
                break   # only need one keyword per aspect

    return [{"aspect": asp, "snippet": snip} for asp, snip in found.items()]


def detect_sarcasm(text: str) -> bool:
    """
    Rule-based sarcasm detection.
    Triggers on:
      1. Regex pattern match
      2. Mixed extreme sentiment signals (positive words + context of complaint)
    """
    if SARCASM_REGEX.search(text):
        return True

    words = set(text.lower().split())
    has_positive = bool(words & POSITIVE_WORDS)
    has_negative = bool(words & NEGATIVE_WORDS)

    # Both extremes in same short review → possible sarcasm
    if has_positive and has_negative and len(text.split()) < 60:
        return True

    # Exclamation-mark heavy with short positive phrase
    exclamation_count = text.count("!")
    if exclamation_count >= 3 and has_positive:
        return True

    return False


def get_sentiment_from_label(label: str, score: float) -> Tuple[str, float]:
    """
    Map HuggingFace SST-2 labels (POSITIVE/NEGATIVE) to our 3-class scheme.
    Neutral zone: 0.50 – 0.62 confidence for either class.
    """
    label = label.upper()
    if label == "POSITIVE":
        if score >= 0.62:
            return "positive", score
        else:
            return "neutral", 1 - score + 0.5   # renormalised confidence
    else:  # NEGATIVE
        if score >= 0.62:
            return "negative", score
        else:
            return "neutral", 1 - score + 0.5
