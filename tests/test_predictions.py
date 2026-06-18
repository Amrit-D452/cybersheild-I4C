import pytest

GOLDEN_COMPLAINTS = [
    ("fin-1", "Online Financial Fraud",
     "I received a call from an SBI bank executive saying my debit card "
     "was blocked. He took my card number, CVV, expiry, and OTP. Within "
     "five minutes Rs. 78,000 was debited via UPI in three transactions."),
    ("fin-2", "Online Financial Fraud",
     "I sold my old refrigerator on OLX. The buyer asked me to scan a QR "
     "code to receive Rs. 4,000 advance. Instead Rs. 22,000 was debited "
     "from my HDFC account."),
    ("crypto-1", "Cryptocurrency Crime",
     "I was added to a Telegram group called Crypto Crorepati. The admin "
     "showed huge profit screenshots from a Bitcoin platform. I deposited "
     "Rs. 2 lakh and the dashboard doubled. When I tried to withdraw they "
     "demanded 30% tax. The platform is now offline and the admin blocked me."),
    ("crypto-2", "Cryptocurrency Crime",
     "I connected my MetaMask wallet to a free token airdrop site. Within "
     "10 seconds of signing the contract all my ETH worth Rs. 12 lakh was "
     "drained to an unknown wallet address."),
    ("matri-1", "Matrimonial Fraud",
     "I registered on Shaadi.com. A man claiming to be an NRI doctor in "
     "Canada contacted me. After two months of video calls he sent a "
     "parcel with so-called gifts. A fake customs officer then demanded "
     "Rs. 1.5 lakh as clearance fee. After I paid, both the man and the "
     "profile disappeared."),
    ("matri-2", "Matrimonial Fraud",
     "Through Jeevansathi a marriage was fixed. After roka and giving "
     "gold worth Rs. 5 lakh, the boy's family demanded an additional car "
     "and Rs. 10 lakh dowry. When we refused they broke the engagement "
     "and refused to return the jewelry."),
    ("bec-1", "Business Email Compromise (BEC)",
     "Our company received an email appearing to be from our CEO "
     "instructing finance to wire Rs. 50 lakh to a new vendor account in "
     "Hong Kong urgently. The sender domain was 'cornpany' instead of "
     "our actual 'company' domain. Funds were transferred before the "
     "spoof was noticed."),
    ("bec-2", "Business Email Compromise (BEC)",
     "Our long time supplier's email account was compromised. We "
     "received a routine invoice with their bank details changed. We "
     "paid Rs. 18 lakh to the new account before the supplier called to "
     "ask why payment was delayed."),
    ("job-1", "Online Job Fraud",
     "I applied for an Amazon HR position on Naukri.com. A recruiter "
     "sent me an offer letter and asked me to pay Rs. 25,000 as "
     "registration and document verification fee. After paying, the "
     "recruiter stopped responding and the offer letter turned out to be "
     "fake."),
    ("job-2", "Online Job Fraud",
     "Got WhatsApp message offering work from home, like YouTube videos "
     "and earn Rs. 50 per task. After 30 tasks the app showed Rs. 1500 "
     "earnings. To withdraw they asked me to upgrade with Rs. 5000 "
     "deposit. I kept paying chasing earnings, total loss Rs. 60,000."),
    ("csam-1", "Child Safety / CSAM Reporting",
     "I am a parent. An unknown adult has been chatting with my "
     "12-year-old daughter on Instagram for the past three weeks. They "
     "asked her for personal photos and tried to convince her to video "
     "call alone. She has now refused to use the phone out of fear."),
    ("csam-2", "Child Safety / CSAM Reporting",
     "I want to report a Telegram group with 5000 members where users "
     "are openly sharing and trading child sexual abuse material. I "
     "joined while searching for a parenting group and was horrified. I "
     "have the group link and screenshots."),
    ("ipr-1", "Intellectual Property Theft",
     "Our startup spent five years developing our core trading software. "
     "A former engineer exfiltrated the entire source code repository "
     "when leaving and has launched a competing product with identical "
     "features under a different brand."),
    ("ipr-2", "Intellectual Property Theft",
     "Our patented kitchen-appliance design is being copied and sold on "
     "Amazon by sellers from China. Over 200 listings use our exact "
     "photos and technical specifications. We are losing significant "
     "revenue."),
    ("idt-1", "Identity Theft",
     "Someone used my Aadhaar XXXX-XXXX-4532 to take a loan of "
     "Rs. 3 lakh from ICICI bank. I never applied for any loan. I "
     "discovered it through a collection notice."),
    ("phish-1", "Phishing / Vishing",
     "I received an email exactly resembling HDFC bank asking me to "
     "update my account urgently. I entered my net banking credentials "
     "on the fake site and Rs. 1.2 lakh was stolen within minutes."),
    ("phish-2", "Phishing / Vishing",
     "A caller claiming to be from Mumbai Police said an arrest warrant "
     "was issued against me for money laundering. He kept me on call for "
     "five hours while I transferred Rs. 4 lakh to a 'verification' account."),
    ("hack-1", "Hacking / Unauthorized Access",
     "My Instagram account was hacked. The attacker changed my password "
     "and email, posted extremist content, and is messaging my 10,000 "
     "followers with phishing links. I cannot recover the account."),
    ("hack-2", "Hacking / Unauthorized Access",
     "Our company server was compromised through an unpatched VPN. "
     "Attackers had access for three months and exfiltrated 200GB of "
     "sensitive client data."),
    ("ransom-1", "Ransomware / Malware",
     "All files on my company computer and connected drives are "
     "encrypted with .lockbit extension. A note on screen demands 2 "
     "Bitcoin for decryption. Our business is completely halted."),
    ("ransom-2", "Ransomware / Malware",
     "Our hospital network was hit by ransomware. Patient records of "
     "3000 patients are encrypted. The attackers want 5 Bitcoin and we "
     "cannot access any medical history or prescriptions."),
    ("harass-1", "Cyberbullying / Harassment",
     "My ex-boyfriend is sharing my private intimate photos on Instagram "
     "and threatening to send them to my family and workplace unless I "
     "pay him Rs. 50,000."),
    ("harass-2", "Cyberbullying / Harassment",
     "I have been receiving death threats on Twitter from an anonymous "
     "account for the past month. The threats mention my daily routine "
     "and the places I visit, which means they are stalking me."),
    ("gamble-1", "Online Gambling / Betting",
     "I was lured into a betting app called Lucky777 through a Telegram "
     "group. I initially won small amounts but eventually lost Rs. 3 "
     "lakh. The app manipulates results and refuses withdrawals."),
    ("social-1", "Social Media Crime",
     "Someone created a fake Facebook profile using my name and photos. "
     "They are messaging my friends and family asking for emergency "
     "money in my name. Several people have already paid."),
    ("data-1", "Data Breach",
     "Our company database was breached and 50,000 customer records "
     "including names, emails, phone numbers, and Aadhaar numbers were "
     "leaked on a dark web forum. Discovered via dark-web monitoring."),
    ("terror-1", "Cyber Terrorism",
     "Our school received an email threatening a bomb attack unless we "
     "pay Rs. 50 lakh in cryptocurrency. The email contains specific "
     "details about classroom layouts and a deadline."),
    ("traffick-1", "Online Trafficking",
     "I was offered a job in Cambodia through a Telegram channel. On "
     "arriving my passport was confiscated and I was forced to work in a "
     "scam call center. I managed to escape and can identify the "
     "recruiters' profiles."),
    ("other-1", "Other Cyber Crime",
     "My Jio mobile number was SIM swapped without my knowledge. A "
     "duplicate SIM was issued and used to receive OTPs. By the time I "
     "noticed, Rs. 4 lakh had been transferred from my accounts."),
]


