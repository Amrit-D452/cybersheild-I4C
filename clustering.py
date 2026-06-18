"""Group similar redacted complaints into clusters within each category.

Clusters are computed lazily, cached, and refreshed on demand. Within each
category, we compute pairwise cosine similarity on TF-IDF vectors of the
redacted text and run agglomerative single-link clustering with a similarity
floor. Only clusters with 2+ members are exposed.
"""
import threading
from datetime import datetime, timedelta
from typing import List, Dict, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


SIMILARITY_THRESHOLD = 0.28
MIN_CLUSTER_SIZE = 2
CACHE_TTL_MINUTES = 10
TOP_KEYWORDS_PER_CLUSTER = 8


class ClusterEngine:
    def __init__(self, preprocess_fn):
        self._preprocess = preprocess_fn
        self._lock = threading.RLock()
        self._cache: Optional[Dict] = None
        self._cache_built_at: Optional[datetime] = None

    def _cluster_one_category(self, records: List[dict]) -> List[Dict]:
        """records: list of {case_id, redacted_text, created_at, location_state, location_district}"""
        if len(records) < MIN_CLUSTER_SIZE:
            return []
        texts = [self._preprocess(r["redacted_text"] or "") or "x" for r in records]
        try:
            vec = TfidfVectorizer(max_features=6000, ngram_range=(1, 2), min_df=1)
            X = vec.fit_transform(texts)
        except ValueError:
            return []
        feature_names = vec.get_feature_names_out()
        sims = cosine_similarity(X)
        n = len(records)
        parent = list(range(n))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        def union(i, j):
            ri, rj = find(i), find(j)
            if ri != rj:
                parent[ri] = rj

        for i in range(n):
            for j in range(i + 1, n):
                if sims[i, j] >= SIMILARITY_THRESHOLD:
                    union(i, j)

        groups: Dict[int, List[int]] = {}
        for i in range(n):
            r = find(i)
            groups.setdefault(r, []).append(i)

        clusters = []
        for member_idxs in groups.values():
            if len(member_idxs) < MIN_CLUSTER_SIZE:
                continue
            sub_sims = sims[np.ix_(member_idxs, member_idxs)]
            avg_sim = float((sub_sims.sum() - len(member_idxs)) / max(1, len(member_idxs) * (len(member_idxs) - 1)))
            row_sums = sub_sims.sum(axis=1)
            rep_local = int(np.argmax(row_sums))
            rep = records[member_idxs[rep_local]]
            member_ids = [records[i]["case_id"] for i in member_idxs]
            latest = max(records[i]["created_at"] for i in member_idxs)
            earliest = min(records[i]["created_at"] for i in member_idxs)

            # top keywords across the cluster (mean tf-idf)
            sub_X = X[member_idxs]
            mean_scores = np.asarray(sub_X.mean(axis=0)).ravel()
            top_idx = np.argsort(mean_scores)[::-1][:TOP_KEYWORDS_PER_CLUSTER * 3]
            keywords = []
            for idx in top_idx:
                term = feature_names[idx]
                if len(term) <= 2 or term.replace(' ', '').isdigit():
                    continue
                keywords.append(term)
                if len(keywords) >= TOP_KEYWORDS_PER_CLUSTER:
                    break

            # geographic spread
            states = {}
            for i in member_idxs:
                s = records[i].get("location_state")
                if s:
                    states[s] = states.get(s, 0) + 1
            geo = sorted([{"state": k, "count": v} for k, v in states.items()], key=lambda x: x["count"], reverse=True)[:6]

            cluster = {
                "size": len(member_idxs),
                "avg_similarity": round(avg_sim, 3),
                "representative_case_id": rep["case_id"],
                "representative_snippet": (rep["redacted_text"] or "")[:280] + ("..." if len(rep["redacted_text"] or "") > 280 else ""),
                "member_case_ids": member_ids,
                "latest_created_at": latest,
                "earliest_created_at": earliest,
                "common_keywords": keywords,
                "geographic_spread": geo,
            }
            clusters.append(cluster)
        clusters.sort(key=lambda c: c["size"], reverse=True)
        return clusters

    def rebuild(self, all_cases: List[dict]):
        with self._lock:
            by_cat: Dict[str, List[dict]] = {}
            for c in all_cases:
                cat = c.get("primary_category") or "Uncategorized"
                if not c.get("redacted_text"):
                    continue
                by_cat.setdefault(cat, []).append(c)

            result = {"categories": [], "total_clusters": 0, "total_grouped_cases": 0, "rebuilt_at": datetime.utcnow().isoformat()}
            for cat, recs in by_cat.items():
                clusters = self._cluster_one_category(recs)
                if not clusters:
                    continue
                grouped_cases = sum(c["size"] for c in clusters)
                result["categories"].append({
                    "category": cat,
                    "total_cases_in_category": len(recs),
                    "clusters": clusters,
                    "grouped_cases": grouped_cases,
                })
                result["total_clusters"] += len(clusters)
                result["total_grouped_cases"] += grouped_cases
            result["categories"].sort(key=lambda x: x["grouped_cases"], reverse=True)
            self._cache = result
            self._cache_built_at = datetime.utcnow()
            return result

    def get(self, all_cases_supplier, force: bool = False) -> Dict:
        with self._lock:
            stale = (
                self._cache is None
                or self._cache_built_at is None
                or (datetime.utcnow() - self._cache_built_at) > timedelta(minutes=CACHE_TTL_MINUTES)
            )
            if force or stale:
                return self.rebuild(all_cases_supplier())
            return self._cache

    def find_cluster_for_case(self, case_id: str) -> Optional[Dict]:
        with self._lock:
            if not self._cache:
                return None
            for cat_block in self._cache.get("categories", []):
                for cl in cat_block.get("clusters", []):
                    if case_id in cl.get("member_case_ids", []):
                        out = dict(cl)
                        out["category"] = cat_block["category"]
                        return out
            return None
