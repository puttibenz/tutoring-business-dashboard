from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import RidgeCV
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

MODEL_FEATURES = [
    "log_hours",
    "tutor_count",
    "subject",
    "institute_name",
    "course_type",
    "course_scope",
]


@dataclass
class PricingModelBundle:
    pipeline: Pipeline
    scored_df: pd.DataFrame
    feature_effects_df: pd.DataFrame
    cv_r2_log: float
    cv_r2_thb: float
    cv_mae_thb: float
    cv_mdape_pct: float
    cv_mape_pct: float
    alpha_: float
    beta_hours: float
    smearing_factor: float
    resid_q10: float
    resid_q90: float
    threshold_pct: float


def classify_mispricing(mispricing_pct: pd.Series | np.ndarray, threshold_pct: float) -> np.ndarray:
    """Label courses as Underpriced, Fair, or Overpriced around +-threshold_pct."""
    arr = np.asarray(mispricing_pct, dtype=float)
    return np.where(
        arr < -threshold_pct,
        "Underpriced",
        np.where(arr > threshold_pct, "Overpriced", "Fair"),
    )


def _prepare_features(courses_df: pd.DataFrame, tutor_map_df: pd.DataFrame) -> pd.DataFrame:
    df = courses_df.copy()
    if "course_scope" not in df.columns:
        df["course_scope"] = "Full Course (คอร์สเตรียมสอบ/รวมเทอม)"

    if tutor_map_df is not None and not tutor_map_df.empty:
        tcounts = (
            tutor_map_df.groupby(["institute_name", "course_name"])
            .size()
            .reset_index(name="tutor_count")
        )
        df = df.merge(tcounts, on=["institute_name", "course_name"], how="left")
        df["tutor_count"] = df["tutor_count"].fillna(1).astype(int)
    else:
        df["tutor_count"] = 1

    df["log_hours"] = np.log(df["total_hours"].astype(float))
    return df


def _build_pipeline() -> Pipeline:
    preprocessor = ColumnTransformer(
        transformers=[
            ("log_h", "passthrough", ["log_hours"]),
            ("tcnt", StandardScaler(), ["tutor_count"]),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                ["subject", "institute_name", "course_type", "course_scope"],
            ),
        ]
    )
    return Pipeline(
        steps=[
            ("pre", preprocessor),
            ("reg", RidgeCV(alphas=np.logspace(-2, 2, 25))),
        ]
    )


def _extract_feature_effects(pipeline: Pipeline) -> tuple[float, pd.DataFrame]:
    pre = pipeline.named_steps["pre"]
    reg = pipeline.named_steps["reg"]
    names = pre.get_feature_names_out()
    coefs = reg.coef_

    beta_hours = float(coefs[0])  # log_h__log_hours uses passthrough

    group_map = {
        "cat__subject_": "Subject",
        "cat__institute_name_": "Institute",
        "cat__course_type_": "Course Type",
        "cat__course_scope_": "Course Scope",
    }
    rows = []
    for name, coef in zip(names, coefs):
        for prefix, group in group_map.items():
            if name.startswith(prefix):
                label = name[len(prefix) :]
                rows.append(
                    {
                        "group": group,
                        "label": label,
                        "log_coef": float(coef),
                        "premium_pct": float((np.exp(coef) - 1.0) * 100.0),
                    }
                )
                break

    effects_df = pd.DataFrame(rows).sort_values(["group", "premium_pct"], ascending=[True, False]).reset_index(drop=True)
    return beta_hours, effects_df


def fit_pricing_model(
    courses_df: pd.DataFrame,
    tutor_map_df: pd.DataFrame,
    threshold_pct: float = 15.0,
) -> PricingModelBundle:
    """Fit Log-Linear RidgeCV pricing model with 5-fold out-of-fold valuation."""
    df = _prepare_features(courses_df, tutor_map_df)
    X = df[MODEL_FEATURES]
    y_log = np.log(df["price"].astype(float).to_numpy())
    actual_price = df["price"].astype(float).to_numpy()
    total_hours = df["total_hours"].astype(float).to_numpy()

    pipeline = _build_pipeline()
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    oof_log_pred = cross_val_predict(pipeline, X, y_log, cv=kf)
    oof_resid = y_log - oof_log_pred

    # Duan's non-parametric smearing estimator removes log-backtransform bias
    smearing_factor = float(np.mean(np.exp(oof_resid)))
    fair_price_oof = np.exp(oof_log_pred) * smearing_factor

    cv_r2_log = float(r2_score(y_log, oof_log_pred))
    cv_r2_thb = float(r2_score(actual_price, fair_price_oof))
    cv_mae_thb = float(mean_absolute_error(actual_price, fair_price_oof))
    abs_pct_err = np.abs(actual_price - fair_price_oof) / actual_price * 100.0
    cv_mdape_pct = float(np.median(abs_pct_err))
    cv_mape_pct = float(np.mean(abs_pct_err))

    q10, q90 = np.quantile(oof_resid, [0.10, 0.90])

    # Fit on full dataset for interpretability & What-If estimator
    pipeline.fit(X, y_log)
    beta_hours, feature_effects_df = _extract_feature_effects(pipeline)
    alpha_ = float(pipeline.named_steps["reg"].alpha_)

    scored_df = df.drop(columns=["log_hours"]).copy()
    scored_df["fair_price"] = np.round(fair_price_oof, 2)
    scored_df["fair_pph"] = np.round(fair_price_oof / total_hours, 2)
    scored_df["mispricing_thb"] = np.round(actual_price - fair_price_oof, 2)
    scored_df["mispricing_pct"] = np.round((actual_price - fair_price_oof) / fair_price_oof * 100.0, 2)
    scored_df["valuation_label"] = classify_mispricing(scored_df["mispricing_pct"], threshold_pct=threshold_pct)

    return PricingModelBundle(
        pipeline=pipeline,
        scored_df=scored_df,
        feature_effects_df=feature_effects_df,
        cv_r2_log=cv_r2_log,
        cv_r2_thb=cv_r2_thb,
        cv_mae_thb=cv_mae_thb,
        cv_mdape_pct=cv_mdape_pct,
        cv_mape_pct=cv_mape_pct,
        alpha_=alpha_,
        beta_hours=beta_hours,
        smearing_factor=smearing_factor,
        resid_q10=float(q10),
        resid_q90=float(q90),
        threshold_pct=threshold_pct,
    )


def predict_single_course(
    bundle: PricingModelBundle,
    total_hours: float,
    subject: str,
    institute_name: str,
    course_type: str,
    course_scope: str,
    tutor_count: int = 1,
) -> dict[str, float]:
    """Predict fair price, fair price/hr, and 80% empirical prediction interval."""
    if total_hours <= 0:
        raise ValueError("total_hours must be strictly positive.")
    row = pd.DataFrame(
        [
            {
                "log_hours": float(np.log(total_hours)),
                "tutor_count": int(tutor_count),
                "subject": subject,
                "institute_name": institute_name,
                "course_type": course_type,
                "course_scope": course_scope,
            }
        ]
    )
    log_pred = float(bundle.pipeline.predict(row)[0])
    fair_price = float(np.exp(log_pred) * bundle.smearing_factor)
    fair_pph = fair_price / float(total_hours)
    ci_low = float(np.exp(log_pred + bundle.resid_q10))
    ci_high = float(np.exp(log_pred + bundle.resid_q90))
    return {
        "fair_price": fair_price,
        "fair_pph": fair_pph,
        "ci_low": ci_low,
        "ci_high": ci_high,
    }
