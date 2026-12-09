from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp

FULL_COURSE_LABEL = "Full Course (คอร์สเตรียมสอบ/รวมเทอม)"

CORE_SUBJECTS: list[str] = [
    "คณิตศาสตร์",
    "ฟิสิกส์",
    "เคมี",
    "ชีววิทยา",
    "ภาษาไทย",
    "สังคมศึกษา",
    "ภาษาอังกฤษ",
    "ความถนัด (TGAT/TPAT/สอบเฉพาะทาง)",
]

SUBJECT_KEYWORDS: dict[str, list[str]] = {
    "คณิตศาสตร์": ["คณิต", "เลข"],
    "ฟิสิกส์": ["ฟิสิกส์", "physics"],
    "เคมี": ["เคมี", "chemistry"],
    "ชีววิทยา": ["ชีวะ", "ชีววิทยา", "ชีวภาพ", "biology", "bio "],
    "ภาษาไทย": ["ภาษาไทย", "ไทย-สังคม", "ไทย+สังคม"],
    "สังคมศึกษา": ["สังคม", "ไทย-สังคม", "ไทย+สังคม"],
    "ภาษาอังกฤษ": ["อังกฤษ", "english"],
    "ความถนัด (TGAT/TPAT/สอบเฉพาะทาง)": ["tgat", "tpat", "ความถนัด"],
}

COMBO_SUBJECT_MAP: dict[str, list[str]] = {
    "ภาษาไทย-สังคมศึกษา": ["ภาษาไทย", "สังคมศึกษา"],
    "วิทยาศาสตร์รวม (ฟิสิกส์/เคมี/ชีวะ)": ["ฟิสิกส์", "เคมี", "ชีววิทยา"],
    "แพ็กเกจวิทย์-คณิต (รวมวิชา)": ["ฟิสิกส์", "เคมี", "ชีววิทยา", "คณิตศาสตร์"],
    "แพ็กเกจเตรียมสอบแพทย์ (กสพท/TPAT1)": [
        "ฟิสิกส์",
        "เคมี",
        "ชีววิทยา",
        "คณิตศาสตร์",
        "ภาษาไทย",
        "สังคมศึกษา",
        "ภาษาอังกฤษ",
        "ความถนัด (TGAT/TPAT/สอบเฉพาะทาง)",
    ],
    "แพ็กเกจเตรียมสอบวิศวะ (TPAT3)": [
        "ฟิสิกส์",
        "คณิตศาสตร์",
        "ภาษาอังกฤษ",
        "ความถนัด (TGAT/TPAT/สอบเฉพาะทาง)",
    ],
    "ความถนัด (TGAT/TPAT/สอบเฉพาะทาง)": ["ความถนัด (TGAT/TPAT/สอบเฉพาะทาง)"],
}


@dataclass(frozen=True)
class OptimizationResult:
    status: Literal["optimal", "infeasible", "empty"]
    mode: Literal["min_cost", "max_value"]
    selected_courses: pd.DataFrame
    total_cost: float
    total_hours: float
    effective_pph: float
    covered_subjects: set[str]
    missing_subjects: set[str]
    baseline_singles_df: pd.DataFrame
    baseline_singles_cost: float
    baseline_singles_complete: bool
    best_single_bundle_df: pd.DataFrame
    savings_vs_singles: float | None
    savings_pct: float | None
    min_required_budget: float | None
    solve_time_ms: float
    message: str


def get_course_subjects(row: pd.Series) -> set[str]:
    """Return the set of core subjects covered by a course row.

    For combo buckets and package courses, parse the explicit course title
    against ``SUBJECT_KEYWORDS`` first to avoid falsely assigning subjects that
    belong to a generic bucket (e.g. a TPAT1-only course inside the medical
    prep bucket) and fall back to ``COMBO_SUBJECT_MAP`` only when no title
    keywords match.
    """
    subj = str(row.get("subject", ""))
    name = str(row.get("course_name", ""))
    course_type = str(row.get("course_type", ""))
    # Strip "เชาวน์ปัญญาคณิต" so TPAT1 quantitative aptitude is not mislabeled as A-Level Math
    name_for_scan = name.replace("เชาวน์ปัญญาคณิต", "").lower()

    covered: set[str] = set()
    is_pack = (
        course_type == "คอร์สแพ็กเกจ"
        or "pack" in name_for_scan
        or "แพ็ก" in name
    )

    if subj in CORE_SUBJECTS:
        covered.add(subj)
        if is_pack:
            for core_subj, kws in SUBJECT_KEYWORDS.items():
                if any(kw in name_for_scan for kw in kws):
                    covered.add(core_subj)
    elif subj in COMBO_SUBJECT_MAP:
        for core_subj, kws in SUBJECT_KEYWORDS.items():
            if any(kw in name_for_scan for kw in kws):
                covered.add(core_subj)
        if not covered:
            covered.update(COMBO_SUBJECT_MAP[subj])
    else:
        for core_subj, kws in SUBJECT_KEYWORDS.items():
            if any(kw in name_for_scan for kw in kws):
                covered.add(core_subj)

    return covered


