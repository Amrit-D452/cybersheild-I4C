import os
import json
import logging
import sqlite3
import secrets
import uuid
import hmac
import hashlib
import base64
from datetime import datetime, timedelta
from functools import wraps

import joblib
import numpy as np
from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash, generate_password_hash

try:
    from flask_limiter import Limiter
    from flask_limiter.util import get_remote_address
    LIMITER_AVAILABLE = True
except Exception:
    LIMITER_AVAILABLE = False

import security
import db
from retrieval import CaseIndex
from clustering import ClusterEngine

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
import re

try:
    from deep_translator import GoogleTranslator
    TRANSLATOR_AVAILABLE = True
except Exception:
    TRANSLATOR_AVAILABLE = False


SUPPORTED_LANGUAGES = {
    "auto":   {"name": "Auto-detect",        "native": "Auto",          "group": "auto"},
    "en":     {"name": "English",            "native": "English",        "group": "global"},
    "hi":     {"name": "Hindi",              "native": "हिन्दी",          "group": "indian"},
    "bn":     {"name": "Bengali",            "native": "বাংলা",          "group": "indian"},
    "ta":     {"name": "Tamil",              "native": "தமிழ்",          "group": "indian"},
    "te":     {"name": "Telugu",             "native": "తెలుగు",         "group": "indian"},
    "mr":     {"name": "Marathi",            "native": "मराठी",          "group": "indian"},
    "gu":     {"name": "Gujarati",           "native": "ગુજરાતી",        "group": "indian"},
    "kn":     {"name": "Kannada",            "native": "ಕನ್ನಡ",          "group": "indian"},
    "ml":     {"name": "Malayalam",          "native": "മലയാളം",        "group": "indian"},
    "pa":     {"name": "Punjabi",            "native": "ਪੰਜਾਬੀ",          "group": "indian"},
    "or":     {"name": "Odia",               "native": "ଓଡ଼ିଆ",          "group": "indian"},
    "as":     {"name": "Assamese",           "native": "অসমীয়া",        "group": "indian"},
    "ur":     {"name": "Urdu",               "native": "اُردُو",          "group": "indian"},
    "ne":     {"name": "Nepali",             "native": "नेपाली",          "group": "indian"},
    "si":     {"name": "Sinhala",            "native": "සිංහල",         "group": "indian"},
    "sa":     {"name": "Sanskrit",           "native": "संस्कृतम्",         "group": "indian"},
    "mai":    {"name": "Maithili",           "native": "मैथिली",          "group": "indian"},
    "ks":     {"name": "Kashmiri",           "native": "कॉशुर",          "group": "indian"},
    "sd":     {"name": "Sindhi",             "native": "سنڌي",           "group": "indian"},
    "kok":    {"name": "Konkani",            "native": "कोंकणी",         "group": "indian"},
    "doi":    {"name": "Dogri",              "native": "डोगरी",          "group": "indian"},
    "es":     {"name": "Spanish",            "native": "Español",        "group": "global"},
    "fr":     {"name": "French",             "native": "Français",       "group": "global"},
    "de":     {"name": "German",             "native": "Deutsch",        "group": "global"},
    "pt":     {"name": "Portuguese",         "native": "Português",      "group": "global"},
    "ru":     {"name": "Russian",            "native": "Русский",        "group": "global"},
    "zh-CN":  {"name": "Chinese (Simplified)","native": "简体中文",       "group": "global"},
    "ja":     {"name": "Japanese",           "native": "日本語",          "group": "global"},
    "ko":     {"name": "Korean",             "native": "한국어",          "group": "global"},
    "ar":     {"name": "Arabic",             "native": "العربية",         "group": "global"},
    "fa":     {"name": "Persian",            "native": "فارسی",          "group": "global"},
    "tr":     {"name": "Turkish",            "native": "Türkçe",         "group": "global"},
    "it":     {"name": "Italian",            "native": "Italiano",        "group": "global"},
    "id":     {"name": "Indonesian",         "native": "Bahasa Indonesia","group": "global"},
    "vi":     {"name": "Vietnamese",         "native": "Tiếng Việt",      "group": "global"},
    "th":     {"name": "Thai",               "native": "ไทย",            "group": "global"},
    "sw":     {"name": "Swahili",            "native": "Kiswahili",      "group": "global"},
    "nl":     {"name": "Dutch",              "native": "Nederlands",     "group": "global"},
}


def translate_to_english(text: str, source_lang: str = "auto") -> dict:
    if not text or not text.strip():
        return {"translated": text, "source_lang": source_lang, "translated_used": False}
    if source_lang == "en":
        return {"translated": text, "source_lang": "en", "translated_used": False}
    if not TRANSLATOR_AVAILABLE:
        return {"translated": text, "source_lang": source_lang, "translated_used": False, "warning": "Translator library not installed."}
    try:
        src = source_lang if source_lang and source_lang != "auto" else "auto"
        translator = GoogleTranslator(source=src, target="en")
        translated = translator.translate(text)
        if not translated or not translated.strip():
            return {"translated": text, "source_lang": source_lang, "translated_used": False, "warning": "Empty translation returned."}
        detected = src if src != "auto" else "auto"
        return {"translated": translated, "source_lang": detected, "translated_used": True}
    except Exception as e:
        logger.warning(f"Translation failed ({source_lang}): {e}")
        return {"translated": text, "source_lang": source_lang, "translated_used": False, "warning": "Translation unavailable; analyzed as-is."}


def setup_nltk():
    for item in ['punkt', 'stopwords', 'wordnet', 'punkt_tab', 'omw-1.4', 'averaged_perceptron_tagger']:
        try:
            nltk.download(item, quiet=True)
        except Exception:
            pass


setup_nltk()

lemmatizer = WordNetLemmatizer()

HINDI_STOPWORDS = {
    'hai', 'hain', 'ka', 'ki', 'ke', 'ko', 'se', 'me', 'mein',
    'ne', 'par', 'pe', 'bhi', 'koi', 'kya', 'ye', 'yeh', 'wo',
    'woh', 'aur', 'ya', 'jo', 'tha', 'thi', 'the', 'ho', 'hota',
    'hua', 'kare', 'karna', 'kar', 'nahi', 'nahin', 'nhi',
    'sir', 'madam', 'sahab', 'ji', 'please', 'pls', 'plz',
    'mera', 'meri', 'mere', 'apna', 'apni', 'apne',
    'iska', 'iski', 'iske', 'uska', 'uski', 'uske',
}

try:
    ENGLISH_STOPWORDS = set(stopwords.words('english'))
except Exception:
    ENGLISH_STOPWORDS = set()

ALL_STOPWORDS = ENGLISH_STOPWORDS | HINDI_STOPWORDS


def preprocess_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = text.lower()
    text = re.sub(r'http[s]?://\S+', ' ', text)
    text = re.sub(r'www\.\S+', ' ', text)
    text = re.sub(r'\S+@\S+', ' ', text)
    text = re.sub(r'(\+91[\-\s]?)?[0]?[6-9]\d{9}', ' ', text)
    text = re.sub(r'\d{4}[\-\s]?\d{4}[\-\s]?\d{4}', ' ', text)
    text = re.sub(r'rs\.?\s*\d+[\d,]*', 'money_amount', text)
    text = re.sub(r'₹\s*\d+[\d,]*', 'money_amount', text)
    text = re.sub(r'[^a-zA-Z\s]', ' ', text)
    words = text.split()
    words = [lemmatizer.lemmatize(w) for w in words if w not in ALL_STOPWORDS and len(w) > 2]
    return ' '.join(words)


app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)

UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

