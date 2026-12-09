from pathlib import Path

import pandas as pd

from streamlit_app.optimizer import FULL_COURSE_LABEL, optimize_bundle_ilp

REPO_ROOT = Path(__file__).resolve().parents[1]
COURSES_PATH = REPO_ROOT / "data" / "processed" / "cleaned_courses.csv"


def _make_synthetic_pool() -> pd.DataFrame:
    rows = [
        # Singles (Institute A & B)
        {
            "institute_name": "InstA",
            "course_name": "Single Math",
            "subject": "คณิตศาสตร์",
            "course_type": "ติวเนื้อหา/เสริมเกรด",
            "total_hours": 40.0,
            "price": 2000.0,
            "price_per_hour": 50.0,
            "course_scope": FULL_COURSE_LABEL,
            "url": "https://example.com/1",
        },
        {
            "institute_name": "InstA",
            "course_name": "Single Physics",
            "subject": "ฟิสิกส์",
            "course_type": "ติวเนื้อหา/เสริมเกรด",
            "total_hours": 40.0,
            "price": 2000.0,
            "price_per_hour": 50.0,
            "course_scope": FULL_COURSE_LABEL,
            "url": "https://example.com/2",
        },
        {
            "institute_name": "InstB",
            "course_name": "Single Chem",
            "subject": "เคมี",
            "course_type": "ติวเนื้อหา/เสริมเกรด",
            "total_hours": 30.0,
            "price": 1500.0,
            "price_per_hour": 50.0,
            "course_scope": FULL_COURSE_LABEL,
            "url": "https://example.com/3",
        },
        # Bundle Math+Physics (InstA) = 3000 -> beats 2000+2000=4000
        {
            "institute_name": "InstA",
            "course_name": "Pack คณิต + ฟิสิกส์",
            "subject": "วิทยาศาสตร์รวม (ฟิสิกส์/เคมี/ชีวะ)",
            "course_type": "คอร์สแพ็กเกจ",
            "total_hours": 90.0,
            "price": 3000.0,
            "price_per_hour": 33.33,
            "course_scope": FULL_COURSE_LABEL,
            "url": "https://example.com/4",
        },
        # Mega-bundle covering all 3 at InstA = 5000 (worse than 3000+1500=4500 cross-institute,
        # but only feasible single-institute option if InstA has no cheap Chem)
        {
            "institute_name": "InstA",
            "course_name": "Pack คณิต + ฟิสิกส์ + เคมี",
            "subject": "แพ็กเกจวิทย์-คณิต (รวมวิชา)",
            "course_type": "คอร์สแพ็กเกจ",
            "total_hours": 150.0,
            "price": 5000.0,
            "price_per_hour": 33.33,
            "course_scope": FULL_COURSE_LABEL,
            "url": "https://example.com/5",
        },
        # Chapter course (cheaper, should be excluded when full_course_only=True)
        {
            "institute_name": "InstB",
            "course_name": "Chapter Math Mini",
            "subject": "คณิตศาสตร์",
            "course_type": "ติวเนื้อหา/เสริมเกรด",
            "total_hours": 5.0,
            "price": 300.0,
            "price_per_hour": 60.0,
            "course_scope": "Chapter (คอร์สเนื้อหาแยกบท)",
            "url": "https://example.com/6",
        },
    ]
    return pd.DataFrame(rows)


def test_ilp_min_cost_combo_and_hybrid_advantage():
    pool = _make_synthetic_pool()

    # 2 subjects: bundle(3000) beats singles(4000)
    res2 = optimize_bundle_ilp(["คณิตศาสตร์", "ฟิสิกส์"], pool, mode="min_cost")
    assert res2.status == "optimal"
    assert res2.total_cost == 3000.0
    assert res2.covered_subjects == {"คณิตศาสตร์", "ฟิสิกส์"}
    assert res2.savings_vs_singles == 1000.0

    # 3 subjects: hybrid bundle(3000) + single Chem(1500) = 4500 beats mega-bundle(5000) and singles(5500)
    res3 = optimize_bundle_ilp(["คณิตศาสตร์", "ฟิสิกส์", "เคมี"], pool, mode="min_cost")
    assert res3.status == "optimal"
    assert res3.total_cost == 4500.0
    assert res3.covered_subjects == {"คณิตศาสตร์", "ฟิสิกส์", "เคมี"}
    assert len(res3.selected_courses) == 2


