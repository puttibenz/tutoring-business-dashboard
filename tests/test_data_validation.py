from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
COURSES_PATH = REPO_ROOT / "data" / "processed" / "cleaned_courses.csv"
TUTOR_MAP_PATH = REPO_ROOT / "data" / "processed" / "tutor_course_mapping.csv"


def test_legacy_files_removed():
    assert not (REPO_ROOT / "data" / "processed" / "cleanedv1.csv").exists()
    assert not (REPO_ROOT / "src" / "dump_html.py").exists()


def test_cleaned_courses_schema_and_completeness():
    assert COURSES_PATH.exists()
    df = pd.read_csv(COURSES_PATH)
    expected_cols = [
        "institute_name",
        "course_name",
        "tutor",
        "subject",
        "course_type",
        "learning_format",
        "total_hours",
        "price",
        "price_per_hour",
        "url",
        "course_scope",
    ]
    assert list(df.columns) == expected_cols
    assert len(df) >= 400
    assert df.isna().sum().sum() == 0
    for col in ["institute_name", "course_name", "tutor", "subject", "course_type", "url", "course_scope"]:
        assert not (df[col].astype(str) == "N/A").any()
    assert df.duplicated(subset=["institute_name", "course_name"]).sum() == 0


def test_cleaned_courses_numeric_consistency():
    df = pd.read_csv(COURSES_PATH)
    assert (df["price"] > 0).all()
    assert (df["total_hours"] > 0).all()
    assert (df["price_per_hour"] > 0).all()
    max_diff = (df["price"] / df["total_hours"] - df["price_per_hour"]).abs().max()
    assert max_diff <= 0.1


def test_tutor_mapping_referential_integrity():
    assert TUTOR_MAP_PATH.exists()
    courses = pd.read_csv(COURSES_PATH)
    tmap = pd.read_csv(TUTOR_MAP_PATH)
    assert list(tmap.columns) == ["institute_name", "course_name", "individual_tutor"]
    assert tmap.isna().sum().sum() == 0

    course_keys = set(zip(courses["institute_name"], courses["course_name"]))
    tmap_keys = set(zip(tmap["institute_name"], tmap["course_name"]))
    assert course_keys == tmap_keys