db.init()

ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASSWORD_HASH = os.environ.get(
    "ADMIN_PASSWORD_HASH",
    generate_password_hash(os.environ.get("ADMIN_PASSWORD", "cybershield"))
)


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth = request.authorization
        if not auth or auth.username != ADMIN_USER or not check_password_hash(ADMIN_PASSWORD_HASH, auth.password or ""):
            return Response(
                "Auth required", 401,
                {"WWW-Authenticate": 'Basic realm="CyberShield Admin"'},
            )
        return fn(*args, **kwargs)
    return wrapper


def client_ip_hash():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "")
    if "," in ip:
        ip = ip.split(",")[0].strip()
    return security.hash_ip(ip)


if LIMITER_AVAILABLE:
    limiter = Limiter(
        key_func=get_remote_address,
        app=app,
        default_limits=["240 per hour"],
        storage_uri="memory://",
    )
else:
    class _NoopLimiter:
        def limit(self, *a, **kw):
            def deco(f): return f
            return deco
    limiter = _NoopLimiter()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('app.log', encoding='utf-8'),
    ]
)
logger = logging.getLogger(__name__)

MODEL_DIR = "models"


def load_model():
    try:
        model = joblib.load(os.path.join(MODEL_DIR, "best_model.joblib"))
        tfidf = joblib.load(os.path.join(MODEL_DIR, "tfidf_vectorizer.joblib"))
        label_encoder = joblib.load(os.path.join(MODEL_DIR, "label_encoder.joblib"))
        with open(os.path.join(MODEL_DIR, "model_metadata.json"), 'r') as f:
            metadata = json.load(f)
        logger.info(f"Loaded {metadata['model_name']} (acc={metadata['accuracy']:.4f}, f1={metadata['f1_weighted']:.4f})")
        return model, tfidf, label_encoder, preprocess_text, metadata
    except FileNotFoundError as e:
        logger.error(f"Model files missing: {e}")
        logger.error("Run generate_dataset.py and train_model.py first.")
        return None, None, None, None, None


model, tfidf, label_encoder, preprocess_fn, metadata = load_model()


case_index = CaseIndex(preprocess_fn or (lambda s: s or ""))
cluster_engine = ClusterEngine(preprocess_fn or (lambda s: s or ""))


def rebuild_case_index():
    try:
        case_index.rebuild(db.list_recent_redacted(limit=2000))
        logger.info("Case retrieval index rebuilt.")
    except Exception as e:
        logger.warning(f"Case index rebuild failed: {e}")


rebuild_case_index()


