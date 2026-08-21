import re

# Keyword signals for each document type. classify_document scores every
# type by how many of its patterns appear in the text, then picks the
# highest scorer. The margin between the top two scores feeds into the
# confidence value, so a document that looks like two types at once
# (genuinely ambiguous) gets a lower confidence rather than a false certainty.

TYPE_KEYWORDS = {
    "invoice": [
        r"\binvoice\b", r"invoice\s*(no|number|#)", r"\bbill\s*to\b",
        r"\bamount\s*due\b", r"\btax\s*invoice\b", r"\bsubtotal\b",
    ],
    "delivery_note": [
        r"delivery\s*note", r"packing\s*slip", r"goods\s*received",
        r"\bship\s*to\b", r"\bcarrier\b", r"delivery\s*date", r"qty\s*delivered",
    ],
    "contract": [
        r"\bagreement\b", r"\bcontract\b", r"\bwhereas\b",
        r"effective\s*date", r"\btermination\b", r"governing\s*law", r"indemnif",
    ],
}


def classify_document(text: str):
    """Keyword-scored classification. Returns (doc_type, confidence 0-1, all scores)."""
    text_lower = text.lower()
    scores = {
        doc_type: sum(1 for p in patterns if re.search(p, text_lower)) / len(patterns)
        for doc_type, patterns in TYPE_KEYWORDS.items()
    }
    best_type = max(scores, key=scores.get)
    ranked = sorted(scores.values(), reverse=True)
    margin = ranked[0] - ranked[1] if len(ranked) > 1 else ranked[0]
    confidence = min(1.0, scores[best_type] * 0.7 + margin * 0.3)
    return best_type, round(confidence, 2), scores