def _apply_scope_and_validity(
    pool: pd.DataFrame,
    full_course_only: bool,
) -> pd.DataFrame:
    if pool.empty:
        return pool.copy()
    valid = pool[(pool["price"] > 0) & (pool["total_hours"] > 0)].copy()
    if full_course_only and "course_scope" in valid.columns:
        valid = valid[valid["course_scope"] == FULL_COURSE_LABEL]
    return valid


def find_cheapest_singles(
    selected_subjects: list[str],
    pool: pd.DataFrame,
    full_course_only: bool = True,
) -> tuple[pd.DataFrame, float, bool]:
    """Find cheapest single-subject course per target subject."""
    valid = _apply_scope_and_validity(pool, full_course_only=full_course_only)
    rows = []
    total = 0.0
    complete = bool(selected_subjects)

    for subj in selected_subjects:
        if valid.empty:
            candidates = valid
        else:
            candidates = valid[
                (valid["subject"] == subj)
                & (valid["course_type"].isin(["ติวเนื้อหา/เสริมเกรด", "ปูพื้นฐาน"]))
            ]
        if candidates.empty:
            complete = False
            rows.append(
                {
                    "วิชา": subj,
                    "คอร์ส": "ไม่พบคอร์สแยก",
                    "สถาบัน": "-",
                    "ชั่วโมง": None,
                    "ราคา (฿)": None,
                    "url": "",
                }
            )
        else:
            best = candidates.loc[candidates["price"].idxmin()]
            rows.append(
                {
                    "วิชา": subj,
                    "คอร์ส": best["course_name"],
                    "สถาบัน": best["institute_name"],
                    "ชั่วโมง": float(best["total_hours"]),
                    "ราคา (฿)": float(best["price"]),
                    "url": best.get("url", ""),
                }
            )
            total += float(best["price"])

    singles_df = pd.DataFrame(rows)
    baseline_cost = total if complete else math.nan
    return singles_df, baseline_cost, complete


def find_best_single_bundles(
    selected_subjects: list[str],
    pool: pd.DataFrame,
    require_full_coverage: bool = False,
    full_course_only: bool = True,
) -> pd.DataFrame:
    """Rank individual bundle packages by target subject coverage and price."""
    if not selected_subjects or pool.empty:
        return pd.DataFrame()
    valid = _apply_scope_and_validity(pool, full_course_only=full_course_only)
    selected_set = set(selected_subjects)
    bundles = valid[valid["course_type"] == "คอร์สแพ็กเกจ"].copy()
    if bundles.empty:
        return pd.DataFrame()

    records = []
    for _, row in bundles.iterrows():
        covered = get_course_subjects(row)
        overlap = covered & selected_set
        if require_full_coverage and overlap != selected_set:
            continue
        if not overlap:
            continue
        score = len(overlap) / len(selected_set)
        records.append(
            {
                "คอร์ส": row["course_name"],
                "สถาบัน": row["institute_name"],
                "ครอบคลุมวิชา": ", ".join(sorted(overlap)),
                "coverage_score": round(score, 2),
                "ชั่วโมง": float(row["total_hours"]),
                "ราคา (฿)": float(row["price"]),
                "url": row.get("url", ""),
            }
        )

    if not records:
        return pd.DataFrame()
    result = pd.DataFrame(records).sort_values(
        ["coverage_score", "ราคา (฿)"], ascending=[False, True]
    )
    return result.head(5).reset_index(drop=True)