CATEGORY_INFO = {
    "Online Financial Fraud": {
        "icon": "💰",
        "description": "Fraud involving online financial transactions, UPI, credit cards, e-wallets, investments, and banking scams.",
        "ipc_sections": ["IPC 420 (Cheating)", "IPC 406 (Criminal Breach of Trust)", "IT Act Section 66D"],
        "recommended_actions": [
            "Report to bank immediately and request account freeze",
            "File complaint on cybercrime.gov.in",
            "Call 1930 (National Cyber Crime Helpline)",
            "Preserve all transaction records and screenshots",
            "File FIR at nearest police station"
        ],
        "severity_weight": 0.8,
    },
    "Identity Theft": {
        "icon": "🪪",
        "description": "Unauthorized use of personal identity documents like Aadhaar, PAN, or personal information for fraudulent purposes.",
        "ipc_sections": ["IPC 419 (Impersonation)", "IPC 468 (Forgery)", "IT Act Section 66C"],
        "recommended_actions": [
            "Lock Aadhaar biometrics at uidai.gov.in",
            "Alert CIBIL and credit bureaus",
            "File complaint on cybercrime.gov.in",
            "Check for unauthorized loans on credit report",
            "Report to identity issuing authority"
        ],
        "severity_weight": 0.85,
    },
    "Phishing / Vishing": {
        "icon": "🎣",
        "description": "Deceptive communications via email, SMS, or phone calls designed to steal credentials or money.",
        "ipc_sections": ["IPC 420 (Cheating)", "IT Act Section 66D (Cheating by Personation)", "IT Act Section 66C"],
        "recommended_actions": [
            "Do not click any suspicious links",
            "Change all compromised passwords immediately",
            "Report phishing emails to CERT-In",
            "Block the fraudulent number/email",
            "Report on cybercrime.gov.in"
        ],
        "severity_weight": 0.7,
    },
    "Hacking / Unauthorized Access": {
        "icon": "🔓",
        "description": "Unauthorized access to computer systems, networks, accounts, or digital infrastructure.",
        "ipc_sections": ["IT Act Section 66 (Computer Related Offences)", "IT Act Section 43 (Unauthorized Access)", "IPC 379 (Theft)"],
        "recommended_actions": [
            "Disconnect compromised systems from network",
            "Change all passwords and enable 2FA",
            "Preserve system logs as evidence",
            "Report to CERT-In",
            "Engage cybersecurity forensics team"
        ],
        "severity_weight": 0.85,
    },
    "Ransomware / Malware": {
        "icon": "🦠",
        "description": "Malicious software attacks including ransomware, trojans, spyware, and other malware infections.",
        "ipc_sections": ["IT Act Section 43 (Damage to Computer)", "IT Act Section 66 (Computer Offences)", "IPC 384 (Extortion)"],
        "recommended_actions": [
            "Isolate infected systems immediately",
            "Do NOT pay the ransom",
            "Report to CERT-In and local cyber cell",
            "Restore from clean backups if available",
            "Engage incident response team"
        ],
        "severity_weight": 0.95,
    },
    "Cyberbullying / Harassment": {
        "icon": "😔",
        "description": "Online harassment, bullying, stalking, threats, revenge porn, and sextortion.",
        "ipc_sections": ["IPC 354D (Stalking)", "IPC 507 (Criminal Intimidation)", "IT Act Section 67 (Obscene Content)", "IPC 506 (Threatening)"],
        "recommended_actions": [
            "Block the harasser on all platforms",
            "Take screenshots of all abusive messages",
            "Report to the social media platform",
            "File complaint on cybercrime.gov.in",
            "Seek counseling support if needed (iCall: 9152987821)"
        ],
        "severity_weight": 0.75,
    },
    "Online Gambling / Betting": {
        "icon": "🎰",
        "description": "Illegal online gambling, betting applications, casino fraud, and match-fixing operations.",
        "ipc_sections": ["Public Gambling Act 1867", "IT Act Section 67", "State-specific Gambling Acts"],
        "recommended_actions": [
            "Stop all transactions with the platform",
            "Report the app/website to local police",
            "File complaint on cybercrime.gov.in",
            "Report to app store for takedown",
            "Seek help for gambling addiction if needed"
        ],
        "severity_weight": 0.6,
    },
    "Social Media Crime": {
        "icon": "📱",
        "description": "Crimes committed through social media including fake profiles, impersonation, misinformation, and defamation.",
        "ipc_sections": ["IPC 500 (Defamation)", "IPC 469 (Forgery)", "IT Act Section 66D", "IT Act Section 66C"],
        "recommended_actions": [
            "Report the fake profile/content to the platform",
            "Document all evidence with screenshots",
            "File complaint on cybercrime.gov.in",
            "Send legal takedown notice to the platform",
            "Consider defamation suit if applicable"
        ],
        "severity_weight": 0.6,
    },
    "Data Breach": {
        "icon": "📊",
        "description": "Unauthorized access or exposure of sensitive personal, corporate, or government data.",
        "ipc_sections": ["IT Act Section 43A (Data Protection)", "IT Act Section 72 (Breach of Confidentiality)", "DPDP Act 2023"],
        "recommended_actions": [
            "Notify affected individuals immediately",
            "Report to CERT-In within 6 hours",
            "Engage forensics to determine breach scope",
            "Change all credentials on affected systems",
            "Notify regulators as required by law"
        ],
        "severity_weight": 0.9,
    },
    "Cyber Terrorism": {
        "icon": "⚠️",
        "description": "Use of technology for terrorist activities including threats, radicalization, and attacks on critical infrastructure.",
        "ipc_sections": ["IT Act Section 66F (Cyber Terrorism)", "UAPA", "IPC 121 (Waging War)", "NIA Act"],
        "recommended_actions": [
            "Report immediately to NIA/ATS",
            "Call emergency services (112) if imminent threat",
            "Report on cybercrime.gov.in as urgent",
            "Preserve all evidence without tampering",
            "Cooperate fully with investigating agencies"
        ],
        "severity_weight": 1.0,
    },
    "Online Trafficking": {
        "icon": "🚨",
        "description": "Use of online platforms for human trafficking, drug trafficking, arms trafficking, or exploitation.",
        "ipc_sections": ["IPC 370 (Trafficking)", "NDPS Act", "Arms Act", "ITPA", "POCSO Act"],
        "recommended_actions": [
            "Report immediately to local police and NIA",
            "Report on cybercrime.gov.in as urgent",
            "Do not engage with suspected traffickers",
            "Preserve all evidence (screenshots, links)",
            "Contact NGO helplines for victim support"
        ],
        "severity_weight": 1.0,
    },
    "Other Cyber Crime": {
        "icon": "🔐",
        "description": "Other cybercrimes including SIM swap, DDoS attacks, website defacement, piracy, and email spoofing.",
        "ipc_sections": ["IT Act Section 43", "IT Act Section 66", "Copyright Act", "IPC 463 (Forgery)"],
        "recommended_actions": [
            "Report to cybercrime.gov.in",
            "Contact your service provider",
            "Preserve all evidence",
            "File FIR at nearest police station",
            "Consult a cyber law expert"
        ],
        "severity_weight": 0.65,
    },
    "Cryptocurrency Crime": {
        "icon": "🪙",
        "description": "Fraud involving cryptocurrency including fake exchanges, rug pulls, pig-butchering investment scams, wallet drainers, and crypto-romance scams.",
        "ipc_sections": ["IPC 420 (Cheating)", "IT Act Section 66D", "PMLA 2002", "FEMA"],
        "recommended_actions": [
            "Stop all further deposits immediately",
            "Preserve wallet addresses, transaction hashes, and chat logs",
            "Report on cybercrime.gov.in and to FIU-IND",
            "Notify the exchange (Binance/WazirX/CoinDCX) for transaction tracing",
            "Engage a chain-analysis specialist if loss is significant"
        ],
        "severity_weight": 0.85,
    },
    "Matrimonial Fraud": {
        "icon": "💍",
        "description": "Fraud through matrimonial sites and marriage bureaus: fake NRI grooms, dowry extortion, ghosting after engagement, and identity fabrication.",
        "ipc_sections": ["IPC 420 (Cheating)", "IPC 498A (Cruelty by Husband or Relatives)", "Dowry Prohibition Act 1961", "IT Act Section 66D"],
        "recommended_actions": [
            "Preserve all chats, photos, and call records",
            "Report the profile to the matrimonial site for investigation",
            "File complaint on cybercrime.gov.in",
            "Approach Women's Cell or Mahila Thana if applicable",
            "Verify all future profiles via independent background checks"
        ],
        "severity_weight": 0.75,
    },
    "Business Email Compromise (BEC)": {
        "icon": "📧",
        "description": "Targeted email fraud against businesses: CEO/CFO impersonation, vendor invoice manipulation, payroll diversion, and lawyer-impersonation wire fraud.",
        "ipc_sections": ["IPC 420 (Cheating)", "IPC 468 (Forgery for Cheating)", "IT Act Section 66C", "IT Act Section 66D"],
        "recommended_actions": [
            "Contact your bank immediately to attempt fund recall",
            "Preserve full email headers and SMTP logs",
            "Report to CERT-In within 6 hours",
            "Notify all clients/vendors of the compromise",
            "Engage DFIR team for email forensics and account review"
        ],
        "severity_weight": 0.9,
    },
    "Online Job Fraud": {
        "icon": "💼",
        "description": "Fake job offers, work-from-home task scams, fraudulent overseas placements, and recruitment-fee extortion via job portals and messaging apps.",
        "ipc_sections": ["IPC 420 (Cheating)", "IPC 419 (Cheating by Personation)", "IT Act Section 66D", "Emigration Act 1983 (overseas cases)"],
        "recommended_actions": [
            "Stop all communication and payments immediately",
            "Report the fake recruiter on the job portal (Naukri/LinkedIn etc.)",
            "File complaint on cybercrime.gov.in and call 1930",
            "Save the offer letter, payment receipts, and chats",
            "Warn other applicants via portal reviews"
        ],
        "severity_weight": 0.7,
    },
    "Child Safety / CSAM Reporting": {
        "icon": "🛡️",
        "description": "Reports concerning online child safety including grooming, sextortion of minors, distribution of child sexual abuse material (CSAM), and exploitation groups.",
        "ipc_sections": ["POCSO Act 2012", "IT Act Section 67B", "IPC 354A/D", "Juvenile Justice Act"],
        "recommended_actions": [
            "Do NOT engage with the suspect — preserve evidence intact",
            "Report immediately on cybercrime.gov.in (priority reporting)",
            "Use the NCMEC CyberTipline for cross-border CSAM (report.cybertip.org)",
            "Contact CHILDLINE 1098 for child support and counseling",
            "Take screenshots with timestamps; do not download CSAM"
        ],
        "severity_weight": 1.0,
    },
    "Intellectual Property Theft": {
        "icon": "©️",
        "description": "Theft and misuse of intellectual property: source-code exfiltration, counterfeit listings, trademark misuse, copyright infringement, and trade-secret leakage.",
        "ipc_sections": ["Copyright Act 1957", "Trademarks Act 1999", "Patents Act 1970", "IT Act Section 43", "IT Act Section 72A"],
        "recommended_actions": [
            "Issue DMCA / Section 79 takedown notices to platforms",
            "Document all infringing URLs with timestamps",
            "Engage an IP attorney for cease-and-desist",
            "Report to cybercrime.gov.in and Anti-Piracy Cell",
            "File a civil suit for damages and injunction"
        ],
        "severity_weight": 0.7,
    },
}


def assess_risk_level(category: str, confidence: float, text: str) -> dict:
    text_lower = text.lower()
    base_severity = CATEGORY_INFO.get(category, {}).get("severity_weight", 0.5)

    high_urgency = [
        'immediate', 'urgent', 'emergency', 'threat', 'attack',
        'kidnap', 'death', 'bomb', 'terrorist', 'violence',
        'child', 'minor', 'ransom', 'blackmail', 'suicide',
        'critical', 'life threatening', 'weapon',
    ]
    medium_urgency = [
        'stolen', 'hacked', 'fraud', 'scam', 'money lost',
        'blocked', 'encrypted', 'locked', 'compromised',
        'harassing', 'threatening', 'stalking',
    ]

    urgency_boost = 0
    for kw in high_urgency:
        if kw in text_lower:
            urgency_boost = max(urgency_boost, 0.3)
            break
    for kw in medium_urgency:
        if kw in text_lower:
            urgency_boost = max(urgency_boost, 0.15)
            break

    risk_score = min(1.0, (base_severity * 0.6) + (confidence * 0.2) + (urgency_boost * 0.2))

    if risk_score >= 0.8:
        level, color = "Critical", "#ff1744"
    elif risk_score >= 0.6:
        level, color = "High", "#ff6d00"
    elif risk_score >= 0.4:
        level, color = "Medium", "#ffd600"
    else:
        level, color = "Low", "#00e676"

    return {"level": level, "score": round(risk_score, 3), "color": color}


@app.route('/')
def index():
    return send_from_directory('static', 'index.html')


