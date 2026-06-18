import pytest

from app import preprocess_text, ALL_STOPWORDS, HINDI_STOPWORDS


class TestPreprocessText:
    def test_returns_string(self):
        assert isinstance(preprocess_text("hello world"), str)

    def test_handles_non_string(self):
        assert preprocess_text(None) == ""
        assert preprocess_text(12345) == ""

    def test_lowercases_input(self):
        out = preprocess_text("HACKED my INSTAGRAM account")
        assert "HACKED" not in out
        assert "instagram" in out

    def test_strips_urls(self):
        out = preprocess_text("Visit https://malicious.example.com/scam now")
        assert "malicious" not in out
        assert "https" not in out

    def test_strips_email_addresses(self):
        out = preprocess_text("Contact scammer@evil.com immediately")
        assert "@" not in out
        assert "scammer" not in out

    def test_strips_indian_phone_numbers(self):
        out = preprocess_text("Call me at 9876543210 or +91-9876543210")
        assert "9876543210" not in out

    def test_replaces_rupee_amount_with_token(self):
        out = preprocess_text("They stole Rs. 50,000 from my account")
        assert not any(ch.isdigit() for ch in out)
        assert "money" in out and "amount" in out

    def test_replaces_aadhaar_pattern(self):
        out = preprocess_text("My Aadhaar 1234-5678-9012 was misused")
        assert "1234" not in out

    def test_removes_english_stopwords(self):
        out = preprocess_text("the and is of are")
        assert out.strip() == ""

    def test_removes_hindi_stopwords(self):
        out = preprocess_text("sir please mera paisa ka hai aur kya kare")
        for word in ["sir", "please", "mera", "kya"]:
            assert word in HINDI_STOPWORDS
            assert word not in out.split()

    def test_keeps_meaningful_keywords(self):
        out = preprocess_text("Hackers encrypted my files and demanded Bitcoin ransom")
        for keyword in ["hacker", "encrypted", "file", "bitcoin", "ransom"]:
            assert keyword in out.lower()

    def test_lemmatization_normalizes_plurals(self):
        out = preprocess_text("attackers stole accounts and files")
        assert "attacker" in out
        assert "account" in out
        assert "file" in out

    def test_short_tokens_dropped(self):
        out = preprocess_text("an it is on go")
        assert out.strip() == ""

    def test_empty_input(self):
        assert preprocess_text("") == ""
        assert preprocess_text("    ") == ""

    def test_stopword_union_includes_both(self):
        assert HINDI_STOPWORDS.issubset(ALL_STOPWORDS)
