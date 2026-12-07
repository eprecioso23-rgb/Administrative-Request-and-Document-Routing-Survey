"""
mining.py - data preparation and mining functions for the
ADSSU Administrative Request and Document Routing Survey.

Kept separate from the Streamlit UI (dashboard.py) so the logic can be
tested and reused on its own.
"""

import itertools
import re

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

# Google Form header keyword (lowercase) -> short column name
COLUMN_MAP = [
    ("timestamp", "timestamp"),
    ("voluntarily agree", "consent"),
    ("currently an adssu student", "is_student"),
    ("previously requested", "prior_request"),
    ("year level", "year_level"),
    ("college or department", "college"),
    ("how frequently", "frequency"),
    ("type of administrative service", "service_type"),
    ("which office", "office"),
    ("how did you submit", "submission"),
    ("referred to another", "referred"),
    ("how many offices", "offices_visited"),
    ("requirements for your request clearly", "requirements_clarity"),
    ("how long did it take to process", "processing_time"),
    ("experience delays", "delays"),
    ("updates about the status", "status_updates"),
    ("how easy", "ease"),
    ("how helpful", "helpfulness"),
    ("what challenges", "challenges"),
    ("current status", "request_status"),
    ("wait before receiving the first response", "first_response"),
    ("additional documents", "extra_docs"),
    ("main reason for any delay", "delay_reason"),
    ("overall, how would you describe", "experience"),
]

# Ordered answer scales (low -> high). The level is the 0-based position.
ORDERS = {
    "year_level": ["First Year", "Second Year", "Third Year", "Fourth Year", "Graduate"],
    "frequency": ["Once", "2–3 times", "4–5 times", "More than 5 times"],
    "offices_visited": ["1 office", "2 offices", "3 offices", "4 or more offices"],
    "requirements_clarity": ["Unclear", "Neutral", "Clear", "Very clear"],       # higher = better
    "processing_time": ["Same day", "1–3 days", "4–7 days", "1–2 weeks", "More than 2 weeks"],  # higher = slower
    "first_response": ["Same day", "1–3 days", "4–7 days", "More than 7 days"],  # higher = slower
    "status_updates": ["Never", "Rarely", "Sometimes", "Always"],                # higher = better
}
STATUS_ORDER = ["Completed", "Still pending", "Not completed", "Rejected"]

# Free-text college answers are mapped to a standard label.
# ASSUMPTION: BSIS respondents belong to CCIS. Edit if that is not correct.
COLLEGE_FIXES = [(r"information\s+s?ystem|iformation", "CCIS")]

PROCESS_FEATURES = ["requirements_clarity_level", "status_updates_level",
                    "processing_time_level", "first_response_level",
                    "offices_visited_level", "referred_flag", "extra_docs_flag"]
FEATURE_LABELS = {
    "requirements_clarity_level": "Requirements clarity (higher = clearer)",
    "status_updates_level": "Status updates (higher = more updates)",
    "processing_time_level": "Processing time (higher = slower)",
    "first_response_level": "First response wait (higher = slower)",
    "offices_visited_level": "Offices visited (higher = more)",
    "referred_flag": "Referred to another office",
    "extra_docs_flag": "Needed extra documents",
    "ease": "Ease of process (1-5)",
    "helpfulness": "Staff helpfulness (1-5)",
}
STOP_FLAGS = {  # readable names for yes/no flags used in rule mining
    "referred_flag": "Referred to another office",
    "multi_office": "Visited 2+ offices",
    "slow_processing": "Processing took over 3 days",
    "slow_first_response": "First response took over 3 days",
    "delayed_flag": "Experienced delays",
    "poor_updates": "Rarely/never received updates",
    "unclear_req": "Requirements unclear",
    "extra_docs_flag": "Needed extra documents",
    "unresolved": "Request not completed",
    "smooth": "Smooth experience",
}


# ---------------------------------------------------------------- cleaning --
def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    rename, used = {}, set()
    for col in df.columns:
        key = str(col).strip().lower()
        for keyword, short in COLUMN_MAP:
            if keyword in key and short not in used:
                rename[col] = short
                used.add(short)
                break
    return df.rename(columns=rename)


def _yes_no(series: pd.Series, yes=("yes",), no=("no",)) -> pd.Series:
    s = series.astype("string").str.lower()
    out = pd.Series(np.nan, index=series.index, dtype="float")
    out[s.isin(yes)] = 1.0
    out[s.isin(no)] = 0.0
    return out