def _solve_milp(
    candidates: pd.DataFrame,
    cov_sets: list[set[str]],
    target_subjects: list[str],
    mode: Literal["min_cost", "max_value"],
    max_budget: float | None,
    single_institute_only: bool,
    max_courses_per_subject: int,
) -> tuple[bool, np.ndarray | None]:
    """Build and solve the binary MILP using SciPy HiGHS."""
    n_cand = len(candidates)
    n_subj = len(target_subjects)
    prices = candidates["price"].to_numpy(dtype=float)
    hours = candidates["total_hours"].to_numpy(dtype=float)

    institutes = sorted(candidates["institute_name"].astype(str).unique())
    inst_to_idx = {inst: idx for idx, inst in enumerate(institutes)}
    cand_inst_idx = [inst_to_idx[str(inst)] for inst in candidates["institute_name"]]
    n_inst = len(institutes) if single_institute_only else 0

    if mode == "min_cost":
        n_y = 0
        n_vars = n_cand + n_inst
        c = np.zeros(n_vars, dtype=float)
        c[:n_cand] = prices + 1e-3  # tie-breaker favors fewer courses
    else:
        n_y = n_subj
        n_vars = n_cand + n_y + n_inst
        c = np.zeros(n_vars, dtype=float)
        # Tight lexicographic weight keeps objective well-conditioned alongside mip_rel_gap=0.0
        big_w = max(100.0, float(hours.sum()) + 10.0)
        c[:n_cand] = -hours + 1e-6 * prices
        c[n_cand : n_cand + n_y] = -big_w

    rows_a: list[np.ndarray] = []
    lb: list[float] = []
    ub: list[float] = []

    if mode == "min_cost":
        # Subject coverage: sum_{i: s in C_i} x_i >= 1
        for subj in target_subjects:
            row = np.zeros(n_vars, dtype=float)
            for i, c_set in enumerate(cov_sets):
                if subj in c_set:
                    row[i] = 1.0
            rows_a.append(row)
            lb.append(1.0)
            ub.append(np.inf)
    else:
        # Coverage linking & anti-stuffing for max_value
        for s_idx, subj in enumerate(target_subjects):
            link_row = np.zeros(n_vars, dtype=float)
            cap_row = np.zeros(n_vars, dtype=float)
            for i, c_set in enumerate(cov_sets):
                if subj in c_set:
                    link_row[i] = -1.0
                    cap_row[i] = 1.0
            link_row[n_cand + s_idx] = 1.0
            rows_a.append(link_row)
            lb.append(-np.inf)
            ub.append(0.0)

            if max_courses_per_subject > 0:
                rows_a.append(cap_row)
                lb.append(-np.inf)
                ub.append(float(max_courses_per_subject))

    # Budget cap
    if max_budget is not None:
        b_row = np.zeros(n_vars, dtype=float)
        b_row[:n_cand] = prices
        rows_a.append(b_row)
        lb.append(-np.inf)
        ub.append(float(max_budget))

    # Single-institute constraints
    if single_institute_only and n_inst > 0:
        z_offset = n_cand + n_y
        sum_z_row = np.zeros(n_vars, dtype=float)
        sum_z_row[z_offset : z_offset + n_inst] = 1.0
        rows_a.append(sum_z_row)
        lb.append(-np.inf)
        ub.append(1.0)

        for i in range(n_cand):
            link_inst = np.zeros(n_vars, dtype=float)
            link_inst[i] = 1.0
            link_inst[z_offset + cand_inst_idx[i]] = -1.0
            rows_a.append(link_inst)
            lb.append(-np.inf)
            ub.append(0.0)

    a_mat = np.vstack(rows_a) if rows_a else np.zeros((0, n_vars), dtype=float)
    constraints = LinearConstraint(a_mat, lb=lb, ub=ub) if rows_a else ()
    integrality = np.ones(n_vars, dtype=int)
    bounds = Bounds(lb=np.zeros(n_vars), ub=np.ones(n_vars))

    res = milp(
        c=c,
        integrality=integrality,
        bounds=bounds,
        constraints=constraints,
        options={"mip_rel_gap": 0.0},
    )
    if not res.success or res.x is None:
        return False, None
    x_mask = res.x[:n_cand] > 0.5
    return True, x_mask


