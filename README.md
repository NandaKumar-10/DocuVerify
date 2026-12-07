# DocuVerify

An **offline, privacy-first identity document verification system** for Indian ID documents (Aadhaar and PAN cards). Upload a document image via REST API and get back structured extracted data, anomaly flags, and a cryptographically signed verification report — all without sending data to any external service.

---

## Features

- **Offline & Private** — No cloud APIs or external services. Everything runs locally.
- **Multi-document Support** — Upload Aadhaar and/or PAN cards simultaneously.
- **Automatic Field Extraction** — Extracts Name, Date of Birth, and ID Number.
- **Cross-Verification** — Compares Name and DOB across multiple uploaded documents.
- **Anomaly Detection** — Flags format violations (e.g., wrong ID number length).
- **Tamper-Proof Reports** — Every report is signed with HMAC-SHA256.
- **Persistent Memory** — Stores verified documents in a local vector database (ChromaDB).
- **Docker Ready** — Single command to build and run.

---

## Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI + Uvicorn |
| OCR | Tesseract (via pytesseract) |
| Agent Pipeline | LangGraph |
| Vector Memory | ChromaDB |
| Report Signing | HMAC-SHA256 |
| Containerization | Docker |

---

## Project Structure

```
DocuVerify/
├── agents/
│   ├── extractor.py    # Regex-based field extraction (Name, DOB, ID)
│   ├── graph.py        # LangGraph agent pipeline
│   ├── ocr.py          # Tesseract OCR wrapper
│   └── state.py        # Shared pipeline state schema
├── app.py              # FastAPI server & endpoints
├── crypto_utils.py     # HMAC-SHA256 report signing
├── memory.py           # ChromaDB document store
├── requirements.txt
├── Dockerfile
└── .gitignore
```

---

## How It Works

When you POST a document image to `/verify`, it runs through a 5-step agent pipeline:

```
Image Upload
    │
    ▼
┌──────────┐
│  1. OCR  │  Tesseract reads text from the image (English-only mode)
└────┬─────┘
     ▼
┌──────────────┐
│  2. Extract  │  Regex + heuristics extract Name, DOB, ID Number
└────┬─────────┘
     ▼
┌──────────────┐
│  3. Anomaly  │  Validates ID lengths, flags unknown document types
└────┬─────────┘
     ▼
┌──────────────┐
│  4. Verify   │  Cross-checks Name & DOB if 2+ documents uploaded
└────┬─────────┘
     ▼
┌──────────────┐
│  5. Report   │  Generates a signed JSON report
└──────────────┘
```

---

## Getting Started

### Option 1: Docker (Recommended)

```bash
# Build the image
docker build -t docuverify .

# Run the container
docker run -p 8000:8000 docuverify
```

### Option 2: Local (Python 3.10+)

**Prerequisites:** Install [Tesseract OCR](https://github.com/tesseract-ocr/tesseract)

```bash
# Windows (via chocolatey)
choco install tesseract

# Ubuntu/Debian
sudo apt-get install tesseract-ocr
```

```bash
# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate       # Windows
source venv/bin/activate    # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Start the server
uvicorn app:app --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

---

## API Reference

### `POST /verify`

Verify one or more identity documents.

**Request:** `multipart/form-data`

| Field | Type | Description |
|---|---|---|
| `files` | File(s) | One or more ID card images (JPG, PNG, WEBP) |

**Example (curl):**
```bash
curl -X POST http://localhost:8000/verify \
  -F "files=@aadhaar.webp" \
  -F "files=@pan.jpg"
```

**Response:**
```json
{
  "report": {
    "documents_processed": 1,
    "results": [
      {
        "file": "aadhaar.webp",
        "type": "aadhaar",
        "data": {
          "name": "Sakhi bai kushwah",
          "dob": "10/10/1989",
          "id_number": "982663598852"
        }
      }
    ],
    "cross_check": {
      "status": "pending_cross_verification",
      "details": ["Only one document provided, cannot cross-verify internally."]
    },
    "anomalies": []
  },
  "signature": "79df2d9283d66cee154593e87378a06c29e7dac55c4af19a47113dfb439df6b0"
}
```

**Cross-check status values:**

| Status | Meaning |
|---|---|
| `verified` | All documents match (Name + DOB consistent) |
| `failed` | Mismatch found across documents |
| `pending_cross_verification` | Only one document uploaded |

---

### `POST /debug/ocr`

Returns the raw Tesseract OCR output for an uploaded image. Useful for diagnosing extraction issues.

```bash
curl -X POST http://localhost:8000/debug/ocr \
  -F "file=@aadhaar.webp"
```

**Response:**
```json
{
  "raw_text": "Government of India\nSakhi bai kushwah\n...",
  "lines": [
    {"index": 0, "content": "Government of India"},
    {"index": 1, "content": "Sakhi bai kushwah"},
    ...
  ]
}
```

---

## Supported Documents

| Document | Fields Extracted |
|---|---|
| Aadhaar Card | Name, DOB (or Year of Birth), 12-digit Aadhaar number |
| PAN Card | Name, DOB, 10-character PAN number |

---

## Report Signature

Every verification report includes an HMAC-SHA256 signature. You can verify a report hasn't been tampered with using `crypto_utils.verify_signature()`:

```python
from crypto_utils import verify_signature

is_valid = verify_signature(report, signature)
print(is_valid)  # True if report is untampered
```

> **Note:** The secret key is hardcoded for development. In production, load it from an environment variable.

---

## Privacy

- No data leaves your machine.
- Uploaded images are deleted immediately after processing.
- Verified document metadata is stored locally in `chroma_db/` (can be deleted at any time).
