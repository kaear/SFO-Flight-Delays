"""Predict whether a departure will leave 15+ minutes late, using what is known an hour before."""
import json

import joblib
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from .config import PROCESSED

CATEGORICAL = ["airline_code", "dest_code", "dep_hour", "day_of_week"]
NUMERIC = ["distance_mi", "visibility_mi", "ceiling_ft", "wind_kt", "temp_f", "precip_in"]
NO_CEILING = 30_000   # stands in for "no cloud ceiling"


def prepare(df):
    X = df[CATEGORICAL + NUMERIC].copy()
    X[CATEGORICAL] = X[CATEGORICAL].astype(str)
    X[NUMERIC] = X[NUMERIC].astype(float)
    X["ceiling_ft"] = X["ceiling_ft"].fillna(NO_CEILING)
    return X


def split_by_date(df):
    """Oldest 60% of days to train, next 20% to choose a model, newest 20% to test."""
    days = sorted(df["flight_date"].unique())
    a, b = days[int(len(days) * 0.6)], days[int(len(days) * 0.8)]
    return df[df.flight_date < a], df[(df.flight_date >= a) & (df.flight_date < b)], df[df.flight_date >= b]


def candidates():
    linear = make_column_transformer(
        (OneHotEncoder(handle_unknown="ignore", min_frequency=50), CATEGORICAL),
        (make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), NUMERIC))
    trees = make_column_transformer(
        (OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), CATEGORICAL),
        ("passthrough", NUMERIC))
    return {
        "Baseline (average late rate)": DummyClassifier(strategy="prior"),
        "Logistic regression": make_pipeline(linear, LogisticRegression(max_iter=2000)),
        "Gradient boosting": make_pipeline(trees, HistGradientBoostingClassifier(
            learning_rate=0.05, max_iter=200, min_samples_leaf=100, random_state=0)),
    }


def scores(model, df):
    p = model.predict_proba(prepare(df))[:, 1]
    y = df["is_late"].astype(int)
    return {"roc_auc": roc_auc_score(y, p), "avg_precision": average_precision_score(y, p),
            "brier": brier_score_loss(y, p)}


def train(eng):
    df = pd.read_sql_query("SELECT * FROM flight_weather WHERE NOT cancelled AND conditions <> 'Unknown' "
                           "ORDER BY flight_date, flight_id", eng)
    tr, va, te = split_by_date(df)
    trva = pd.concat([tr, va])
    results, fitted = [], {}
    for name, m in candidates().items():
        val = scores(m.fit(prepare(tr), tr["is_late"].astype(int)), va)
        # Refit on train + validation, then score once on the untouched newest flights.
        m.fit(prepare(trva), trva["is_late"].astype(int))
        results.append({"model": name, "validation_avg_precision": val["avg_precision"], **scores(m, te)})
        fitted[name] = m
    best = max(results, key=lambda r: r["validation_avg_precision"])["model"]
    dests = df.drop_duplicates("dest_code").set_index("dest_code")
    joblib.dump({"model": fitted[best], "name": best,
                 "airlines": dict(sorted(df.drop_duplicates("airline_code").set_index("airline_code")["airline_name"].items())),
                 "destinations": {k: {"city": r.dest_city, "distance_mi": float(r.distance_mi)} for k, r in dests.sort_index().iterrows()},
                 "hours": sorted(int(h) for h in df["dep_hour"].unique())}, PROCESSED / "model.joblib")
    (PROCESSED / "model_results.json").write_text(json.dumps({
        "chosen": best, "test_start": str(te.flight_date.min()), "test_end": str(te.flight_date.max()),
        "test_flights": len(te), "test_late_pct": float(100 * te["is_late"].mean()), "results": results}, indent=2))
    print(pd.DataFrame(results).round(3).to_string(index=False))
    print(f"  chosen on validation data: {best}")
