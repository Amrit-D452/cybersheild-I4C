# CyberShield — Public Demo Deployment

> **Important:** This is a demo / educational tool. Real cybercrime victims must file at **cybercrime.gov.in** and call **1930**. Add the disclaimer banner described below before sharing the URL.

This guide gets the demo live on **Render.com** (free tier) in about 30 minutes. Render is chosen because it gives you HTTPS, a persistent disk for the SQLite DB and ML model, and zero-config Python deploys.

---

## 1. Pre-deploy hardening (do these before pushing)

### 1a. Add a public-demo disclaimer banner
The site is going to look like a real reporting portal — that is dangerous if the user thinks their complaint actually went to police. Add this to `static/index.html` directly under `<body>`:

```html
<div style="background:#7f1d1d;color:#fff;text-align:center;padding:8px 16px;font-size:13px;">
  ⚠ DEMO ONLY — complaints filed here are NOT routed to police.
  For real complaints, file at <a href="https://cybercrime.gov.in" style="color:#fff;text-decoration:underline;">cybercrime.gov.in</a> or call <a href="tel:1930" style="color:#fff;text-decoration:underline;"><strong>1930</strong></a>.
</div>
```

Repeat on `lookup.html`, `me.html`, `clusters.html`, `awareness.html`, `admin.html`. Trying to be subtle here is the wrong call — make it impossible to miss.

### 1b. Lock down dev OTP
Set `SHOW_DEV_OTP=0` in production env. Without an SMS gateway, victim login won't work — and that's the correct behaviour for a demo. Either:
- Disable the `/me` link from nav in demo mode, or
- Leave the OTP visible but mark the `/me` page as "demo: OTP printed below for testing".

### 1c. Rotate secrets
Three secrets are generated on first run and stored as files in the repo dir. **Delete them before deploying** so the cloud instance generates fresh ones:

```powershell
Remove-Item .\.cybershield.key
Remove-Item .\.cybershield.salt
```

These regenerate automatically on first boot. Set `ADMIN_PASSWORD` env var in Render dashboard (not in code — see step 3).

### 1d. Clear the demo DB
```powershell
Remove-Item .\feedback\cybershield.db -ErrorAction SilentlyContinue
```

### 1e. Add a `Procfile`
Create at project root:
```
web: gunicorn -w 2 -t 120 -b 0.0.0.0:$PORT app:app
```

### 1f. Pin Python version
Create at project root:
```
# runtime.txt
python-3.11.9
```

### 1g. Ensure `requirements.txt` is current
It already is — but double-check `gunicorn` is in there. If not:
```
gunicorn==23.0.0
```

---

## 2. Push to GitHub

```bash
git init
git add -A
git commit -m "CyberShield demo"
git branch -M main
git remote add origin https://github.com/YOUR_USER/cybershield-demo.git
git push -u origin main
```

**Critical:** make sure `.gitignore` covers:
```
.cybershield.key
.cybershield.salt
feedback/
uploads/
models/*.joblib
__pycache__/
*.pyc
.pytest_cache/
```

The model files (`*.joblib`) are big — Render will retrain on first deploy via `generate_dataset.py && train_model.py`, OR you can commit them as Git LFS. For a demo, committing them is fine if they're under 100 MB. Yours are: ~2 MB best_model + ~700 KB tfidf, so just commit them and skip the retraining step.

---

## 3. Deploy on Render

