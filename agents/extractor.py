import re
from typing import Dict, Any, Tuple, Optional

def _to_ascii(text: str) -> str:
    return text.encode('ascii', errors='ignore').decode('ascii')


def _is_valid_name_candidate(cleaned: str, ignore_words: set) -> bool:
    if not cleaned or len(cleaned) < 4:
        return False
    if not re.search(r'[A-Za-z]', cleaned):
        return False

    if not re.match(r'^[A-Za-z][A-Za-z\s\.\-]+$', cleaned):
        return False

    parts = re.split(r'[\s\-]+', cleaned)
    first_word = re.sub(r'[^A-Za-z]', '', parts[0]) if parts else ''
    if not first_word or not first_word[0].isupper():
        return False

    alpha_only = re.sub(r'[^A-Z\s]', '', cleaned.upper())
    words = [w for w in alpha_only.split() if len(w) > 1]
    if not (2 <= len(words) <= 5):
        return False
    if any(w in ignore_words for w in words):
        return False
    return True


def _name_score(text: str) -> int:
    """Score a name candidate. Title Case preferred over ALL CAPS."""
    words = text.split()
    return sum(1 for w in words if w and w[0].isupper() and w[1:].islower())


def extract_information(raw_text: str) -> Tuple[str, Dict[str, Any]]:
    text_upper = raw_text.upper()
    extracted_data: Dict[str, Any] = {}
    doc_type = "unknown"

    if ("GOVT. OF INDIA" in text_upper
            or "INCOME TAX DEPARTMENT" in text_upper
            or "PERMANENT ACCOUNT NUMBER" in text_upper):
        doc_type = "pan"
    elif ("GOVERNMENT OF INDIA" in text_upper
            or "DOB" in text_upper
            or "YEAR OF BIRTH" in text_upper
            or "VID" in text_upper):
        doc_type = "aadhaar"

    if doc_type in ("pan", "unknown"):
        pan_match = re.search(r'[A-Z]{5}[0-9]{4}[A-Z]', text_upper)
        if pan_match:
            extracted_data['id_number'] = pan_match.group(0)
            doc_type = "pan"

    if doc_type in ("aadhaar", "unknown"):
        aadhaar_match = re.search(r'\b\d{4}\s?\d{4}\s?\d{4}\b', raw_text)
        if aadhaar_match:
            extracted_data['id_number'] = aadhaar_match.group(0).replace(" ", "")
            doc_type = "aadhaar"

    dob_match = re.search(r'\b(\d{2}[-/]\d{2}[-/]\d{4})\b', raw_text)
    if dob_match:
        extracted_data['dob'] = dob_match.group(1).replace("-", "/")
    else:
        yob_match = re.search(r'(?:YOB|YEAR\s+OF\s+BIRTH)[^\d]*(\d{4})', text_upper)
        if yob_match:
            extracted_data['dob'] = yob_match.group(1)

    IGNORE_WORDS = {
        "GOVT", "GOVERNMENT", "INDIA", "INCOME", "TAX", "DEPARTMENT",
        "ACCOUNT", "NUMBER", "PERMANENT", "SIGNATURE", "FATHER", "DOB",
        "YEAR", "BIRTH", "MALE", "FEMALE", "VID", "UNIQUE", "AADHAAR",
        "IDENTIFICATION", "AUTHORITY", "ELECTION", "COMMISSION", "REPUBLIC",
        "DATE", "CARD", "ADDRESS", "VOTER", "OF", "WIFE", "SON", "DAUGHTER",
    }

    lines = [_to_ascii(ln).strip() for ln in raw_text.split('\n')]
    raw_lines = raw_text.split('\n')

    name: Optional[str] = None

    for line in lines:
        match = re.match(r'(?i)^NAME\s*[:\-]\s*(.+)', line)
        if match:
            candidate = match.group(1).strip()
            if _is_valid_name_candidate(candidate, IGNORE_WORDS):
                name = candidate
                break

    if name is None:
        dob_pattern = re.compile(
            r'\b\d{2}[-/]\d{2}[-/]\d{4}\b'
            r'|(?:DOB|D\.O\.B)\s*[:\-]?\s*\d{2}[-/]\d{2}[-/]\d{4}'
            r'|(?:YEAR\s+OF\s+BIRTH|YOB)[^\d]*\d{4}', re.IGNORECASE
        )
        dob_line_idx = None
        for i, line in enumerate(lines):
            if dob_pattern.search(line):
                dob_line_idx = i
                break

        if dob_line_idx is not None:
            search_start = max(0, dob_line_idx - 3)
            for i in range(dob_line_idx - 1, search_start - 1, -1):
                candidate = lines[i]
                candidate = re.sub(r'(?i)^NAME\s*[:\-]?\s*', '', candidate).strip()
                if _is_valid_name_candidate(candidate, IGNORE_WORDS):
                    name = candidate
                    break

    if name is None:
        candidates = []
        for line in lines:
            cleaned = re.sub(r'(?i)^NAME\s*[:\-]?\s*', '', line).strip()
            if _is_valid_name_candidate(cleaned, IGNORE_WORDS):
                candidates.append((_name_score(cleaned), cleaned))

        if candidates:
            candidates.sort(key=lambda x: x[0], reverse=True)
            name = candidates[0][1]

    if name:
        extracted_data['name'] = name

    return doc_type, extracted_data