REVIEW_CONF_THRESHOLD = 0.45
REVIEW_MARGIN_THRESHOLD = 0.08
MULTI_LABEL_THRESHOLD = 0.15
GOLDEN_WINDOW_HOURS = 24
URGENT_WINDOW_HOURS = 72

FINANCIAL_CATEGORIES = {
    "Online Financial Fraud", "Cryptocurrency Crime",
    "Business Email Compromise (BEC)", "Online Job Fraud",
}


def _clean_str(s, max_len=500):
    if not s:
        return None
    s = str(s).strip()
    if not s:
        return None
    return s[:max_len]


def _clean_dict(d, allowed_keys, max_len=500):
    if not isinstance(d, dict):
        return None
    out = {}
    for k in allowed_keys:
        v = _clean_str(d.get(k), max_len)
        if v:
            out[k] = v
    return out or None


def parse_incident_time(raw: str) -> dict:
    if not raw:
        return {"incident_time": None, "hours_since": None, "tier": "unknown", "tier_message": None, "missing": True}
    raw = raw.strip().replace("/", "-")
    parsed = None
    fmts = (
        "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%d-%m-%Y %H:%M", "%d-%m-%Y",
        "%m-%d-%Y %H:%M", "%m-%d-%Y",
    )
    for fmt in fmts:
        try:
            parsed = datetime.strptime(raw, fmt)
            break
        except ValueError:
            continue
    if parsed is None:
        try:
            parsed = datetime.fromisoformat(raw)
        except Exception:
            pass
    if parsed is None:
        return {"incident_time": None, "hours_since": None, "tier": "unknown",
                "tier_message": "Could not parse incident time. Use the date picker or YYYY-MM-DD HH:MM format.", "missing": True}

    now = datetime.now()
    delta = (now - parsed).total_seconds() / 3600.0
    if delta < -0.25:
        return {
            "incident_time": parsed.isoformat(), "hours_since": round(delta, 2),
            "tier": "future",
            "tier_message": "The incident time you entered is in the future. Please pick a past date/time.",
            "missing": False,
        }
    if delta < 0:
        delta = 0.0
    if delta <= GOLDEN_WINDOW_HOURS:
        tier, msg = "golden", (
            f"You're inside the 24-hour golden window ({delta:.1f}h elapsed). "
            f"For financial fraud, call 1930 immediately — banks can attempt to freeze transferred funds during this window."
        )
    elif delta <= URGENT_WINDOW_HOURS:
        tier, msg = "urgent", (
            f"{delta:.1f} hours have passed. You're past the 24-hour ideal window, "
            f"but reporting now still significantly improves recovery and investigation odds. File on cybercrime.gov.in and call 1930 today."
        )
    else:
        days = delta / 24.0
        tier, msg = "delayed", (
            f"Roughly {days:.1f} days have passed. Recovery odds drop sharply after 72 hours, "
            f"but reporting is still strongly advised — it helps stop the offender from harming others and may unlock other remedies."
        )
    return {
        "incident_time": parsed.isoformat(),
        "hours_since": round(delta, 2),
        "tier": tier,
        "tier_message": msg,
        "missing": False,
    }


def _classify(text_for_model: str) -> dict:
    processed = preprocess_fn(text_for_model)
    features = tfidf.transform([processed])

    if hasattr(model, 'predict_proba'):
        probabilities = model.predict_proba(features)[0]
    else:
        prediction_idx = model.predict(features)[0]
        probabilities = np.zeros(len(label_encoder.classes_))
        probabilities[prediction_idx] = 1.0

    top_indices = np.argsort(probabilities)[::-1]
    primary_idx = int(top_indices[0])
    primary_cat = label_encoder.inverse_transform([primary_idx])[0]
    primary_conf = float(probabilities[primary_idx])

    second_conf = float(probabilities[top_indices[1]]) if len(top_indices) > 1 else 0.0
    margin = primary_conf - second_conf
    needs_review = primary_conf < REVIEW_CONF_THRESHOLD or margin < REVIEW_MARGIN_THRESHOLD

    top_predictions = []
    for idx in top_indices[:5]:
        cat_name = label_encoder.inverse_transform([int(idx)])[0]
        cat_info = CATEGORY_INFO.get(cat_name, {})
        top_predictions.append({
            "category": cat_name,
            "confidence": round(float(probabilities[int(idx)]), 4),
            "icon": cat_info.get("icon", "🔐"),
        })

    co_occurring = []
    for idx in top_indices[1:]:
        prob = float(probabilities[int(idx)])
        if prob < MULTI_LABEL_THRESHOLD:
            break
        cat_name = label_encoder.inverse_transform([int(idx)])[0]
        co_occurring.append({
            "category": cat_name,
            "confidence": round(prob, 4),
            "icon": CATEGORY_INFO.get(cat_name, {}).get("icon", "🔐"),
        })

    return {
        "primary_category": primary_cat,
        "primary_confidence": primary_conf,
        "margin": round(margin, 4),
        "needs_review": bool(needs_review),
        "top_predictions": top_predictions,
        "co_occurring": co_occurring,
        "probabilities": probabilities,
    }


