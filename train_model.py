import os
import sys
import json
import warnings
import numpy as np
import pandas as pd
import joblib
from datetime import datetime

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
import re

from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold, GridSearchCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.naive_bayes import MultinomialNB
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (
    classification_report, confusion_matrix, accuracy_score,
    f1_score, precision_score, recall_score, log_loss,
)
from sklearn.preprocessing import LabelEncoder

warnings.filterwarnings("ignore")

DATASET_PATH = os.path.join("dataset", "cybercrime_complaints.csv")
MODEL_DIR = "models"
RANDOM_STATE = 42
TEST_SIZE = 0.2
CV_FOLDS = 5
QUEUE_PATH = os.path.join("feedback", "training_queue_export.jsonl")


def setup_nltk():
    for item in ['punkt', 'stopwords', 'wordnet', 'punkt_tab', 'omw-1.4', 'averaged_perceptron_tagger']:
        try:
            nltk.download(item, quiet=True)
        except Exception:
            pass


setup_nltk()


HINDI_STOPWORDS = {
    'hai', 'hain', 'ka', 'ki', 'ke', 'ko', 'se', 'me', 'mein',
    'ne', 'par', 'pe', 'bhi', 'koi', 'kya', 'ye', 'yeh', 'wo',
    'woh', 'aur', 'ya', 'jo', 'tha', 'thi', 'the', 'ho', 'hota',
    'hua', 'kare', 'karna', 'kar', 'nahi', 'nahin', 'nhi',
    'sir', 'madam', 'sahab', 'ji', 'please', 'pls', 'plz',
    'mera', 'meri', 'mere', 'apna', 'apni', 'apne',
    'iska', 'iski', 'iske', 'uska', 'uski', 'uske',
}

lemmatizer = WordNetLemmatizer()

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


def build_vectorizer() -> FeatureUnion:
    """Word n-grams capture semantic patterns, char n-grams capture morphology
    and survive translation/typo noise. Combining them yields markedly higher
    confidences on real-world / translated complaints than word-only TF-IDF."""
    word_vec = TfidfVectorizer(
        analyzer='word',
        max_features=12000,
        ngram_range=(1, 3),
        min_df=2,
        max_df=0.95,
        sublinear_tf=True,
        strip_accents='unicode',
    )
    char_vec = TfidfVectorizer(
        analyzer='char_wb',
        max_features=8000,
        ngram_range=(3, 5),
        min_df=2,
        max_df=0.98,
        sublinear_tf=True,
        strip_accents='unicode',
    )
    return FeatureUnion([('word', word_vec), ('char', char_vec)])


def get_models() -> dict:
    """All probabilistic classifiers, wrapped in isotonic calibration so the
    probabilities reflect real likelihoods (essential for a meaningful
    confidence bar and for the low-confidence escalation threshold)."""
    base_models = {
        "Logistic Regression": LogisticRegression(
            max_iter=2000, C=2.0, solver='lbfgs',
            random_state=RANDOM_STATE, n_jobs=-1,
        ),
        "Linear SVM": LinearSVC(C=1.0, max_iter=3000, random_state=RANDOM_STATE),
        "Random Forest": RandomForestClassifier(
            n_estimators=300, max_depth=None, min_samples_split=4,
            random_state=RANDOM_STATE, n_jobs=-1,
        ),
        "Multinomial Naive Bayes": MultinomialNB(alpha=0.05),
    }
    return {
        name: CalibratedClassifierCV(est, cv=3, method='isotonic')
        for name, est in base_models.items()
    }


