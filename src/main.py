import os
import sys
import json

sys.path.append(os.path.dirname(__file__))

from ocr_utils import load_document_text
from classifier import classify_document
from extractors import EXTRACTORS, extract_with_llm, USE_LLM
from confidence import score_extraction, needs_review

SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "..", "sample_docs")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output")


def process_document(path):
    """Never raises: any failure becomes a needs_review record, not a crash."""
    filename = os.path.basename(path)
    try:
        text, ocr_conf = load_document_text(path)
        doc_type, class_conf, _ = classify_document(text)
        fields, missing = EXTRACTORS[doc_type](text)

        if USE_LLM and (missing or class_conf < 0.5):
            try:
                llm_fields = extract_with_llm(doc_type, text)
                fields.update({k: v for k, v in llm_fields.items() if v})
                missing = [k for k in missing if not fields.get(k)]
            except Exception as e:
                fields["_llm_error"] = str(e)

        combined_conf = score_extraction(class_conf, ocr_conf, missing, len(fields))
        flagged, reasons = needs_review(combined_conf, ocr_conf, missing)

        fields["_meta"] = {
            "source_file": filename,
            "classification_confidence": class_conf,
            "ocr_confidence": round(ocr_conf, 1),
            "combined_confidence": combined_conf,
            "needs_review": flagged,
            "review_reasons": reasons,
        }
        return fields
    except Exception as e:
        return {
            "document_type": "unknown",
            "_meta": {
                "source_file": filename,
                "classification_confidence": 0,
                "ocr_confidence": 0,
                "combined_confidence": 0,
                "needs_review": True,
                "review_reasons": [f"Processing failed: {e}"],
            },
        }


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    files = [f for f in sorted(os.listdir(SAMPLE_DIR)) if f.lower().endswith((".pdf", ".png", ".jpg", ".jpeg"))]

    if not files:
        print(f"No documents found in {SAMPLE_DIR}. Run generate_samples.py first.")
        return []

    results = []
    for f in files:
        print(f"Processing {f} ...")
        result = process_document(os.path.join(SAMPLE_DIR, f))
        results.append(result)
        status = "NEEDS REVIEW" if result["_meta"]["needs_review"] else "OK"
        conf = result["_meta"]["combined_confidence"]
        print(f"  -> type: {result['document_type']:15s} confidence: {conf:.0%}   [{status}]")
        if result["_meta"]["review_reasons"]:
            for r in result["_meta"]["review_reasons"]:
                print(f"     reason: {r}")

    out_path = os.path.join(OUTPUT_DIR, "results.json")
    with open(out_path, "w") as fh:
        json.dump(results, fh, indent=2)
    print(f"\nSaved {len(results)} results to {out_path}")
    return results


if __name__ == "__main__":
    main()