@app.route('/api/predict', methods=['POST'])
@limiter.limit("30 per hour")
def predict():
    if model is None:
        return jsonify({"success": False, "error": "Model not loaded. Please train the model first."}), 503

    def _get_field(key, default=''):
        if request.is_json:
            d = request.get_json() or {}
            return d.get(key, default)
        return request.form.get(key, default)

    def _get_subobject(key):
        raw = _get_field(key, None)
        if raw is None or raw == '':
            return None
        if isinstance(raw, dict):
            return raw
        try:
            return json.loads(raw)
        except Exception:
            return None

    if request.is_json:
        data = request.get_json() or {}
        complaint_text = data.get('complaint', '')
        language = data.get('language') or 'auto'
        incident_time_raw = (data.get('incident_time') or '').strip()
    else:
        complaint_text = request.form.get('complaint', '')
        language = request.form.get('language', 'auto')
        incident_time_raw = (request.form.get('incident_time') or '').strip()

    suspect_data = _clean_dict(
        _get_subobject('suspect_details'),
        ['name', 'phone', 'email', 'account_number', 'social_handle', 'ip_or_url', 'address', 'other_id'],
    )
    victim_data = _clean_dict(
        _get_subobject('victim_details'),
        ['name', 'gender', 'dob', 'mobile', 'email', 'id_type', 'id_number', 'address'],
    )
    location_state = _clean_str(_get_field('location_state'))
    location_district = _clean_str(_get_field('location_district'))
    location_ps = _clean_str(_get_field('location_police_station'))
    try:
        loss_raw = _get_field('loss_amount_inr')
        loss_amount = float(loss_raw) if loss_raw not in (None, '', 'null') else None
    except (TypeError, ValueError):
        loss_amount = None
    women_child_track = str(_get_field('women_child_track', 'false')).lower() in ('1', 'true', 'yes', 'on')
    contact_mobile_raw = _clean_str(_get_field('contact_mobile'), max_len=20)

    complaint_text = complaint_text.strip()
    if not complaint_text:
        return jsonify({"success": False, "error": "Missing 'complaint' text."}), 400
    if len(complaint_text) < 10:
        return jsonify({"success": False, "error": "Complaint text must be at least 10 characters long."}), 400
    if len(complaint_text) > 10000:
        return jsonify({"success": False, "error": "Complaint text must not exceed 10,000 characters."}), 400

    if language not in SUPPORTED_LANGUAGES:
        language = 'auto'

    incident_info = parse_incident_time(incident_time_raw)

    translation_info = translate_to_english(complaint_text, language)
    text_for_model_raw = translation_info["translated"]
    redacted_text, pii_counts = security.redact_pii(text_for_model_raw)

    saved_files = []
    if not request.is_json and request.files:
        files = request.files.getlist('evidence')
        for file in files:
            if file.filename:
                filename = secure_filename(file.filename)
                unique_name = f"{uuid.uuid4().hex}_{filename}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
                file.save(filepath)
                saved_files.append(filename)
        if saved_files:
            logger.info(f"Saved {len(saved_files)} evidence files for analysis.")

    try:
        cls = _classify(redacted_text)
        primary_cat = cls["primary_category"]
        primary_conf = cls["primary_confidence"]
        needs_review = cls["needs_review"]

        similar_cases = case_index.search(redacted_text, top_k=5)
        retrieval_evidence = None
        disagreement = False
        knn = case_index.knn_vote(redacted_text, k=7)
        if knn:
            knn_cat, knn_score = knn
            retrieval_evidence = {"category": knn_cat, "score": round(knn_score, 4)}
            if knn_cat == primary_cat:
                primary_conf = min(0.99, primary_conf + 0.5 * knn_score * (1 - primary_conf))
                needs_review = primary_conf < REVIEW_CONF_THRESHOLD
                logger.info(f"Confidence boosted: classifier and retrieval agree on {primary_cat} -> {primary_conf:.3f}")
            elif knn_score > 0.3:
                disagreement = True
                logger.warning(f"Disagreement: classifier={primary_cat}({primary_conf:.2f}) vs retrieval={knn_cat}({knn_score:.2f})")
                if needs_review and knn_score > 0.35:
                    primary_cat = knn_cat
                    primary_conf = max(primary_conf, min(0.78, knn_score + 0.15))
                else:
                    primary_conf = min(primary_conf, 0.6)
                needs_review = True

        risk = assess_risk_level(primary_cat, primary_conf, redacted_text)
        cat_details = CATEGORY_INFO.get(primary_cat, {})

        all_cats_for_storage = [{"category": p["category"], "confidence": p["confidence"]} for p in cls["top_predictions"]]
        is_financial = primary_cat in FINANCIAL_CATEGORIES
        intake_complete = not is_financial
        contact_phone_hash = security.hash_phone(contact_mobile_raw) if contact_mobile_raw else None
        suspect_enc = security.encrypt(json.dumps(suspect_data)) if suspect_data else None
        victim_enc = security.encrypt(json.dumps(victim_data)) if victim_data else None

        case_id = db.create_case(
            redacted_text=redacted_text,
            sealed_original=security.encrypt(complaint_text),
            language=language,
            primary_category=primary_cat,
            primary_confidence=primary_conf,
            all_categories=all_cats_for_storage,
            risk_level=risk["level"],
            risk_score=risk["score"],
            needs_review=needs_review,
            ip_hash=client_ip_hash(),
            pii_counts=pii_counts,
            incident_time=incident_info.get("incident_time"),
            hours_since_incident=incident_info.get("hours_since"),
            suspect_details_enc=suspect_enc,
            victim_details_enc=victim_enc,
            contact_phone_hash=contact_phone_hash,
            location_state=location_state,
            location_district=location_district,
            location_police_station=location_ps,
            loss_amount_inr=loss_amount,
            women_child_track=women_child_track,
            intake_complete=intake_complete,
            initial_status='incomplete' if not intake_complete else 'registered',
        )
        db.audit(
            ip_hash=client_ip_hash(),
            endpoint="/api/predict",
            case_id=case_id,
            action="case_created",
            meta={"category": primary_cat, "needs_review": needs_review, "lang": language},
        )

        response = {
            "success": True,
            "case_id": case_id,
            "prediction": {
                "category": primary_cat,
                "confidence": round(primary_conf, 4),
                "icon": cat_details.get("icon", "🔐"),
                "description": cat_details.get("description", ""),
                "top_predictions": cls["top_predictions"],
                "co_occurring_categories": cls["co_occurring"],
                "risk_assessment": risk,
                "recommended_actions": cat_details.get("recommended_actions", []),
                "ipc_sections": cat_details.get("ipc_sections", []),
                "evidence_files": saved_files,
                "needs_review": needs_review,
                "decision_margin": cls["margin"],
                "retrieval_disagrees": disagreement,
                "retrieval_evidence": retrieval_evidence,
                "similar_cases": similar_cases,
                "pii_redacted": pii_counts,
                "incident": {
                    "incident_time": incident_info.get("incident_time"),
                    "hours_since_incident": incident_info.get("hours_since"),
                    "tier": incident_info.get("tier"),
                    "message": incident_info.get("tier_message"),
                    "missing": incident_info.get("missing", False),
                },
                "needs_txn_details": is_financial,
                "intake_complete": intake_complete,
                "routing": {
                    "state": location_state, "district": location_district,
                    "police_station": location_ps,
                },
                "women_child_track": women_child_track,
                "language": {
                    "requested": language,
                    "translated": translation_info.get("translated_used", False),
                    "translated_text": text_for_model_raw if translation_info.get("translated_used") else None,
                    "warning": translation_info.get("warning"),
                },
            },
            "timestamp": datetime.now().isoformat(),
        }

        logger.info(f"Case {case_id}: {primary_cat} (conf={primary_conf:.3f}, review={needs_review}, risk={risk['level']})")
        return jsonify(response)

    except Exception as e:
        logger.exception(f"Prediction error: {e}")
        return jsonify({"success": False, "error": "An error occurred during prediction. Please try again."}), 500


@app.route('/api/categories', methods=['GET'])
def get_categories():
    categories = []
    for name, info in CATEGORY_INFO.items():
        categories.append({
            "name": name,
            "icon": info["icon"],
            "description": info["description"],
            "ipc_sections": info["ipc_sections"],
            "severity_weight": info["severity_weight"],
        })
    return jsonify({"success": True, "categories": categories, "count": len(categories)})


@app.route('/api/stats', methods=['GET'])
def get_stats():
    if metadata is None:
        return jsonify({"success": False, "error": "Model metadata not available."}), 503
    return jsonify({
        "success": True,
        "stats": {
            "model_name": metadata.get("model_name", "Unknown"),
            "accuracy": metadata.get("accuracy", 0),
            "f1_score": metadata.get("f1_weighted", 0),
            "precision": metadata.get("precision", 0),
            "recall": metadata.get("recall", 0),
            "num_categories": metadata.get("num_categories", 0),
            "training_samples": metadata.get("total_samples", 0),
            "tfidf_features": metadata.get("tfidf_features", 0),
            "version": metadata.get("version", "1.0.0"),
            "trained_at": metadata.get("trained_at", ""),
            "all_models": metadata.get("all_models", {}),
        }
    })


def _build_prediction_payload(category, confidence, complaint_text, all_probs):
    top_indices = np.argsort(all_probs)[::-1][:5]
    top_predictions = []
    for idx in top_indices:
        cat_name = label_encoder.inverse_transform([idx])[0]
        cat_info = CATEGORY_INFO.get(cat_name, {})
        top_predictions.append({
            "category": cat_name,
            "confidence": round(float(all_probs[idx]), 4),
            "icon": cat_info.get("icon", "🔐"),
        })
    risk = assess_risk_level(category, confidence, complaint_text)
    cat_details = CATEGORY_INFO.get(category, {})
    return {
        "category": category,
        "confidence": round(float(confidence), 4),
        "icon": cat_details.get("icon", "🔐"),
        "description": cat_details.get("description", ""),
        "top_predictions": top_predictions,
        "risk_assessment": risk,
        "recommended_actions": cat_details.get("recommended_actions", []),
        "ipc_sections": cat_details.get("ipc_sections", []),
    }