def optimize_bundle_ilp(
    selected_subjects: list[str],
    pool: pd.DataFrame,
    mode: Literal["min_cost", "max_value"] = "min_cost",
    max_budget: float | None = None,
    full_course_only: bool = True,
    single_institute_only: bool = False,
    max_courses_per_subject: int = 2,
) -> OptimizationResult:
    """Solve the course bundle selection problem using Mixed-Integer Linear Programming."""
    t0 = time.perf_counter()

    # Deduplicate target subjects while preserving order
    target_subjects = list(dict.fromkeys(selected_subjects))
    singles_df, baseline_cost, baseline_complete = find_cheapest_singles(
        target_subjects, pool, full_course_only=full_course_only
    )
    best_bundles_df = find_best_single_bundles(
        target_subjects, pool, require_full_coverage=False, full_course_only=full_course_only
    )

    empty_selected = pd.DataFrame(
        columns=list(pool.columns) + ["covered_subjects"]
        if not pool.empty
        else ["institute_name", "course_name", "subject", "course_type", "total_hours", "price", "price_per_hour", "url", "covered_subjects"]
    )

    if not target_subjects or pool.empty:
        elapsed = (time.perf_counter() - t0) * 1000.0
        return OptimizationResult(
            status="empty",
            mode=mode,
            selected_courses=empty_selected,
            total_cost=0.0,
            total_hours=0.0,
            effective_pph=0.0,
            covered_subjects=set(),
            missing_subjects=set(target_subjects),
            baseline_singles_df=singles_df,
            baseline_singles_cost=baseline_cost,
            baseline_singles_complete=baseline_complete,
            best_single_bundle_df=best_bundles_df,
            savings_vs_singles=None,
            savings_pct=None,
            min_required_budget=None,
            solve_time_ms=elapsed,
            message="No target subjects or candidate courses provided.",
        )

    valid = _apply_scope_and_validity(pool, full_course_only=full_course_only).reset_index(drop=True)
    target_set = set(target_subjects)
    all_cov_sets = [get_course_subjects(row) & target_set for _, row in valid.iterrows()]
    keep_idx = [i for i, cov in enumerate(all_cov_sets) if len(cov) > 0]

    if not keep_idx:
        elapsed = (time.perf_counter() - t0) * 1000.0
        return OptimizationResult(
            status="empty",
            mode=mode,
            selected_courses=empty_selected,
            total_cost=0.0,
            total_hours=0.0,
            effective_pph=0.0,
            covered_subjects=set(),
            missing_subjects=set(target_subjects),
            baseline_singles_df=singles_df,
            baseline_singles_cost=baseline_cost,
            baseline_singles_complete=baseline_complete,
            best_single_bundle_df=best_bundles_df,
            savings_vs_singles=None,
            savings_pct=None,
            min_required_budget=None,
            solve_time_ms=elapsed,
            message="No candidate courses cover any of the selected subjects under current filters.",
        )

    candidates = valid.iloc[keep_idx].reset_index(drop=True)
    cov_sets = [all_cov_sets[i] for i in keep_idx]

    union_cov = set().union(*cov_sets)
    uncoverable = target_set - union_cov

    if mode == "min_cost" and uncoverable:
        elapsed = (time.perf_counter() - t0) * 1000.0
        return OptimizationResult(
            status="infeasible",
            mode=mode,
            selected_courses=empty_selected,
            total_cost=0.0,
            total_hours=0.0,
            effective_pph=0.0,
            covered_subjects=set(),
            missing_subjects=uncoverable,
            baseline_singles_df=singles_df,
            baseline_singles_cost=baseline_cost,
            baseline_singles_complete=baseline_complete,
            best_single_bundle_df=best_bundles_df,
            savings_vs_singles=None,
            savings_pct=None,
            min_required_budget=None,
            solve_time_ms=elapsed,
            message=f"No courses available for: {', '.join(sorted(uncoverable))}.",
        )

    effective_budget = max_budget
    if mode == "max_value" and effective_budget is None:
        effective_budget = float(candidates["price"].sum())

    if effective_budget is not None and effective_budget < float(candidates["price"].min()):
        min_req = None
        if mode == "min_cost":
            ok_unconstrained, x_unconstrained = _solve_milp(
                candidates=candidates,
                cov_sets=cov_sets,
                target_subjects=target_subjects,
                mode="min_cost",
                max_budget=None,
                single_institute_only=single_institute_only,
                max_courses_per_subject=max_courses_per_subject,
            )
            if ok_unconstrained and x_unconstrained is not None:
                min_req = float(candidates.loc[x_unconstrained, "price"].sum())
        elapsed = (time.perf_counter() - t0) * 1000.0
        return OptimizationResult(
            status="infeasible",
            mode=mode,
            selected_courses=empty_selected,
            total_cost=0.0,
            total_hours=0.0,
            effective_pph=0.0,
            covered_subjects=set(),
            missing_subjects=set(target_subjects),
            baseline_singles_df=singles_df,
            baseline_singles_cost=baseline_cost,
            baseline_singles_complete=baseline_complete,
            best_single_bundle_df=best_bundles_df,
            savings_vs_singles=None,
            savings_pct=None,
            min_required_budget=min_req,
            solve_time_ms=elapsed,
            message=(
                f"Budget ฿{effective_budget:,.0f} is below the cheapest eligible course "
                f"(฿{float(candidates['price'].min()):,.0f})."
            ),
        )

    feasible, x_mask = _solve_milp(
        candidates=candidates,
        cov_sets=cov_sets,
        target_subjects=target_subjects,
        mode=mode,
        max_budget=effective_budget,
        single_institute_only=single_institute_only,
        max_courses_per_subject=max_courses_per_subject,
    )

    if not feasible or x_mask is None:
        min_req = None
        if mode == "min_cost" and effective_budget is not None:
            ok_unconstrained, x_unconstrained = _solve_milp(
                candidates=candidates,
                cov_sets=cov_sets,
                target_subjects=target_subjects,
                mode="min_cost",
                max_budget=None,
                single_institute_only=single_institute_only,
                max_courses_per_subject=max_courses_per_subject,
            )
            if ok_unconstrained and x_unconstrained is not None:
                min_req = float(candidates.loc[x_unconstrained, "price"].sum())
        elapsed = (time.perf_counter() - t0) * 1000.0
        msg = "Infeasible: no course combination satisfies all active constraints."
        if min_req is not None:
            msg = (
                f"Budget ฿{effective_budget:,.0f} is too low to cover all {len(target_subjects)} "
                f"subjects (minimum required budget: ฿{min_req:,.0f})."
            )
        elif single_institute_only:
            msg = "Infeasible under Single-Institute constraint: no single institute covers all selected subjects."
        return OptimizationResult(
            status="infeasible",
            mode=mode,
            selected_courses=empty_selected,
            total_cost=0.0,
            total_hours=0.0,
            effective_pph=0.0,
            covered_subjects=set(),
            missing_subjects=set(target_subjects),
            baseline_singles_df=singles_df,
            baseline_singles_cost=baseline_cost,
            baseline_singles_complete=baseline_complete,
            best_single_bundle_df=best_bundles_df,
            savings_vs_singles=None,
            savings_pct=None,
            min_required_budget=min_req,
            solve_time_ms=elapsed,
            message=msg,
        )

    selected_df = candidates.loc[x_mask].copy()
    selected_cov = [cov_sets[i] for i, flag in enumerate(x_mask) if flag]
    selected_df["covered_subjects"] = [", ".join(sorted(c)) for c in selected_cov]
    selected_df = selected_df.sort_values(["price", "total_hours"], ascending=[True, False]).reset_index(drop=True)

    covered = set().union(*selected_cov) if selected_cov else set()
    missing = target_set - covered
    total_cost = float(selected_df["price"].sum())
    total_hours = float(selected_df["total_hours"].sum())
    eff_pph = total_cost / total_hours if total_hours > 0 else 0.0

    savings = None
    savings_pct = None
    if baseline_complete and not math.isnan(baseline_cost) and baseline_cost > 0 and not missing:
        savings = baseline_cost - total_cost
        savings_pct = (savings / baseline_cost) * 100.0

    elapsed = (time.perf_counter() - t0) * 1000.0
    if mode == "min_cost":
        msg = f"Optimal minimum-cost combo found across {len(selected_df)} course(s)."
    else:
        msg = (
            f"Maximized value within budget: covered {len(covered)}/{len(target_subjects)} subjects "
            f"and {total_hours:,.1f} learning hours across {len(selected_df)} course(s)."
        )

    return OptimizationResult(
        status="optimal",
        mode=mode,
        selected_courses=selected_df,
        total_cost=total_cost,
        total_hours=total_hours,
        effective_pph=eff_pph,
        covered_subjects=covered,
        missing_subjects=missing,
        baseline_singles_df=singles_df,
        baseline_singles_cost=baseline_cost,
        baseline_singles_complete=baseline_complete,
        best_single_bundle_df=best_bundles_df,
        savings_vs_singles=savings,
        savings_pct=savings_pct,
        min_required_budget=None,
        solve_time_ms=elapsed,
        message=msg,
    )
