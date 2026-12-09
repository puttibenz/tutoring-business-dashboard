from pathlib import Path

import pandas as pd

from streamlit_app.pricing_model import fit_pricing_model, predict_single_course

REPO_ROOT = Path(__file__).resolve().parents[1]
COURSES_PATH = REPO_ROOT / "data" / "processed" / "cleaned_courses.csv"
TUTOR_MAP_PATH = REPO_ROOT / "data" / "processed" / "tutor_course_mapping.csv"


def test_pricing_model_cv_quality_and_bulk_elasticity():
    courses = pd.read_csv(COURSES_PATH)
    tmap = pd.read_csv(TUTOR_MAP_PATH)
    bundle = fit_pricing_model(courses, tmap, threshold_pct=15.0)

    assert bundle.cv_r2_log > 0.60
    assert bundle.cv_r2_thb > 0.60
    assert 0.0 < bundle.beta_hours < 1.0
    assert bundle.smearing_factor > 0.9

    scored = bundle.scored_df
    assert len(scored) == len(courses)
    for col in ["fair_price", "fair_pph", "mispricing_pct", "valuation_label"]:
        assert scored[col].isna().sum() == 0
    assert (scored["fair_price"] > 0).all()

    labels = set(scored["valuation_label"].unique())
    assert labels.issubset({"Underpriced", "Fair", "Overpriced"})
    assert labels == {"Underpriced", "Fair", "Overpriced"}


def test_pricing_model_what_if_monotonicity_and_bounds():
    courses = pd.read_csv(COURSES_PATH)
    tmap = pd.read_csv(TUTOR_MAP_PATH)
    bundle = fit_pricing_model(courses, tmap)

    p50 = predict_single_course(
        bundle,
        total_hours=50.0,
        subject="ฟิสิกส์",
        institute_name="OnDemand",
        course_type="ติวเนื้อหา/เสริมเกรด",
        course_scope="Full Course (คอร์สเตรียมสอบ/รวมเทอม)",
        tutor_count=1,
    )
    p100 = predict_single_course(
        bundle,
        total_hours=100.0,
        subject="ฟิสิกส์",
        institute_name="OnDemand",
        course_type="ติวเนื้อหา/เสริมเกรด",
        course_scope="Full Course (คอร์สเตรียมสอบ/รวมเทอม)",
        tutor_count=1,
    )

    assert 0.0 < p50["ci_low"] < p50["fair_price"] < p50["ci_high"]
    assert 0.0 < p100["ci_low"] < p100["fair_price"] < p100["ci_high"]

    # Sub-linear bulk elasticity: doubling hours raises total price but lowers price/hr
    assert p100["fair_price"] > p50["fair_price"]
    assert p100["fair_pph"] < p50["fair_pph"]

    # Finite-difference log-log slope equals extracted beta_hours
    import math
    empirical_elasticity = (
        math.log(p100["fair_price"]) - math.log(p50["fair_price"])
    ) / (math.log(100.0) - math.log(50.0))
    assert abs(empirical_elasticity - bundle.beta_hours) < 1e-6