@app.route('/api/refine', methods=['POST'])
@limiter.limit("30 per hour")
def refine():
    if model is None:
        return jsonify({"success": False, "error": "Model not loaded."}), 503
    data = request.get_json(silent=True) or {}
    complaint_text = (data.get('complaint') or '').strip()
    suggested_category = (data.get('suggested_category') or '').strip()
    additional_context = (data.get('additional_context') or '').strip()
    language = (data.get('language') or 'auto').strip()
    case_id = (data.get('case_id') or '').strip() or None
    if language not in SUPPORTED_LANGUAGES:
        language = 'auto'

    if not complaint_text:
        return jsonify({"success": False, "error": "Missing original 'complaint' text."}), 400
    if not suggested_category and not additional_context:
        return jsonify({"success": False, "error": "Provide a suggested category or additional context."}), 400
    if len(additional_context) > 5000:
        return jsonify({"success": False, "error": "Additional context too long (max 5000 chars)."}), 400

    valid_categories = list(label_encoder.classes_)
    if suggested_category and suggested_category not in valid_categories:
        return jsonify({"success": False, "error": f"Unknown category '{suggested_category}'."}), 400

    try:
        augmented = (complaint_text + " " + additional_context).strip()
        translation_info = translate_to_english(augmented, language)
        text_for_model_raw = translation_info["translated"]
        text_for_model, _ = security.redact_pii(text_for_model_raw)
        processed = preprocess_fn(text_for_model)
        features = tfidf.transform([processed])
        probs = model.predict_proba(features)[0] if hasattr(model, 'predict_proba') else None
        if probs is None:
            top_idx = model.predict(features)[0]
            probs = np.zeros(len(valid_categories))
            probs[top_idx] = 1.0

        model_top_idx = int(np.argmax(probs))
        model_top_cat = valid_categories[model_top_idx]
        model_top_conf = float(probs[model_top_idx])

        if suggested_category:
            suggested_idx = valid_categories.index(suggested_category)
            suggested_prob = float(probs[suggested_idx])
            user_trust_prior = 0.85
            blended = 0.55 * suggested_prob + 0.45 * user_trust_prior
            if suggested_category == model_top_cat:
                blended = min(0.97, blended + 0.05)
                agreement = True
            else:
                blended = min(0.85, blended)
                agreement = False
            final_cat = suggested_category
            final_conf = blended
            user_override = True
        else:
            final_cat = model_top_cat
            final_conf = model_top_conf
            agreement = True
            user_override = False

        adjusted_probs = probs.copy()
        if user_override:
            suggested_idx = valid_categories.index(final_cat)
            adjusted_probs[suggested_idx] = final_conf
            remaining = 1.0 - final_conf
            other_sum = sum(probs[i] for i in range(len(probs)) if i != suggested_idx)
            if other_sum > 0:
                for i in range(len(adjusted_probs)):
                    if i != suggested_idx:
                        adjusted_probs[i] = (probs[i] / other_sum) * remaining

        payload = _build_prediction_payload(final_cat, final_conf, text_for_model, adjusted_probs)
        payload["user_override"] = user_override
        payload["agreement_with_model"] = agreement
        payload["model_top"] = {
            "category": model_top_cat,
            "confidence": round(model_top_conf, 4),
        }
        payload["original_suggested_probability"] = round(float(probs[valid_categories.index(suggested_category)]), 4) if suggested_category else None
        payload["language"] = {
            "requested": language,
            "translated": translation_info.get("translated_used", False),
            "translated_text": text_for_model_raw if translation_info.get("translated_used") else None,
            "warning": translation_info.get("warning"),
        }

        if suggested_category and not agreement:
            db.queue_training(text_for_model, suggested_category, source=f"refine:{case_id or '-'}")
        db.audit(
            ip_hash=client_ip_hash(),
            endpoint="/api/refine",
            case_id=case_id,
            action="refined",
            meta={"suggested": suggested_category or None, "final": final_cat, "agree": agreement},
        )

        logger.info(f"Refined: suggested={suggested_category or '-'}, final={final_cat} (conf={final_conf:.3f}, agree={agreement})")
        return jsonify({
            "success": True,
            "refined_prediction": payload,
            "timestamp": datetime.now().isoformat(),
        })
    except Exception as e:
        logger.error(f"Refine error: {e}")
        return jsonify({"success": False, "error": "An error occurred during refinement."}), 500


@app.route('/api/languages', methods=['GET'])
def get_languages():
    langs = []
    for code, info in SUPPORTED_LANGUAGES.items():
        langs.append({
            "code": code,
            "name": info["name"],
            "native": info["native"],
            "group": info["group"],
        })
    return jsonify({
        "success": True,
        "languages": langs,
        "translator_available": TRANSLATOR_AVAILABLE,
        "count": len(langs),
    })