def test_ilp_min_cost_budget_infeasible_reports_min_required():
    pool = _make_synthetic_pool()
    res = optimize_bundle_ilp(
        ["คณิตศาสตร์", "ฟิสิกส์", "เคมี"],
        pool,
        mode="min_cost",
        max_budget=2500.0,
    )
    assert res.status == "infeasible"
    assert res.min_required_budget == 4500.0


def test_ilp_max_value_budget_and_coverage():
    pool = _make_synthetic_pool()
    res = optimize_bundle_ilp(
        ["คณิตศาสตร์", "ฟิสิกส์", "เคมี"],
        pool,
        mode="max_value",
        max_budget=3500.0,
    )
    assert res.status == "optimal"
    assert res.total_cost <= 3500.0
    assert res.covered_subjects == {"คณิตศาสตร์", "ฟิสิกส์"}
    assert res.total_hours == 90.0


def test_ilp_single_institute_constraint():
    pool = _make_synthetic_pool()
    res = optimize_bundle_ilp(
        ["คณิตศาสตร์", "ฟิสิกส์", "เคมี"],
        pool,
        mode="min_cost",
        single_institute_only=True,
    )
    assert res.status == "optimal"
    assert res.selected_courses["institute_name"].nunique() == 1
    assert res.total_cost == 5000.0


def test_ilp_full_course_only_excludes_chapters():
    pool = _make_synthetic_pool()
    res_full = optimize_bundle_ilp(["คณิตศาสตร์"], pool, mode="min_cost", full_course_only=True)
    assert res_full.total_cost == 2000.0

    res_all = optimize_bundle_ilp(["คณิตศาสตร์"], pool, mode="min_cost", full_course_only=False)
    assert res_all.total_cost == 300.0


def test_ilp_edge_cases():
    pool = _make_synthetic_pool()
    res_empty_pool = optimize_bundle_ilp(["คณิตศาสตร์"], pool.iloc[0:0], mode="min_cost")
    assert res_empty_pool.status == "empty"

    res_empty_subjs = optimize_bundle_ilp([], pool, mode="min_cost")
    assert res_empty_subjs.status == "empty"

    res_missing = optimize_bundle_ilp(["ภาษาอังกฤษ"], pool, mode="min_cost")
    assert res_missing.status == "empty"

    res_partial_missing = optimize_bundle_ilp(["คณิตศาสตร์", "ภาษาอังกฤษ"], pool, mode="min_cost")
    assert res_partial_missing.status == "infeasible"
    assert "ภาษาอังกฤษ" in res_partial_missing.missing_subjects


def test_ilp_real_dataset_integration():
    courses = pd.read_csv(COURSES_PATH)

    res_min = optimize_bundle_ilp(
        ["คณิตศาสตร์", "ฟิสิกส์", "เคมี"],
        courses,
        mode="min_cost",
        full_course_only=True,
    )
    assert res_min.status == "optimal"
    assert res_min.covered_subjects == {"คณิตศาสตร์", "ฟิสิกส์", "เคมี"}
    assert res_min.baseline_singles_complete
    assert res_min.total_cost <= res_min.baseline_singles_cost

    res_max = optimize_bundle_ilp(
        ["คณิตศาสตร์", "ฟิสิกส์", "เคมี", "ภาษาอังกฤษ"],
        courses,
        mode="max_value",
        max_budget=10000.0,
        full_course_only=True,
    )
    assert res_max.status == "optimal"
    assert res_max.total_cost <= 10000.0
    assert len(res_max.covered_subjects) >= 1

    res_max_3 = optimize_bundle_ilp(
        ["คณิตศาสตร์", "ฟิสิกส์", "เคมี"],
        courses,
        mode="max_value",
        max_budget=10000.0,
        full_course_only=True,
    )
    assert res_max_3.status == "optimal"
    assert res_max_3.covered_subjects == {"คณิตศาสตร์", "ฟิสิกส์", "เคมี"}
    assert res_max_3.total_cost <= 10000.0
    assert res_max_3.total_hours >= 280.0
