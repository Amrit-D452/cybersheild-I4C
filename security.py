import hashlib
import os
import re
from typing import Tuple

from cryptography.fernet import Fernet


KEY_FILE = os.path.join(os.path.dirname(__file__), ".cybershield.key")
SALT_FILE = os.path.join(os.path.dirname(__file__), ".cybershield.salt")


def _load_or_create(path: str, generator) -> bytes:
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    data = generator()
    with open(path, "wb") as f:
        f.write(data)
    try:
        os.chmod(path, 0o600)
    except Exception:
        pass
    return data


_FERNET_KEY = _load_or_create(KEY_FILE, Fernet.generate_key)
_IP_SALT = _load_or_create(SALT_FILE, lambda: os.urandom(32))
_fernet = Fernet(_FERNET_KEY)


def encrypt(text: str) -> str:
    if text is None:
        return None
    return _fernet.encrypt(text.encode("utf-8")).decode("ascii")


def decrypt(token: str) -> str:
    if token is None:
        return None
    return _fernet.decrypt(token.encode("ascii")).decode("utf-8")


def hash_ip(ip: str) -> str:
    if not ip:
        return ""
    return hashlib.sha256(_IP_SALT + ip.encode("utf-8")).hexdigest()[:16]


def normalize_phone(phone: str) -> str:
    if not phone:
        return ""
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) > 10 and digits.startswith("91"):
        digits = digits[-10:]
    return digits[-10:] if len(digits) >= 10 else digits


def hash_phone(phone: str) -> str:
    norm = normalize_phone(phone)
    if not norm:
        return ""
    return hashlib.sha256(_IP_SALT + b"PHONE:" + norm.encode("utf-8")).hexdigest()[:24]


def hash_otp(otp: str, phone_hash: str) -> str:
    return hashlib.sha256(_IP_SALT + b"OTP:" + (phone_hash + otp).encode("utf-8")).hexdigest()


_PII_PATTERNS = [
    (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "<AADHAAR>"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "<PAN>"),
    (re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"), "<CARD>"),
    (re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"), "<IFSC>"),
    (re.compile(r"(?:\+91[\s-]?)?[6-9]\d{9}\b"), "<PHONE>"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "<EMAIL>"),
    (re.compile(r"https?://\S+"), "<URL>"),
    (re.compile(r"\b\d{9,18}\b"), "<ACCOUNT>"),
]


def redact_pii(text: str) -> Tuple[str, dict]:
    if not text:
        return text, {}
    redacted = text
    counts = {}
    for pattern, replacement in _PII_PATTERNS:
        matches = pattern.findall(redacted)
        if matches:
            counts[replacement.strip("<>")] = counts.get(replacement.strip("<>"), 0) + len(matches)
            redacted = pattern.sub(replacement, redacted)
    return redacted, counts
