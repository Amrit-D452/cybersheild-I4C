import os
import sys

import pytest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


@pytest.fixture(scope="session")
def model_files_exist():
    model_dir = os.path.join(PROJECT_ROOT, "models")
    needed = ["best_model.joblib", "tfidf_vectorizer.joblib",
              "label_encoder.joblib", "model_metadata.json"]
    return all(os.path.exists(os.path.join(model_dir, n)) for n in needed)


@pytest.fixture(scope="session")
def dataset_exists():
    return os.path.exists(os.path.join(PROJECT_ROOT, "dataset", "cybercrime_complaints.csv"))


@pytest.fixture(scope="session")
def flask_client(model_files_exist):
    if not model_files_exist:
        pytest.skip("Model artifacts not built. Run train_model.py first.")
    import app as app_module
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as client:
        yield client