def clean_survey(df: pd.DataFrame) -> pd.DataFrame:
    df = standardize_columns(df).copy()

    for c in df.select_dtypes(include=["object", "string"]).columns:
        s = df[c].astype("string").str.strip().replace("", pd.NA)
        df[c] = s.str.replace(r"(?<=\d)\s*[-—]\s*(?=\d)", "–", regex=True)  # unify ranges

    if "timestamp" in df:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

    if "college" in df:
        for pattern, label in COLLEGE_FIXES:
            df.loc[df["college"].str.contains(pattern, case=False, na=False, regex=True),
                   "college"] = label
        df["college"] = df["college"].str.upper().where(df["college"].str.len() <= 6,
                                                         df["college"])

    for c in ("ease", "helpfulness"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce").clip(1, 5)

    for col, order in ORDERS.items():  # ordinal levels
        if col in df:
            lookup = {v.lower(): i for i, v in enumerate(order)}
            df[f"{col}_level"] = df[col].str.lower().map(lookup)

    if "experience" in df:  # "Smooth – The request was ..." -> "Smooth"
        df["experience_short"] = df["experience"].str.split(r"\s*[–-]\s*", n=1).str[0].str.strip()
    if "challenges" in df:
        df["challenges"] = df["challenges"].str.rstrip(", ").str.strip()

    # yes/no flags (NaN when "Not sure")
    if "referred" in df:
        df["referred_flag"] = _yes_no(df["referred"])
    if "extra_docs" in df:
        df["extra_docs_flag"] = _yes_no(df["extra_docs"])
    if "delays" in df:
        df["delayed_flag"] = _yes_no(df["delays"], yes=("yes", "sometimes"))
    if "offices_visited_level" in df:
        df["multi_office"] = (df["offices_visited_level"] >= 1).astype(float)
    if "processing_time_level" in df:
        df["slow_processing"] = (df["processing_time_level"] >= 2).astype(float)
    if "first_response_level" in df:
        df["slow_first_response"] = (df["first_response_level"] >= 2).astype(float)
    if "status_updates_level" in df:
        df["poor_updates"] = (df["status_updates_level"] <= 1).astype(float)
    if "requirements_clarity" in df:
        df["unclear_req"] = (df["requirements_clarity"].str.lower() == "unclear").astype(float)
    if "request_status" in df:
        df["unresolved"] = (df["request_status"].str.lower() != "completed").astype(float)
    if "experience_short" in df:
        df["smooth"] = (df["experience_short"].str.lower() == "smooth").astype(float)
    if {"ease", "helpfulness"} <= set(df.columns):
        df["Service quality index"] = df[["ease", "helpfulness"]].mean(axis=1).round(2)
    return df.drop_duplicates().reset_index(drop=True)


def valid_requesters(df: pd.DataFrame) -> pd.DataFrame:
    """Keep ADSSU students who have actually requested a service."""
    mask = pd.Series(True, index=df.index)
    if "is_student" in df:
        mask &= df["is_student"].str.lower() == "yes"
    if "prior_request" in df:
        mask &= df["prior_request"].str.lower() == "yes"
    return df[mask]


# ---------------------------------------------------------------- summaries --
def split_multi(series: pd.Series) -> pd.Series:
    s = series.dropna().astype(str)
    parts = s.str.split(r",\s*(?=[A-Z])").explode().str.strip(" ,")
    return parts[parts != ""]


def multi_counts(series: pd.Series) -> pd.DataFrame:
    n = series.notna().sum()
    vc = split_multi(series).value_counts().reset_index()
    vc.columns = ["option", "count"]
    vc["% of respondents"] = (vc["count"] / max(n, 1) * 100).round(1)
    return vc


def ordered_counts(df: pd.DataFrame, col: str) -> pd.DataFrame:
    order = ORDERS.get(col, STATUS_ORDER if col == "request_status" else None)
    vc = df[col].value_counts()
    if order:
        vc = vc.reindex(order, fill_value=0)
    out = vc.reset_index()
    out.columns = [col, "count"]
    out["percent"] = (out["count"] / max(out["count"].sum(), 1) * 100).round(1)
    return out


def kpis(df: pd.DataFrame) -> dict:
    def pct(col):
        s = df[col].dropna() if col in df else pd.Series(dtype=float)
        return float(s.mean() * 100) if len(s) else np.nan
    return {
        "responses": len(df),
        "ease": df["ease"].mean() if "ease" in df else np.nan,
        "helpfulness": df["helpfulness"].mean() if "helpfulness" in df else np.nan,
        "smooth": pct("smooth"),
        "delayed": pct("delayed_flag"),
        "referred": pct("referred_flag"),
        "unresolved": pct("unresolved"),
        "poor_updates": pct("poor_updates"),
    }


def group_summary(df: pd.DataFrame, group: str) -> pd.DataFrame:
    g = df.groupby(group)
    out = pd.DataFrame({
        "n": g.size(),
        "ease (1-5)": g["ease"].mean().round(2),
        "helpfulness (1-5)": g["helpfulness"].mean().round(2),
        "% delayed": (g["delayed_flag"].mean() * 100).round(0),
        "% referred": (g["referred_flag"].mean() * 100).round(0),
        "% visited 2+ offices": (g["multi_office"].mean() * 100).round(0),
        "% not completed": (g["unresolved"].mean() * 100).round(0),
        "% smooth": (g["smooth"].mean() * 100).round(0),
    })
    return out.sort_values("n", ascending=False)


def compare_flag(df: pd.DataFrame, flag: str, metrics: list[str]) -> pd.DataFrame:
    """Mean of each metric for flag = 0 vs flag = 1."""
    out = df.groupby(flag)[metrics].mean().round(2)
    out.insert(0, "n", df.groupby(flag).size())
    out.index = out.index.map({0.0: "No", 1.0: "Yes"})
    return out


# ---------------------------------------------------------------- flow ------
def sankey_data(df: pd.DataFrame, cols: list[str]):
    """Nodes and links for a Sankey diagram across the given ordered columns."""
    labels, index = [], {}

    def node(col, val):
        if (col, val) not in index:
            index[(col, val)] = len(labels)
            labels.append(str(val))
        return index[(col, val)]

    src, tgt, val = [], [], []
    for a, b in zip(cols[:-1], cols[1:]):
        sub = df[[a, b]].dropna()
        for (va, vb), n in sub.value_counts().items():
            src.append(node(a, va))
            tgt.append(node(b, vb))
            val.append(int(n))
    return labels, src, tgt, val


# ---------------------------------------------------------------- mining ----
def binary_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Boolean table of yes/no facts, used for association rule mining."""
    B = pd.DataFrame(index=df.index)
    for col, label in STOP_FLAGS.items():
        if col in df:
            B[label] = df[col].fillna(0).astype(bool)  # 'Not sure' counts as False
    if "challenges" in df:
        for opt in split_multi(df["challenges"]).unique():
            B[f"Challenge: {opt}"] = df["challenges"].fillna("").str.contains(re.escape(opt))
    for col, prefix in [("office", "Office"), ("service_type", "Service"),
                        ("submission", "Submitted via")]:
        if col in df:
            for opt in df[col].dropna().unique():
                B[f"{prefix}: {opt}"] = df[col] == opt
    if "delay_reason" in df:
        for opt in df["delay_reason"].dropna().unique():
            if not opt.lower().startswith("no delay"):
                B[f"Delay reason: {opt}"] = df["delay_reason"] == opt
    return B


def association_rules(B: pd.DataFrame, min_support: float = 0.15, min_conf: float = 0.6,
                      consequents: list[str] | None = None) -> pd.DataFrame:
    """One-to-one rules A -> B with support, confidence and lift."""
    n = len(B)
    sup = B.mean()
    rows = []
    for a, b in itertools.permutations(B.columns, 2):
        if consequents and b not in consequents:
            continue
        if a.split(":")[0] == b.split(":")[0] and ":" in a:  # mutually exclusive options
            continue
        sa, sb = sup[a], sup[b]
        if sa == 0 or sb == 0:
            continue
        sab = (B[a] & B[b]).mean()
        if sab < min_support:
            continue
        conf = sab / sa
        if conf < min_conf:
            continue
        rows.append({"if": a, "then": b, "support": round(sab, 2),
                     "confidence": round(conf, 2), "lift": round(conf / sb, 2),
                     "cases": int(round(sab * n))})
    cols = ["if", "then", "support", "confidence", "lift", "cases"]
    if not rows:
        return pd.DataFrame(columns=cols)
    return pd.DataFrame(rows).sort_values(["lift", "confidence"], ascending=False).reset_index(drop=True)


def fit_tree(df: pd.DataFrame, features: list[str], target: str,
             max_depth: int = 3, min_leaf: int = 3):
    """Small, readable decision tree with cross-validated accuracy vs a baseline."""
    X = df[features].apply(pd.to_numeric, errors="coerce")
    y = df[target]
    ok = y.notna()
    X, y = X[ok], y[ok].astype(int)
    X = X.fillna(X.median())
    pos, neg = int(y.sum()), int((1 - y).sum())
    if len(y) < 10 or min(pos, neg) < 2:
        return None
    clf = DecisionTreeClassifier(max_depth=max_depth, min_samples_leaf=min_leaf, random_state=42)
    cv = StratifiedKFold(n_splits=min(5, pos, neg), shuffle=True, random_state=42)
    scores = cross_val_score(clf, X, y, cv=cv)
    clf.fit(X, y)
    return {
        "model": clf, "X": X, "y": y,
        "cv_accuracy": float(scores.mean()),
        "baseline": float(max(pos, neg) / len(y)),
        "importances": pd.Series(clf.feature_importances_, index=features).sort_values(ascending=False),
        "rules": export_text(clf, feature_names=[FEATURE_LABELS.get(f, f) for f in features]),
    }


CLUSTER_FEATURES = ["ease", "helpfulness", "requirements_clarity_level", "status_updates_level",
                    "processing_time_level", "first_response_level", "offices_visited_level"]


def cluster_requests(df: pd.DataFrame, features: list[str], k: int, seed: int = 42):
    X = df[features].apply(pd.to_numeric, errors="coerce")
    X = X.fillna(X.median()).dropna(axis=1, how="all")
    if len(X) <= k or k < 2:
        return None
    Xs = np.nan_to_num(StandardScaler().fit_transform(X))
    km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(Xs)
    sil = silhouette_score(Xs, km.labels_) if len(set(km.labels_)) > 1 else np.nan
    xy = PCA(n_components=2, random_state=seed).fit_transform(Xs)
    return pd.Series(km.labels_, index=X.index, name="cluster"), sil, xy
