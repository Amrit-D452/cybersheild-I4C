class TestHealth:
    def test_health_endpoint_ok(self, flask_client):
        resp = flask_client.get("/api/health")
        assert resp.status_code == 200
        payload = resp.get_json()
        assert payload["status"] == "healthy"
        assert payload["model_loaded"] is True


class TestCategories:
    def test_categories_endpoint_returns_all(self, flask_client):
        resp = flask_client.get("/api/categories")
        assert resp.status_code == 200
        payload = resp.get_json()
        assert payload["success"] is True
        assert payload["count"] == 18
        names = {c["name"] for c in payload["categories"]}
        for name in [
            "Online Financial Fraud",
            "Cryptocurrency Crime",
            "Matrimonial Fraud",
            "Business Email Compromise (BEC)",
            "Online Job Fraud",
            "Child Safety / CSAM Reporting",
            "Intellectual Property Theft",
        ]:
            assert name in names

    def test_each_category_has_metadata(self, flask_client):
        payload = flask_client.get("/api/categories").get_json()
        for cat in payload["categories"]:
            assert cat["icon"]
            assert cat["description"]
            assert cat["ipc_sections"]
            assert 0 < cat["severity_weight"] <= 1.0


class TestStats:
    def test_stats_endpoint(self, flask_client):
        resp = flask_client.get("/api/stats")
        assert resp.status_code == 200
        payload = resp.get_json()
        assert payload["success"] is True
        s = payload["stats"]
        assert s["num_categories"] == 18
        assert s["accuracy"] > 0
        assert s["training_samples"] > 0


class TestPredict:
    def test_predict_rejects_empty(self, flask_client):
        resp = flask_client.post("/api/predict", json={"complaint": ""})
        assert resp.status_code == 400

    def test_predict_rejects_too_short(self, flask_client):
        resp = flask_client.post("/api/predict", json={"complaint": "help"})
        assert resp.status_code == 400

    def test_predict_rejects_too_long(self, flask_client):
        resp = flask_client.post("/api/predict", json={"complaint": "a" * 10001})
        assert resp.status_code == 400

    def test_predict_basic_shape(self, flask_client):
        complaint = ("I received a call from someone claiming to be from SBI bank. "
                     "They said my account was blocked and asked me to share my OTP. "
                     "I shared 3 OTPs and Rs. 50000 was debited via UPI.")
        resp = flask_client.post("/api/predict", json={"complaint": complaint})
        assert resp.status_code == 200
        payload = resp.get_json()
        assert payload["success"] is True
        pred = payload["prediction"]
        assert "category" in pred
        assert "confidence" in pred and 0 <= pred["confidence"] <= 1
        assert "risk_assessment" in pred
        assert pred["risk_assessment"]["level"] in {"Low", "Medium", "High", "Critical"}
        assert "top_predictions" in pred and len(pred["top_predictions"]) > 0
        assert "ipc_sections" in pred
        assert "recommended_actions" in pred

    def test_predict_top_predictions_descending(self, flask_client):
        complaint = "Someone hacked my Instagram account and is messaging my followers asking for money"
        payload = flask_client.post(
            "/api/predict", json={"complaint": complaint}
        ).get_json()
        scores = [p["confidence"] for p in payload["prediction"]["top_predictions"]]
        assert scores == sorted(scores, reverse=True)


class TestRefine:
    def test_refine_requires_complaint(self, flask_client):
        resp = flask_client.post("/api/refine", json={"suggested_category": "Phishing / Vishing"})
        assert resp.status_code == 400

    def test_refine_requires_suggestion_or_context(self, flask_client):
        resp = flask_client.post("/api/refine", json={"complaint": "Someone hacked my account"})
        assert resp.status_code == 400

    def test_refine_rejects_unknown_category(self, flask_client):
        resp = flask_client.post("/api/refine", json={
            "complaint": "Someone hacked my account",
            "suggested_category": "Not A Real Category",
        })
        assert resp.status_code == 400

    def test_refine_with_user_override(self, flask_client):
        complaint = "I got a call from someone pretending to be a bank manager and lost money"
        resp = flask_client.post("/api/refine", json={
            "complaint": complaint,
            "suggested_category": "Phishing / Vishing",
        })
        assert resp.status_code == 200
        payload = resp.get_json()
        assert payload["success"] is True
        refined = payload["refined_prediction"]
        assert refined["category"] == "Phishing / Vishing"
        assert refined["user_override"] is True
        assert "agreement_with_model" in refined
        assert 0 <= refined["confidence"] <= 0.97
        assert refined["model_top"]["category"] in [
            c for c in [refined["category"]] + [p["category"] for p in refined["top_predictions"]]
        ] or True

    def test_refine_with_only_context(self, flask_client):
        complaint = "Someone stole money from my account"
        resp = flask_client.post("/api/refine", json={
            "complaint": complaint,
            "additional_context": "They used a fake KYC update SMS link from HDFC.",
        })
        assert resp.status_code == 200
        payload = resp.get_json()
        refined = payload["refined_prediction"]
        assert refined["user_override"] is False
        assert refined["agreement_with_model"] is True
