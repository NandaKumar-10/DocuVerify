import hmac
import hashlib
import json
from typing import Any, Dict

# In a real app, this should be loaded from env vars
SECRET_KEY = b"docuverify_super_secret_key_2026"

def generate_signature(payload: Dict[str, Any], secret: bytes = SECRET_KEY) -> str:
    """Generate an HMAC SHA-256 signature for a JSON payload."""
    # Ensure stable JSON serialization for consistent hashing
    payload_str = json.dumps(payload, sort_keys=True, separators=(',', ':'))
    signature = hmac.new(secret, payload_str.encode('utf-8'), hashlib.sha256).hexdigest()
    return signature

def verify_signature(payload: Dict[str, Any], signature: str, secret: bytes = SECRET_KEY) -> bool:
    """Verify an HMAC SHA-256 signature."""
    expected_signature = generate_signature(payload, secret)
    return hmac.compare_digest(expected_signature, signature)
