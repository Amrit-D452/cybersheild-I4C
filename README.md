# CyberShield — Cybercrime Complaint Triage

A small tool that takes a free-text cybercrime complaint and sorts it into the
right NCRP/I4C category, lists the applicable IPC/IT Act sections, flags how
risky the situation looks, and tells you what to do next.

If you think the predicted category is wrong, there's a feedback panel on the
result screen — pick the right one (or add more context) and the confidence bar
re-draws based on your input.

## What's inside

- 18 categories that mirror the buckets on cybercrime.gov.in (financial fraud,
  matrimonial fraud, BEC, CSAM reporting, IPR theft, ransomware, and so on).
- Flask REST API: `/api/predict`, `/api/refine`, `/api/categories`, `/api/stats`,
  `/api/health`.
- TF-IDF + a handful of classifiers (Logistic Regression, Linear SVM, Random
  Forest, MultinomialNB, Gradient Boosting). The training script picks whichever
  one scores best on weighted F1.
- A synthetic dataset generator that bootstraps training data with Indian
  English, code-mixed Hinglish, abbreviations, and typos so the model isn't
  trained on clean template-y prose.
- pytest suite covering preprocessing, dataset shape, API surface, and a set of
  golden complaints with a 70 % top-1 accuracy floor.

## Setup

```bash
pip install -r requirements.txt
python generate_dataset.py
python train_model.py
python app.py
```

Then open `http://localhost:5000` in a browser.

On Windows / PowerShell the training script emits a couple of unicode chars; if
your console complains, set `PYTHONIOENCODING=utf-8` before running.

## Tests

```bash
python -m pytest tests/
```

API and golden-complaint tests skip automatically if the model hasn't been
trained yet.

## How the feedback loop works

When the user submits a correction:

1. The original complaint and the extra context get concatenated.
2. The model re-scores on that text and we read the probability the model
   assigns to the user's suggested category.
3. The final confidence is a blend: `0.55 * model_prob + 0.45 * user_prior`
   (user_prior is fixed at 0.85). If the model already agreed, we nudge it up by
   another 5 points; if it disagreed we cap the blended value at 0.85 so the
   tool doesn't get over-confident from one user click.

That blended value is what redraws the confidence bar.

## Stack

- Backend: Python, Flask, scikit-learn, NLTK
- Frontend: plain HTML + CSS + vanilla JS
- Tests: pytest