def merge_feedback_queue(df: pd.DataFrame) -> pd.DataFrame:
    if not os.path.exists(QUEUE_PATH):
        return df
    extra = []
    with open(QUEUE_PATH, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                row = json.loads(line.strip())
                if row.get('text') and row.get('category'):
                    extra.append({'complaint_text': row['text'], 'category': row['category']})
            except Exception:
                continue
    if not extra:
        return df
    print(f"  + Merging {len(extra)} examples from active-learning queue")
    return pd.concat([df, pd.DataFrame(extra)], ignore_index=True)


def train_and_evaluate():
    print("Cybercrime categorization - training pipeline (v2)")
    print(f"Loading dataset from {DATASET_PATH}...")
    if not os.path.exists(DATASET_PATH):
        print(f"  Dataset not found at {DATASET_PATH}. Run generate_dataset.py first.")
        sys.exit(1)

    df = pd.read_csv(DATASET_PATH)
    df = merge_feedback_queue(df)
    print(f"  {len(df)} samples across {df['category'].nunique()} categories")

    print("Preprocessing text...")
    df['processed_text'] = df['complaint_text'].apply(preprocess_text)
    df = df[df['processed_text'].str.len() > 0].reset_index(drop=True)
    print(f"  {len(df)} samples ready")

    print("Building word+char TF-IDF feature union...")
    vectorizer = build_vectorizer()
    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(df['category'])
    X = vectorizer.fit_transform(df['processed_text'])
    print(f"  Feature matrix: {X.shape}")

    print(f"Train/test split ({int((1-TEST_SIZE)*100)}/{int(TEST_SIZE*100)})...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y,
    )
    print(f"  Train: {X_train.shape[0]}, Test: {X_test.shape[0]}")

    print("Training calibrated models...")
    models = get_models()
    results = {}
    best_model = None
    best_score = 0
    best_model_name = ""

    for name, model in models.items():
        print(f"  Fitting {name}...")
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred, average='weighted')
        precision = precision_score(y_test, y_pred, average='weighted', zero_division=0)
        recall = recall_score(y_test, y_pred, average='weighted')
        try:
            ll = log_loss(y_test, y_proba, labels=list(range(len(label_encoder.classes_))))
        except Exception:
            ll = float('nan')

        results[name] = {
            'accuracy': accuracy, 'f1_weighted': f1,
            'precision': precision, 'recall': recall, 'log_loss': ll,
            'y_pred': y_pred,
        }
        print(f"    acc={accuracy:.4f}  f1={f1:.4f}  log_loss={ll:.4f}")

        if f1 > best_score:
            best_score = f1
            best_model = model
            best_model_name = name

    print("\nModel comparison")
    print(f"  {'Model':<25} {'Accuracy':>10} {'F1':>10} {'LogLoss':>10}")
    for name, r in results.items():
        marker = " *" if name == best_model_name else ""
        print(f"  {name:<25} {r['accuracy']:>9.4f} {r['f1_weighted']:>9.4f} {r['log_loss']:>9.4f}{marker}")
    print(f"  Best: {best_model_name} (F1={best_score:.4f})")

    best_y_pred = results[best_model_name]['y_pred']
    category_names = label_encoder.classes_
    report = classification_report(y_test, best_y_pred, target_names=category_names, digits=4)

    print(f"\nClassification report - {best_model_name}")
    print(report)
    cm = confusion_matrix(y_test, best_y_pred)

    print("Saving artifacts...")
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(best_model, os.path.join(MODEL_DIR, "best_model.joblib"))
    joblib.dump(vectorizer, os.path.join(MODEL_DIR, "tfidf_vectorizer.joblib"))
    joblib.dump(label_encoder, os.path.join(MODEL_DIR, "label_encoder.joblib"))
    joblib.dump(preprocess_text, os.path.join(MODEL_DIR, "preprocessor.joblib"))

    metadata = {
        "model_name": best_model_name,
        "accuracy": float(results[best_model_name]['accuracy']),
        "f1_weighted": float(best_score),
        "precision": float(results[best_model_name]['precision']),
        "recall": float(results[best_model_name]['recall']),
        "log_loss": float(results[best_model_name]['log_loss']),
        "calibrated": True,
        "feature_strategy": "word(1-3) + char_wb(3-5) via FeatureUnion",
        "categories": list(category_names),
        "num_categories": len(category_names),
        "training_samples": int(X_train.shape[0]),
        "test_samples": int(X_test.shape[0]),
        "total_samples": int(len(df)),
        "tfidf_features": int(X.shape[1]),
        "tfidf_ngram_range": [1, 3],
        "trained_at": datetime.now().isoformat(),
        "version": "2.0.0",
        "all_models": {
            name: {
                "accuracy": float(r['accuracy']),
                "f1_weighted": float(r['f1_weighted']),
                "precision": float(r['precision']),
                "recall": float(r['recall']),
                "log_loss": float(r['log_loss']),
            }
            for name, r in results.items()
        },
    }
    with open(os.path.join(MODEL_DIR, "model_metadata.json"), 'w') as f:
        json.dump(metadata, f, indent=2)

    report_path = os.path.join(MODEL_DIR, "evaluation_report.txt")
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(f"Cybercrime categorization - evaluation report (v2)\n")
        f.write(f"Generated: {datetime.now().isoformat()}\n")
        f.write(f"Best model: {best_model_name} (calibrated isotonic)\n")
        f.write(f"F1 score (weighted): {best_score:.4f}\n")
        f.write(f"Features: word(1-3) + char_wb(3-5) FeatureUnion = {X.shape[1]} dims\n\n")
        f.write("Model comparison\n")
        for name, r in results.items():
            f.write(f"  {name}: acc={r['accuracy']:.4f}, f1={r['f1_weighted']:.4f}, log_loss={r['log_loss']:.4f}\n")
        f.write("\nClassification report\n")
        f.write(report)
        f.write("\nConfusion matrix\n")
        f.write(f"Categories: {list(category_names)}\n")
        f.write(np.array2string(cm, separator=', '))

    print(f"Saved to {MODEL_DIR}/")
    print(f"Done. Best model: {best_model_name}, F1={best_score:.4f}, accuracy={results[best_model_name]['accuracy']:.4f}")

    return best_model, vectorizer, label_encoder, metadata


if __name__ == "__main__":
    train_and_evaluate()
