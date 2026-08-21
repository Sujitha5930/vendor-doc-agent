import re
import os
import json

# LLM fallback is optional - only used when OPENAI_API_KEY is set as an
# environment variable. Without it, everything runs on the regex rules below,
# so the whole project works offline with zero API cost.
USE_LLM = bool(os.getenv("OPENAI_API_KEY"))
if USE_LLM:
    from openai import OpenAI
    client = OpenAI()

DATE = r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2}|[A-Za-z]{3,9}\s\d{1,2},?\s\d{4}"
MONEY = r"[\$₹€]?\s?\d[\d,]*\.\d{2}"


def _find(pattern, text, group=1, flags=re.IGNORECASE):
    m = re.search(pattern, text, flags)
    return m.group(group).strip() if m else None


def _amounts(text):
    raw = re.findall(MONEY, text)
    return [float(a.replace(",", "").strip("$₹€ ")) for a in raw]


def extract_invoice(text):
    fields = {
        "document_type": "invoice",
        "vendor_name": _find(r"(?:from|vendor)[:\s]+([^\n]+)", text),
        "invoice_number": _find(r"invoice\s*(?:no\.?|number|#)\s*[:\-]?\s*([\w\-/]+)", text),
        "invoice_date": _find(rf"(?:invoice\s*date|date)\s*[:\-]?\s*({DATE})", text),
        "due_date": _find(rf"due\s*date\s*[:\-]?\s*({DATE})", text),
        "currency": _find(r"(USD|INR|EUR|GBP|\$|₹|€)", text),
        "total_amount": None,
        "line_items": [],
    }
    amounts = _amounts(text)
    if amounts:
        fields["total_amount"] = max(amounts)
    missing = [k for k in ("vendor_name", "invoice_number", "invoice_date", "total_amount") if not fields.get(k)]
    return fields, missing


def extract_delivery_note(text):
    fields = {
        "document_type": "delivery_note",
        "delivery_note_number": _find(r"(?:delivery\s*note|packing\s*slip)\s*(?:no\.?|number|#)\s*[:\-]?\s*([\w\-/]+)", text),
        "delivery_date": _find(rf"(?:delivery\s*date|date)\s*[:\-]?\s*({DATE})", text),
        "vendor_name": _find(r"(?:from|shipped\s*by|vendor)[:\s]+([^\n]+)", text),
        "shipping_address": _find(r"ship\s*to[:\s]+([^\n]+)", text),
        "carrier": _find(r"carrier[:\s]+([^\n]+)", text),
        "items": [],
    }
    missing = [k for k in ("delivery_note_number", "delivery_date", "shipping_address") if not fields.get(k)]
    return fields, missing


def extract_contract(text):
    parties = re.findall(r"between\s+([A-Z][\w &.,]+?)\s+and\s+([A-Z][\w &.,]+?)[.,\n]", text, re.IGNORECASE)
    fields = {
        "document_type": "contract",
        "contract_title": _find(r"^(.{5,80}(?:agreement|contract).{0,40})", text, 1, re.IGNORECASE | re.MULTILINE),
        "parties": list(parties[0]) if parties else [],
        "effective_date": _find(rf"effective\s*date\s*[:\-]?\s*({DATE})", text),
        "expiration_date": _find(rf"(?:expiration|termination)\s*date\s*[:\-]?\s*({DATE})", text),
        "payment_terms": _find(r"payment\s*terms?[:\s]+([^\n]+)", text),
        "contract_value": None,
    }
    amounts = _amounts(text)
    if amounts:
        fields["contract_value"] = amounts[0]
    missing = [k for k in ("parties", "effective_date") if not fields.get(k)]
    return fields, missing


EXTRACTORS = {
    "invoice": extract_invoice,
    "delivery_note": extract_delivery_note,
    "contract": extract_contract,
}

SCHEMA_HINTS = {
    "invoice": "vendor_name, invoice_number, invoice_date, due_date, line_items[{description,quantity,unit_price,total}], subtotal, tax, total_amount, currency",
    "delivery_note": "delivery_note_number, delivery_date, vendor_name, recipient_name, shipping_address, items[{description,quantity,unit}], carrier",
    "contract": "contract_title, parties[], effective_date, expiration_date, contract_value, payment_terms, key_clauses[]",
}


def extract_with_llm(doc_type, text):
    """Fallback when regex extraction is weak/incomplete. Requires OPENAI_API_KEY."""
    prompt = f"""Extract these fields as strict JSON from this {doc_type.replace('_', ' ')} text.
Fields: {SCHEMA_HINTS[doc_type]}
Use null for anything not present in the text. Do not invent values.

TEXT:
{text[:6000]}
"""
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )
    return json.loads(response.choices[0].message.content)
