def score_extraction(classification_confidence, ocr_confidence, missing_fields, field_count):
    """
    Combines three signals into one 0-1 confidence score:
      - how sure the classifier was about the document type (40%)
      - how clean the OCR/text read was (30%)
      - how complete the extracted fields are (30%)
    """
    completeness = 1 - (len(missing_fields) / max(field_count, 1))
    ocr_score = ocr_confidence / 100
    combined = (classification_confidence * 0.4) + (ocr_score * 0.3) + (completeness * 0.3)
    return round(combined, 2)


def needs_review(combined_confidence, ocr_confidence, missing_fields, threshold=0.65):
    """
    Returns (flagged: bool, reasons: list[str]) in plain language, ready to
    go straight into a reviewer's queue.
    """
    reasons = []
    if combined_confidence < threshold:
        reasons.append(f"Overall confidence {combined_confidence:.0%} is below the {threshold:.0%} threshold")
    if ocr_confidence < 60:
        reasons.append(f"OCR quality is low ({ocr_confidence:.0f}%) — document may be scanned, skewed, or blurry")
    if missing_fields:
        reasons.append(f"Missing required fields: {', '.join(missing_fields)}")
    return (len(reasons) > 0), reasons
