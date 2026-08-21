# Vendor Document Extraction & Structuring Agent

Classifies vendor documents (invoice / delivery note / contract) and extracts
a structured JSON record from each one, flagging anything the extractor
wasn't confident about for human review instead of failing outright.

## How it works

- `src/ocr_utils.py` reads native PDF text, falls back to OCR for scans/images
- `src/classifier.py` keyword-scored document type classifier
- `src/extractors.py` one field-extraction schema per document type
- `src/confidence.py` combines classification + OCR + completeness into one score
- `src/main.py` runs the full pipeline over `sample_docs/`, writes `output/results.json`
- `generate_samples.py` creates the 5 synthetic sample documents

## Confidence & escalation

Every document gets a combined confidence score from classification
confidence (40%), OCR quality (30%), and field completeness (30%). Anything
below 65%, or with OCR quality under 60%, or with missing required fields,
is flagged `needs_review: true` with the specific reason(s) stated in plain
language.

## Run it

```bash
pip install -r requirements.txt
python generate_samples.py
python src/main.py