@pytest.fixture(scope="module")
def trained_pipeline(flask_client):
    import app as app_module
    return {
        "model": app_module.model,
        "tfidf": app_module.tfidf,
        "label_encoder": app_module.label_encoder,
        "preprocess": app_module.preprocess_fn,
    }


def _predict(pipeline, text):
    processed = pipeline["preprocess"](text)
    features = pipeline["tfidf"].transform([processed])
    idx = pipeline["model"].predict(features)[0]
    return pipeline["label_encoder"].inverse_transform([idx])[0]


@pytest.mark.parametrize("cid,expected,text", GOLDEN_COMPLAINTS,
                         ids=[c[0] for c in GOLDEN_COMPLAINTS])
def test_golden_complaint_top_or_top3(cid, expected, text, trained_pipeline, flask_client):
    response = flask_client.post("/api/predict", json={"complaint": text}).get_json()
    assert response["success"] is True
    pred = response["prediction"]
    top3 = [p["category"] for p in pred["top_predictions"][:3]]
    assert expected in top3, (
        f"[{cid}] expected '{expected}' in top-3, got {top3} "
        f"(predicted '{pred['category']}' @ {pred['confidence']:.2%})"
    )


def test_overall_top1_accuracy_threshold(trained_pipeline):
    correct = 0
    failures = []
    for cid, expected, text in GOLDEN_COMPLAINTS:
        predicted = _predict(trained_pipeline, text)
        if predicted == expected:
            correct += 1
        else:
            failures.append((cid, expected, predicted))
    accuracy = correct / len(GOLDEN_COMPLAINTS)
    assert accuracy >= 0.70, (
        f"Top-1 accuracy {accuracy:.1%} below 70% threshold. "
        f"Failures: {failures}"
    )