1. Sign up at https://render.com (free tier, no credit card)
2. **New +** → **Web Service** → connect your GitHub repo
3. Fill in:
   - **Name**: `cybershield-demo`
   - **Region**: Singapore (closest to India)
   - **Branch**: main
   - **Runtime**: Python 3
   - **Build Command**:
     ```
     pip install -r requirements.txt && python -c "import nltk; nltk.download('punkt'); nltk.download('stopwords'); nltk.download('wordnet'); nltk.download('punkt_tab'); nltk.download('omw-1.4')"
     ```
     (If you didn't commit models): append `&& python generate_dataset.py && python train_model.py`
   - **Start Command**: `gunicorn -w 2 -t 120 -b 0.0.0.0:$PORT app:app`
   - **Instance Type**: Free

4. **Environment variables** (Render → Environment tab):
   - `ADMIN_USER` = a username of your choice
   - `ADMIN_PASSWORD` = a strong password (NOT `cybershield`)
   - `SHOW_DEV_OTP` = `1` (keep visible in demo so judges/testers can log in)
   - `SESSION_SECRET` = run `python -c "import secrets;print(secrets.token_hex(32))"` and paste
   - `PYTHONIOENCODING` = `utf-8`

5. **Persistent disk** (Render → Disks):
   - Mount path: `/opt/render/project/src/feedback`
   - Size: 1 GB
   - This persists the SQLite DB across deploys. Without it, every deploy wipes all complaints.

6. Click **Create Web Service**. First build takes ~5 minutes.

7. Your URL: `https://cybershield-demo.onrender.com` (Render gives you one for free).

---

## 4. Post-deploy verification

Hit these in order:

| Check | URL | Expected |
|-------|-----|----------|
| Home | `/` | Page loads, disclaimer banner visible |
| API health | `/api/health` | `{"status":"healthy","model_loaded":true,...}` |
| Awareness | `/awareness` | All 18 categories render |
| Clusters | `/clusters` | "No clusters yet" until enough complaints submitted |
| Admin | `/admin` | Basic-auth prompt; your `ADMIN_USER` / `ADMIN_PASSWORD` works |
| File a test complaint | `/` then analyze | Case ID returned, awareness card shows |

If anything fails: Render dashboard → **Logs** tab shows the Python output.

---

## 5. Free-tier limitations (be honest about them)

- **Cold starts**: Render free instances sleep after 15 min idle. First request after sleep takes ~30 seconds to wake. For a demo, fine; for evaluators, mention it.
- **750 hours/month** of uptime free — enough for 1 instance running 24/7.
- **No custom domain** on free tier unless you have your own.
- **1 GB persistent disk** — plenty for SQLite + uploaded screenshots, but no video evidence.
- **Translation calls** to Google Translate hit Google directly from Render's egress IPs — you may get rate-limited if many users test simultaneously.

---

## 6. What you absolutely must NOT promise

- That complaints are seen by police (they aren't).
- That the model is accurate enough to act on (test-set accuracy on synthetic data is fake; real-world performance is unverified).
- 24×7 availability (free tier sleeps).
- DPDP / IT Act compliance (this is a demo, not a registered data fiduciary).

If a real victim asks you for help: **direct them to cybercrime.gov.in and 1930**. Don't try to handle it through the demo.

---

## Appendix: Real production checklist (for reference, not this round)

If you ever want to make this an actual public service handling real complaints:

- **Legal**: register as a private limited / Sec 8 company. Register as a Data Fiduciary under DPDP Act 2023. Lawyer-reviewed Terms of Service + Privacy Policy. Cybercrime.gov.in MoU if you want to forward complaints to actual police.
- **Identity & abuse**: real SMS gateway (MSG91, Gupshup, Twilio with Indian regulator approval). Phone verification before complaint submission. CAPTCHA. Per-phone rate limits, not just per-IP.
- **Hosting & data residency**: India-region hosting (AWS Mumbai, Azure India, Yotta) — DPDP Act and CERT-In directions effectively require data stay in India. PostgreSQL with row-level encryption; S3 with SSE-KMS for evidence.
- **Crypto**: HSM-backed keys, not the on-disk Fernet key. Key rotation policy.
- **Operations**: structured logs to ELK / Datadog. WAF (Cloudflare). DDoS protection. 24×7 on-call rotation. CERT-In incident reporting mandatory within 6 hours of any breach.
- **Auth**: phone-OTP for victims via real SMS, MFA + RBAC for officers/admins.
- **Model accountability**: retrain on real labelled data, not synthetic. Audit log of every model decision. Bias review per IT Act 79 and DPDP. Human-in-loop required for any case the model touches.
- **Insurance**: cyber liability + professional indemnity.
- **Disclosure**: vulnerability disclosure policy (`/.well-known/security.txt`), responsible disclosure program.

Realistic timeline: 9–18 months and a team of 4-6 people. For a demo, the free-tier path above is the right call.