@app.route('/api/feedback', methods=['POST'])
@limiter.limit("12 per hour")
def submit_feedback():
    data = request.get_json(silent=True) or {}

    try:
        overall_rating = int(data.get('overall_rating', 0))
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "overall_rating must be an integer 1-5."}), 400
    if overall_rating < 1 or overall_rating > 5:
        return jsonify({"success": False, "error": "overall_rating must be between 1 and 5."}), 400

    def _opt_int(key):
        val = data.get(key)
        if val in (None, ''):
            return None
        try:
            n = int(val)
        except (TypeError, ValueError):
            return None
        return n if 1 <= n <= 5 else None

    helpfulness = _opt_int('helpfulness')
    clarity = _opt_int('clarity')

    category_correct = (data.get('category_correct') or '').strip().lower() or None
    if category_correct and category_correct not in ('yes', 'no', 'unsure'):
        category_correct = None

    would_recommend = (data.get('would_recommend') or '').strip().lower() or None
    if would_recommend and would_recommend not in ('yes', 'no', 'maybe'):
        would_recommend = None

    comments = (data.get('comments') or '').strip()
    if len(comments) > 5000:
        return jsonify({"success": False, "error": "Comments too long (max 5000 chars)."}), 400

    contact = (data.get('contact') or '').strip()
    if len(contact) > 200:
        return jsonify({"success": False, "error": "Contact field too long."}), 400

    anonymous = 0 if data.get('anonymous') is False else 1
    if anonymous:
        contact = ''

    predicted_category = (data.get('predicted_category') or '').strip() or None
    case_id = (data.get('case_id') or '').strip() or None

    try:
        with db.conn() as c:
            cur = c.cursor()
            cur.execute(
                """INSERT INTO victim_feedback
                   (submitted_at, case_id, predicted_category, overall_rating, category_correct,
                    helpfulness, clarity, would_recommend, comments, anonymous, contact)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (datetime.utcnow().isoformat(), case_id, predicted_category, overall_rating,
                 category_correct, helpfulness, clarity, would_recommend, comments, anonymous, contact),
            )
            feedback_id = cur.lastrowid
        db.audit(ip_hash=client_ip_hash(), endpoint="/api/feedback", case_id=case_id,
                 action="feedback_submitted", meta={"rating": overall_rating, "category_correct": category_correct})
        logger.info(f"Feedback #{feedback_id}: rating={overall_rating}, cat={predicted_category}")
        return jsonify({"success": True, "feedback_id": feedback_id, "message": "Thanks — your feedback has been recorded."})
    except Exception as e:
        logger.error(f"Feedback save error: {e}")
        return jsonify({"success": False, "error": "Could not save feedback. Please try again."}), 500


@app.route('/api/feedback/summary', methods=['GET'])
def feedback_summary():
    try:
        with db.conn() as c:
            cur = c.cursor()
            cur.execute("SELECT COUNT(*), AVG(overall_rating), AVG(helpfulness), AVG(clarity) FROM victim_feedback")
            count, avg_rating, avg_help, avg_clarity = cur.fetchone()
            cur.execute("SELECT category_correct, COUNT(*) FROM victim_feedback GROUP BY category_correct")
            correct_breakdown = {row[0] or 'unspecified': row[1] for row in cur.fetchall()}
        return jsonify({
            "success": True,
            "summary": {
                "total_responses": count or 0,
                "avg_overall_rating": round(avg_rating, 2) if avg_rating else None,
                "avg_helpfulness": round(avg_help, 2) if avg_help else None,
                "avg_clarity": round(avg_clarity, 2) if avg_clarity else None,
                "category_correctness": correct_breakdown,
            }
        })
    except Exception as e:
        logger.error(f"Feedback summary error: {e}")
        return jsonify({"success": False, "error": "Could not load feedback summary."}), 500


@app.route('/api/case/<case_id>/transaction', methods=['POST'])
@limiter.limit("30 per hour")
def submit_transaction(case_id):
    row = db.get_case(case_id)
    if not row:
        return jsonify({"success": False, "error": "Case not found."}), 404
    data = request.get_json(silent=True) or {}
    txn = _clean_dict(
        data,
        ['txn_id', 'txn_date', 'amount_inr', 'payment_method',
         'payer_bank', 'payer_account', 'payee_bank', 'payee_account',
         'payee_upi_id', 'merchant_or_recipient', 'description'],
        max_len=300,
    )
    if not txn or not txn.get('amount_inr'):
        return jsonify({"success": False, "error": "Transaction details require at least an amount."}), 400
    try:
        loss_amt = float(txn.get('amount_inr'))
    except (TypeError, ValueError):
        loss_amt = None
    txn_enc = security.encrypt(json.dumps(txn))
    db.update_case_fields(
        case_id,
        transaction_details_enc=txn_enc,
        loss_amount_inr=loss_amt,
        intake_complete=1,
        status='registered',
    )
    db.add_case_action(
        case_id, actor='victim',
        action='transaction_submitted',
        public_note=f"Transaction details submitted. Amount: ₹{loss_amt:,.0f}" if loss_amt else "Transaction details submitted.",
    )
    db.audit(ip_hash=client_ip_hash(), endpoint="/api/case/transaction", case_id=case_id, action="txn_added")
    return jsonify({"success": True, "case_id": case_id, "loss_amount_inr": loss_amt})


@app.route('/api/case/<case_id>', methods=['GET'])
@limiter.limit("60 per hour")
def case_status(case_id):
    row = db.get_case(case_id)
    if not row:
        return jsonify({"success": False, "error": "Case not found."}), 404
    actions = db.get_case_actions(case_id, public_only=True)
    return jsonify({
        "success": True,
        "case": {
            "case_id": row["case_id"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "language": row["language"],
            "primary_category": row["primary_category"],
            "primary_confidence": row["primary_confidence"],
            "risk_level": row["risk_level"],
            "risk_score": row["risk_score"],
            "needs_review": bool(row["needs_review"]),
            "status": row["status"],
            "assigned_officer": row["assigned_officer"],
            "redacted_text": row["redacted_text"],
            "location_state": row["location_state"],
            "location_district": row["location_district"],
            "location_police_station": row["location_police_station"],
            "loss_amount_inr": row["loss_amount_inr"],
            "intake_complete": bool(row["intake_complete"]),
            "women_child_track": bool(row["women_child_track"]),
            "incident_time": row["incident_time"],
            "hours_since_incident": row["hours_since_incident"],
            "actions": actions,
        }
    })


@app.route('/api/admin/cases', methods=['GET'])
@require_admin
def admin_cases():
    status = request.args.get('status')
    category = request.args.get('category')
    limit = min(int(request.args.get('limit', 200)), 1000)
    offset = max(int(request.args.get('offset', 0)), 0)
    cases = db.list_cases(status=status, category=category, limit=limit, offset=offset)
    return jsonify({"success": True, "cases": cases, "count": len(cases)})


@app.route('/api/admin/case/<case_id>', methods=['GET'])
@require_admin
def admin_case_detail(case_id):
    row = db.get_case(case_id)
    if not row:
        return jsonify({"success": False, "error": "Case not found."}), 404
    try:
        original = security.decrypt(row["sealed_original"])
    except Exception:
        original = None
    db.audit(ip_hash=client_ip_hash(), endpoint="/api/admin/case", case_id=case_id, action="admin_viewed_original")
    out = dict(row)
    out["sealed_original"] = None
    out["original_text"] = original
    out["all_categories"] = json.loads(row["all_categories"]) if row["all_categories"] else []
    out["pii_counts"] = json.loads(row["pii_counts"]) if row["pii_counts"] else {}
    out["needs_review"] = bool(row["needs_review"])
    return jsonify({"success": True, "case": out})


VALID_STATUSES = ('registered', 'under_review', 'forwarded_to_lea', 'action_taken', 'resolved', 'rejected', 'incomplete', 'new', 'in_review', 'assigned')
STATUS_PUBLIC_MESSAGES = {
    'registered': 'Complaint registered and routed for triage.',
    'under_review': 'Case is being reviewed by a cyber crime officer.',
    'forwarded_to_lea': 'Case forwarded to the local law enforcement agency.',
    'action_taken': 'Investigative action has been initiated.',
    'resolved': 'Case has been resolved and closed.',
    'rejected': 'Case was reviewed and does not require further action.',
    'in_review': 'Case is being reviewed by a cyber crime officer.',
    'assigned': 'Case has been assigned to an investigating officer.',
}


@app.route('/api/admin/case/<case_id>/status', methods=['POST'])
@require_admin
def admin_case_update(case_id):
    data = request.get_json(silent=True) or {}
    new_status = (data.get('status') or '').strip()
    officer = (data.get('assigned_officer') or '').strip() or None
    public_note = (data.get('public_note') or '').strip() or None
    internal_note = (data.get('internal_note') or '').strip() or None
    if new_status and new_status not in VALID_STATUSES:
        return jsonify({"success": False, "error": "Invalid status."}), 400
    db.update_case_status(case_id, new_status or 'new', assigned_officer=officer)
    auto_msg = STATUS_PUBLIC_MESSAGES.get(new_status)
    db.add_case_action(
        case_id, actor=officer or 'admin',
        action=f"status:{new_status or 'updated'}",
        public_note=public_note or auto_msg,
        internal_note=internal_note,
    )
    db.audit(ip_hash=client_ip_hash(), endpoint="/api/admin/case/status", case_id=case_id,
             action="status_updated", meta={"status": new_status, "officer": officer})
    return jsonify({"success": True})


@app.route('/api/admin/case/<case_id>/note', methods=['POST'])
@require_admin
def admin_case_note(case_id):
    data = request.get_json(silent=True) or {}
    public_note = (data.get('public_note') or '').strip() or None
    internal_note = (data.get('internal_note') or '').strip() or None
    if not public_note and not internal_note:
        return jsonify({"success": False, "error": "Provide a public or internal note."}), 400
    officer = (data.get('officer') or 'admin').strip()
    db.add_case_action(case_id, actor=officer, action="note", public_note=public_note, internal_note=internal_note)
    db.audit(ip_hash=client_ip_hash(), endpoint="/api/admin/case/note", case_id=case_id, action="note_added")
    return jsonify({"success": True})


@app.route('/api/admin/metrics', methods=['GET'])
@require_admin
def admin_metrics():
    return jsonify({"success": True, "metrics": db.metrics_summary()})


@app.route('/api/admin/retrain', methods=['POST'])
@require_admin
def admin_retrain():
    import subprocess
    import sys
    queue_path = os.path.join("feedback", "training_queue_export.jsonl")
    with db.conn() as c:
        rows = c.execute("SELECT redacted_text, corrected_category FROM training_queue WHERE applied = 0").fetchall()
        with open(queue_path, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps({"text": r["redacted_text"], "category": r["corrected_category"]}) + "\n")
        c.execute("UPDATE training_queue SET applied = 1 WHERE applied = 0")
    db.audit(ip_hash=client_ip_hash(), endpoint="/api/admin/retrain", action="retrain_triggered",
             meta={"queue_size": len(rows)})
    try:
        proc = subprocess.Popen([sys.executable, "train_model.py"], cwd=os.path.dirname(os.path.abspath(__file__)) or ".")
        return jsonify({"success": True, "queue_exported": len(rows), "pid": proc.pid, "message": "Retraining started in background."})
    except Exception as e:
        logger.error(f"Retrain spawn failed: {e}")
        return jsonify({"success": False, "error": "Could not start retraining."}), 500


@app.route('/admin')
def admin_page():
    return send_from_directory('static', 'admin.html')


@app.route('/lookup')
def lookup_page():
    return send_from_directory('static', 'lookup.html')


@app.route('/awareness')
def awareness_page():
    return send_from_directory('static', 'awareness.html')


_AWARENESS_CACHE = {"data": None}


_LOCATIONS_CACHE = {"data": None}


SESSION_SECRET = os.environ.get("SESSION_SECRET", "").encode() or secrets.token_bytes(32)


def _sign_session(phone_hash: str, ttl_hours: int = 24) -> str:
    expires = int((datetime.utcnow() + timedelta(hours=ttl_hours)).timestamp())
    payload = f"{phone_hash}|{expires}".encode()
    sig = hmac.new(SESSION_SECRET, payload, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(payload + b"|" + base64.urlsafe_b64encode(sig)).decode()


def _verify_session(token: str):
    try:
        raw = base64.urlsafe_b64decode(token.encode())
        parts = raw.split(b"|")
        if len(parts) != 3:
            return None
        phone_hash, expires_b, sig_b = parts
        payload = phone_hash + b"|" + expires_b
        expected = hmac.new(SESSION_SECRET, payload, hashlib.sha256).digest()
        sig = base64.urlsafe_b64decode(sig_b)
        if not hmac.compare_digest(expected, sig):
            return None
        if int(expires_b.decode()) < int(datetime.utcnow().timestamp()):
            return None
        return phone_hash.decode()
    except Exception:
        return None


def _current_session_phone_hash():
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return _verify_session(auth[7:])
    return None


@app.route('/api/otp/request', methods=['POST'])
@limiter.limit("6 per hour")
def otp_request():
    data = request.get_json(silent=True) or {}
    phone = (data.get('phone') or '').strip()
    if not phone or not security.normalize_phone(phone):
        return jsonify({"success": False, "error": "Valid 10-digit phone required."}), 400
    phone_hash = security.hash_phone(phone)
    otp = f"{secrets.randbelow(900000) + 100000}"
    otp_hash = security.hash_otp(otp, phone_hash)
    db.store_otp(phone_hash, otp_hash, ttl_minutes=5)
    db.audit(ip_hash=client_ip_hash(), endpoint="/api/otp/request", action="otp_requested", meta={"phone_hash": phone_hash[:8]})
    logger.info(f"[DEV-OTP] phone={security.normalize_phone(phone)} otp={otp}  (no SMS gateway configured)")
    return jsonify({
        "success": True,
        "message": "OTP sent. (In dev mode, OTP is printed to the server console.)",
        "expires_in_seconds": 300,
        "dev_otp": otp if os.environ.get("SHOW_DEV_OTP", "1") == "1" else None,
    })


@app.route('/api/otp/verify', methods=['POST'])
@limiter.limit("12 per hour")
def otp_verify():
    data = request.get_json(silent=True) or {}
    phone = (data.get('phone') or '').strip()
    otp = (data.get('otp') or '').strip()
    if not phone or not otp:
        return jsonify({"success": False, "error": "Phone and OTP required."}), 400
    phone_hash = security.hash_phone(phone)
    otp_hash = security.hash_otp(otp, phone_hash)
    ok, msg = db.verify_otp(phone_hash, otp_hash)
    if not ok:
        return jsonify({"success": False, "error": msg}), 401
    token = _sign_session(phone_hash, ttl_hours=24)
    db.audit(ip_hash=client_ip_hash(), endpoint="/api/otp/verify", action="otp_verified", meta={"phone_hash": phone_hash[:8]})
    return jsonify({"success": True, "token": token, "expires_in_hours": 24})


@app.route('/api/me/cases', methods=['GET'])
def my_cases():
    phone_hash = _current_session_phone_hash()
    if not phone_hash:
        return jsonify({"success": False, "error": "Login required."}), 401
    cases = db.cases_for_phone_hash(phone_hash, limit=100)
    return jsonify({"success": True, "cases": cases, "count": len(cases)})


@app.route('/me')
def me_page():
    return send_from_directory('static', 'me.html')


@app.route('/api/clusters', methods=['GET'])
@limiter.limit("60 per hour")
def api_clusters():
    category_filter = request.args.get('category')
    data = cluster_engine.get(db.list_all_for_clustering)
    if category_filter:
        cats = [c for c in data.get("categories", []) if c["category"] == category_filter]
    else:
        cats = data.get("categories", [])
    return jsonify({
        "success": True,
        "rebuilt_at": data.get("rebuilt_at"),
        "total_clusters": sum(len(c["clusters"]) for c in cats),
        "categories": cats,
    })


@app.route('/api/case/<case_id>/cluster', methods=['GET'])
@limiter.limit("60 per hour")
def api_case_cluster(case_id):
    row = db.get_case(case_id)
    if not row:
        return jsonify({"success": False, "error": "Case not found."}), 404
    cluster_engine.get(db.list_all_for_clustering)
    cl = cluster_engine.find_cluster_for_case(case_id)
    if not cl:
        return jsonify({"success": True, "cluster": None, "message": "No similar cases found yet."})
    return jsonify({"success": True, "cluster": cl})


@app.route('/api/admin/clusters/rebuild', methods=['POST'])
@require_admin
def admin_rebuild_clusters():
    data = cluster_engine.rebuild(db.list_all_for_clustering())
    db.audit(ip_hash=client_ip_hash(), endpoint="/api/admin/clusters/rebuild", action="clusters_rebuilt",
             meta={"total_clusters": data.get("total_clusters", 0)})
    return jsonify({"success": True, "total_clusters": data.get("total_clusters", 0), "total_grouped_cases": data.get("total_grouped_cases", 0)})


@app.route('/clusters')
def clusters_page():
    return send_from_directory('static', 'clusters.html')


@app.route('/api/locations', methods=['GET'])
def api_locations():
    if _LOCATIONS_CACHE["data"] is None:
        path = os.path.join('dataset', 'locations.json')
        try:
            with open(path, 'r', encoding='utf-8') as f:
                _LOCATIONS_CACHE["data"] = json.load(f)
        except Exception as e:
            logger.error(f"Locations load failed: {e}")
            return jsonify({"success": False, "error": "Locations not available."}), 500
    return jsonify({"success": True, **_LOCATIONS_CACHE["data"]})


@app.route('/api/awareness', methods=['GET'])
def api_awareness():
    if request.args.get('refresh') == '1':
        _AWARENESS_CACHE["data"] = None
    if _AWARENESS_CACHE["data"] is None:
        path = os.path.join('dataset', 'awareness_content.json')
        try:
            with open(path, 'r', encoding='utf-8') as f:
                _AWARENESS_CACHE["data"] = json.load(f)
        except Exception as e:
            logger.error(f"Awareness content load failed: {e}")
            return jsonify({"success": False, "error": "Content not available."}), 500
    return jsonify({"success": True, "content": _AWARENESS_CACHE["data"]})


@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "healthy" if model is not None else "degraded",
        "model_loaded": model is not None,
        "timestamp": datetime.now().isoformat(),
        "version": metadata.get("version", "1.0.0") if metadata else "0.0.0",
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    print(f"Starting CyberShield on http://localhost:{port}  (model: {metadata.get('model_name', 'NOT LOADED') if metadata else 'NOT LOADED'})")
    app.run(host="0.0.0.0", port=port, debug=debug)
