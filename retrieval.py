import json
import os
import threading
from typing import List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

CURATED_PATH = os.path.join("dataset", "curated_examples.json")


CURATED_EXAMPLES = {
    "Online Financial Fraud": [
        "Someone impersonating my bank called and asked for the OTP. I shared it and money was debited via UPI.",
        "I scanned a QR code from a Marketplace buyer and money was deducted from my account instead of credited.",
        "I paid a processing fee for a loan that was advertised online. The lender vanished after taking the fee.",
    ],
    "Phishing / Vishing": [
        "Got an SMS asking me to update KYC at a link that looked like my bank's website. I entered card details and OTP.",
        "A fake email from the income tax department asked me to claim a refund via a portal that looked official.",
    ],
    "Cryptocurrency Crime": [
        "A Telegram group lured me into a crypto trading platform. After deposits, withdrawals are blocked until I pay 'tax'.",
        "I signed a MetaMask transaction on a fake airdrop site and my wallet was drained instantly.",
    ],
    "Cyberbullying / Harassment": [
        "Someone is posting morphed photos of me on Instagram and threatening to share them publicly unless I pay.",
        "I am being stalked on multiple platforms by an ex partner who keeps creating new fake accounts.",
    ],
    "Identity Theft": [
        "My PAN was used to open a company and bank accounts I never authorized; income tax notices keep arriving.",
        "Loans in my name appeared on my credit report; someone misused my Aadhaar at an AePS device.",
    ],
    "Hacking / Unauthorized Access": [
        "My email account was accessed from another country and the password was changed. Recovery options were altered.",
        "Our company website was defaced and the admin password no longer works.",
    ],
    "Ransomware / Malware": [
        "All files have a new extension and a ransom note demands Bitcoin for the decryption key.",
        "Antivirus is disabled and unknown processes are encrypting documents on my office laptop.",
    ],
    "Data Breach": [
        "Customer records from our database were posted on a forum; we discovered the leak from a news article.",
        "Internal HR data was exfiltrated by an attacker who exploited a misconfigured S3 bucket.",
    ],
    "Cyber Terrorism": [
        "A group is threatening to attack critical power infrastructure online and demanding ransom.",
        "Social media accounts are radicalizing minors and coordinating threats against a public building.",
    ],
    "Online Trafficking": [
        "A Telegram channel is selling narcotics with delivery via courier and accepting crypto payments.",
        "Job offers abroad turned out to be a trafficking operation; passports were taken on arrival.",
    ],
    "Online Gambling / Betting": [
        "I lost money on a betting app that disabled withdrawals after my deposits.",
        "A fantasy cricket platform refuses to pay out winnings and account verification keeps failing.",
    ],
    "Social Media Crime": [
        "A fake profile is impersonating me and asking my friends for money.",
        "A page is defaming my business with false allegations and refuses to take down the posts.",
    ],
    "Matrimonial Fraud": [
        "A profile on a marriage site cheated me out of money after promising marriage and a foreign visa.",
        "After roka, the boy's family demanded additional dowry and is now refusing to return the gold.",
    ],
    "Business Email Compromise (BEC)": [
        "Our CFO received an email from the CEO's spoofed domain asking for an urgent wire transfer.",
        "A vendor invoice was modified mid-thread; payment landed in an attacker controlled account.",
    ],
    "Online Job Fraud": [
        "I was asked to pay a registration fee for a job that never materialized; recruiter is unreachable.",
        "A work from home task scam paid small amounts initially then asked for a deposit to unlock bigger tasks.",
    ],
    "Child Safety / CSAM Reporting": [
        "A predator is grooming a minor on a gaming chat platform.",
        "A Telegram group is distributing child sexual abuse material; reporting it for takedown and investigation.",
    ],
    "Intellectual Property Theft": [
        "Counterfeit listings of our trademarked product appeared on a marketplace.",
        "Our proprietary source code was uploaded to a public repository by a former employee.",
    ],
    "Other Cyber Crime": [
        "My SIM was swapped without my consent and used to take over online accounts.",
        "Our public website is under a DDoS attack and customers can't reach our services.",
    ],
}


class CaseIndex:
    def __init__(self, preprocess_fn):
        self._preprocess = preprocess_fn
        self._lock = threading.RLock()
        self._vectorizer: Optional[TfidfVectorizer] = None
        self._matrix = None
        self._records: List[Tuple[str, str, str]] = []
        self._initialized = False

    def _curated_records(self) -> List[Tuple[str, str, str]]:
        out = []
        for cat, examples in CURATED_EXAMPLES.items():
            for i, ex in enumerate(examples):
                out.append((f"CURATED-{cat[:8]}-{i}", ex, cat))
        return out

    def rebuild(self, db_records: List[Tuple[str, str, str]]):
        with self._lock:
            records = list(db_records) + self._curated_records()
            records = [r for r in records if r[1] and r[1].strip() and r[2]]
            if not records:
                self._initialized = False
                return
            corpus = [self._preprocess(r[1]) for r in records]
            corpus = [c if c else "x" for c in corpus]
            self._vectorizer = TfidfVectorizer(max_features=10000, ngram_range=(1, 2), min_df=1)
            self._matrix = self._vectorizer.fit_transform(corpus)
            self._records = records
            self._initialized = True

    def search(self, text: str, top_k: int = 5) -> List[dict]:
        with self._lock:
            if not self._initialized or self._vectorizer is None:
                return []
            processed = self._preprocess(text) or "x"
            q = self._vectorizer.transform([processed])
            sims = cosine_similarity(q, self._matrix)[0]
            order = np.argsort(sims)[::-1][:top_k]
            results = []
            for idx in order:
                if sims[idx] < 0.05:
                    continue
                rid, rtext, rcat = self._records[idx]
                snippet = rtext if len(rtext) <= 240 else rtext[:240] + "..."
                results.append({
                    "id": rid,
                    "category": rcat,
                    "similarity": round(float(sims[idx]), 4),
                    "snippet": snippet,
                    "source": "curated" if rid.startswith("CURATED-") else "past_case",
                })
            return results

    def knn_vote(self, text: str, k: int = 7) -> Optional[Tuple[str, float]]:
        results = self.search(text, top_k=k * 3)
        curated = [r for r in results if r["source"] == "curated"]
        if not curated:
            return None
        curated = curated[:k]
        weights = {}
        for r in curated:
            weights[r["category"]] = weights.get(r["category"], 0.0) + r["similarity"]
        total = sum(weights.values()) or 1.0
        best_cat = max(weights, key=weights.get)
        return best_cat, weights[best_cat] / total
