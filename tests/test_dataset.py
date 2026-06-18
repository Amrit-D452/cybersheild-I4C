import csv
import os
import re

import pytest

from generate_dataset import (
    CATEGORIES,
    NOISE_PREFIXES,
    NOISE_SUFFIXES,
    HINGLISH_INSERTS,
    EMOTIONAL_FRAGMENTS,
    fill_template,
    add_noise,
    generate_complaint_id,
)

EXPECTED_NEW_CATEGORIES = {
    "Cryptocurrency Crime",
    "Matrimonial Fraud",
    "Business Email Compromise (BEC)",
    "Online Job Fraud",
    "Child Safety / CSAM Reporting",
    "Intellectual Property Theft",
}


class TestCategoryDefinitions:
    def test_eighteen_categories_defined(self):
        assert len(CATEGORIES) == 18

    def test_new_i4c_categories_present(self):
        missing = EXPECTED_NEW_CATEGORIES - set(CATEGORIES.keys())
        assert not missing, f"Missing new I4C categories: {missing}"

    @pytest.mark.parametrize("name,config", list(CATEGORIES.items()))
    def test_category_shape(self, name, config):
        assert "templates" in config and len(config["templates"]) >= 8, name
        assert "subcategories" in config and len(config["subcategories"]) >= 4, name
        assert "variables" in config and isinstance(config["variables"], dict), name

    @pytest.mark.parametrize("name,config", list(CATEGORIES.items()))
    def test_templates_only_reference_known_variables(self, name, config):
        var_keys = set(config["variables"].keys())
        pattern = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")
        for tmpl in config["templates"]:
            placeholders = set(pattern.findall(tmpl))
            missing = placeholders - var_keys
            assert not missing, f"{name}: undefined vars {missing} in template"


class TestHumanization:
    def test_fill_template_substitutes_all_placeholders(self):
        out = fill_template(
            "I lost Rs. {amount} via {method}",
            {"amount": ["10000"], "method": ["UPI"]},
        )
        assert "{" not in out
        assert "10000" in out and "UPI" in out

    def test_fill_template_with_repeated_placeholder(self):
        out = fill_template("{x} then {x}", {"x": ["a", "b", "c"]})
        assert "{" not in out

    def test_add_noise_returns_nonempty_string(self):
        out = add_noise("I lost money via UPI")
        assert isinstance(out, str) and len(out) > 0

    def test_add_noise_can_apply_transforms(self, monkeypatch):
        import generate_dataset as gd
        monkeypatch.setattr(gd.random, "random", lambda: 0.0)
        monkeypatch.setattr(gd.random, "choice", lambda seq: seq[0])
        monkeypatch.setattr(gd.random, "randint", lambda a, b: a)
        monkeypatch.setattr(gd.random, "randrange", lambda n: 0)

        original = "I received a call from a fraudster. They asked for my OTP. I lost money via UPI."
        out = add_noise(original)
        assert out != original
        assert len(out) >= 1

    def test_humanization_collections_nonempty(self):
        assert NOISE_PREFIXES and NOISE_SUFFIXES
        assert HINGLISH_INSERTS and EMOTIONAL_FRAGMENTS

    def test_generate_complaint_id_format(self):
        cid = generate_complaint_id()
        assert cid.startswith("NCRP-")
        parts = cid.split("-")
        assert len(parts) == 3
        assert parts[1].isdigit() and len(parts[1]) == 14
        assert parts[2].isdigit() and len(parts[2]) == 5


@pytest.fixture(scope="module")
def csv_path():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    return os.path.join(root, "dataset", "cybercrime_complaints.csv")


@pytest.fixture(scope="module")
def csv_rows(csv_path):
    if not os.path.exists(csv_path):
        pytest.skip("Dataset not generated yet. Run generate_dataset.py first.")
    with open(csv_path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


class TestGeneratedCSV:
    def test_csv_has_expected_columns(self, csv_rows):
        assert csv_rows
        expected = {"complaint_id", "complaint_text", "category", "subcategory", "severity", "date"}
        assert set(csv_rows[0].keys()) == expected

    def test_csv_row_count_matches_config(self, csv_rows):
        from generate_dataset import SAMPLES_PER_CATEGORY
        assert len(csv_rows) == SAMPLES_PER_CATEGORY * len(CATEGORIES)

    def test_all_categories_represented(self, csv_rows):
        seen = {row["category"] for row in csv_rows}
        assert seen == set(CATEGORIES.keys()), \
            f"Mismatch. Missing: {set(CATEGORIES.keys()) - seen}. Extra: {seen - set(CATEGORIES.keys())}"

    def test_balanced_distribution(self, csv_rows):
        from generate_dataset import SAMPLES_PER_CATEGORY
        from collections import Counter
        counts = Counter(row["category"] for row in csv_rows)
        for cat, n in counts.items():
            assert n == SAMPLES_PER_CATEGORY, f"{cat} has {n} rows, expected {SAMPLES_PER_CATEGORY}"

    def test_no_empty_complaint_text(self, csv_rows):
        empties = [r for r in csv_rows if not r["complaint_text"].strip()]
        assert not empties

    def test_no_unfilled_placeholders(self, csv_rows):
        leaks = []
        pattern = re.compile(r"\{[a-zA-Z_][a-zA-Z0-9_]*\}")
        for row in csv_rows:
            if pattern.search(row["complaint_text"]):
                leaks.append(row["complaint_id"])
        assert not leaks, f"Unfilled placeholders in: {leaks[:5]}..."

    def test_subcategory_matches_parent_category(self, csv_rows):
        valid = {cat: set(cfg["subcategories"]) for cat, cfg in CATEGORIES.items()}
        bad = [(r["complaint_id"], r["subcategory"]) for r in csv_rows
               if r["subcategory"] not in valid[r["category"]]]
        assert not bad, f"Subcategory/category mismatch: {bad[:5]}"
