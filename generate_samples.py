"""
Generates synthetic vendor documents so the pipeline can be tested without
real invoices: 2 invoices, 1 delivery note, 1 contract, and 1 deliberately
low-quality scan (noisy, blurred, rotated, low-res).
"""
import os
import numpy as np
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(__file__), "sample_docs")
os.makedirs(OUT_DIR, exist_ok=True)


def _write_lines(c, lines, start_y=710, x=50, line_height=20):
    y = start_y
    for line in lines:
        c.drawString(x, y, line)
        y -= line_height


def make_invoice_pdf(path, invoice_no, vendor, amount, date):
    c = canvas.Canvas(path, pagesize=letter)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 750, "TAX INVOICE")
    c.setFont("Helvetica", 11)
    _write_lines(c, [
        f"From: {vendor}",
        f"Invoice Number: {invoice_no}",
        f"Invoice Date: {date}",
        "Due Date: 30 days from invoice date",
        "",
        "Bill To: Acme Client Corp, 500 Market Street",
        "",
        "Description                Qty     Unit Price      Total",
        f"Consulting Services         1        ${amount:.2f}          ${amount:.2f}",
        "",
        f"Subtotal: ${amount:.2f}",
        "Tax: $0.00",
        f"Total Amount Due: ${amount:.2f}",
    ])
    c.save()


def make_delivery_note_pdf(path, note_no, vendor, date):
    c = canvas.Canvas(path, pagesize=letter)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 750, "DELIVERY NOTE")
    c.setFont("Helvetica", 11)
    _write_lines(c, [
        f"Delivery Note Number: {note_no}",
        f"Delivery Date: {date}",
        f"Vendor: {vendor}",
        "Carrier: FastFreight Logistics",
        "",
        "Ship To: Acme Client Corp, Warehouse 3, Industrial Park Road",
        "",
        "Item                         Qty     Unit",
        "Steel Brackets               200     pcs",
        "Aluminum Sheets              50      sheets",
        "",
        "Goods Received in good condition.",
    ])
    c.save()


def make_contract_pdf(path):
    c = canvas.Canvas(path, pagesize=letter)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 750, "SERVICE AGREEMENT")
    c.setFont("Helvetica", 11)
    _write_lines(c, [
        "This Service Agreement (the 'Agreement') is entered into",
        "between Brightsteel Vendors Inc. and Acme Client Corp.",
        "",
        "Effective Date: 01/15/2026",
        "Termination Date: 01/15/2027",
        "",
        "WHEREAS both parties wish to establish terms of service,",
        "the parties agree as follows:",
        "",
        "Payment Terms: Net 30 days from invoice date",
        "Contract Value: $48000.00",
        "",
        "Governing Law: State of Delaware",
        "This Agreement may be terminated with 60 days written notice.",
    ])
    c.save()


def make_low_quality_scan(path):
    """Simulates a bad phone-scanned invoice: noisy, blurred, rotated, low-res."""
    img = Image.new("RGB", (900, 1200), color="white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
    except Exception:
        font = ImageFont.load_default()

    lines = [
        "TAX INVOICE",
        "From: Northwind Supplies Co",
        "Invoice Number: NW-9981",
        "Invoice Date: 03/02/2026",
        "Total Amount Due: $2150.00",
    ]
    y = 100
    for line in lines:
        draw.text((80, y), line, fill="black", font=font)
        y += 60

    img = img.rotate(4, expand=True, fillcolor="white")
    img = img.filter(ImageFilter.GaussianBlur(radius=2.2))

    arr = np.array(img).astype("int16")
    noise = np.random.randint(-35, 35, arr.shape)
    arr = np.clip(arr + noise, 0, 255).astype("uint8")
    img = Image.fromarray(arr)

    img = img.resize((350, 466))  # low resolution, like a compressed phone photo
    img.save(path, quality=35)


if __name__ == "__main__":
    make_invoice_pdf(os.path.join(OUT_DIR, "invoice_1.pdf"), "INV-4521", "Brightsteel Vendors Inc.", 12450.00, "08/01/2026")
    make_invoice_pdf(os.path.join(OUT_DIR, "invoice_2.pdf"), "INV-7788", "Steelworks Global Ltd.", 3200.50, "07/15/2026")
    make_delivery_note_pdf(os.path.join(OUT_DIR, "delivery_note_1.pdf"), "DN-3391", "Northwind Supplies Co", "08/05/2026")
    make_contract_pdf(os.path.join(OUT_DIR, "contract_1.pdf"))
    make_low_quality_scan(os.path.join(OUT_DIR, "low_quality_scan.jpg"))
    print("Sample documents generated in", OUT_DIR)
