from __future__ import annotations

import math

import pandas as pd
import plotly.express as px
import streamlit as st

from streamlit_app.optimizer import (
    COMBO_SUBJECT_MAP,
    CORE_SUBJECTS,
    SUBJECT_KEYWORDS,
    optimize_bundle_ilp,
)

__all__ = [
    "BundleCalculatorTab",
    "CORE_SUBJECTS",
    "SUBJECT_KEYWORDS",
    "COMBO_SUBJECT_MAP",
]


class BundleCalculatorTab:
    """Tab 3 — ILP Smart Bundle Optimizer (🧮)"""

    def __init__(self, courses_df: pd.DataFrame, tutor_map_df: pd.DataFrame):
        self.courses = courses_df
        self.tutor_map = tutor_map_df

    @property
    def core_subjects(self) -> list[str]:
        return CORE_SUBJECTS

    def render(self, filtered: pd.DataFrame, filtered_tutor_map: pd.DataFrame) -> None:
        st.markdown(
            f"""
        <div class="page-hero">
          <p class="eyebrow">Operations Research · SciPy HiGHS MILP</p>
          <h1>🧮 Smart Bundle Optimizer (ILP)</h1>
          <p class="subtitle">เลือกวิชาที่ต้องการเรียนและงบประมาณ — ระบบใช้ <strong>Integer Linear Programming</strong>
            หาชุดคอร์สผสมที่คุ้มค่าที่สุดจาก <strong>{len(filtered):,}</strong> คอร์ส (ตาม Smart Filters)
          </p>
        </div>
        """,
            unsafe_allow_html=True,
        )

        # ── Controls Row 1 ────────────────────────────────────────────────────
        col_subj, col_mode = st.columns([2, 1])
        with col_subj:
            selected_subjects: list[str] = st.multiselect(
                "📚 เลือกวิชาที่อยากเรียน (เลือกอย่างน้อย 1 วิชา)",
                options=CORE_SUBJECTS,
                default=["คณิตศาสตร์", "ฟิสิกส์", "เคมี"],
                key="tab3_bundle_subjects",
            )
        with col_mode:
            mode_label = st.radio(
                "⚙️ โหมด Optimization",
                options=[
                    "Minimize Cost (ครบทุกวิชา)",
                    "Maximize Coverage & Hours (ภายใต้งบ)",
                ],
                index=0,
                key="tab3_opt_mode",
            )

        mode = "min_cost" if mode_label.startswith("Minimize") else "max_value"

        # ── Controls Row 2 ────────────────────────────────────────────────────
        c_budget, c_scope, c_inst = st.columns([2, 1, 1])
        with c_budget:
            if mode == "min_cost":
                use_budget_cap = st.checkbox(
                    "💰 จำกัดงบประมาณสูงสุด (Budget Cap)",
                    value=False,
                    key="tab3_use_budget_cap",
                )
                max_budget = (
                    float(
                        st.number_input(
                            "งบประมาณสูงสุด (฿)",
                            min_value=500,
                            max_value=100000,
                            value=15000,
                            step=500,
                            key="tab3_budget_min_cost",
                        )
                    )
                    if use_budget_cap
                    else None
                )
            else:
                max_budget = float(
                    st.slider(
                        "💰 งบประมาณสูงสุด (฿)",
                        min_value=1000,
                        max_value=50000,
                        value=10000,
                        step=500,
                        key="tab3_budget_max_val",
                    )
                )

        with c_scope:
            full_course_only = st.toggle(
                "🔖 Full Course เท่านั้น",
                value=True,
                help="ตัดคอร์สแยกบท (Chapter) ออกเพื่อเทียบเฉพาะ Full Course",
                key="tab3_full_only",
            )
        with c_inst:
            single_institute_only = st.toggle(
                "🏫 สถาบันเดียวเท่านั้น",
                value=False,
                help="บังคับให้คอร์สทั้งหมดที่เลือกมาจากสถาบันเดียวกัน",
                key="tab3_single_inst",
            )

        if not selected_subjects:
            st.info("กรุณาเลือกอย่างน้อย **1 วิชา** เพื่อรันตัวคำนวณ ILP Optimizer")
            return

        if filtered.empty:
            st.warning("ไม่พบคอร์สที่ตรงกับ Smart Filters ด้านซ้าย กรุณาปรับตัวกรอง")
            return

        # ── Run MILP Solver ───────────────────────────────────────────────────
        result = optimize_bundle_ilp(
            selected_subjects=selected_subjects,
            pool=filtered,
            mode=mode,
            max_budget=max_budget,
            full_course_only=full_course_only,
            single_institute_only=single_institute_only,
        )

        st.divider()

        if result.status == "empty":
            st.warning(result.message)
            return

        if result.status == "infeasible":
            st.error(f"❌ {result.message}")
            if result.min_required_budget is not None:
                st.info(
                    f"💡 **คำแนะนำ:** หากเพิ่มงบเป็น **฿{result.min_required_budget:,.0f}** "
                    "ขึ้นไป ระบบสามารถจัดชุดคอร์สที่ครอบคลุมครบทุกวิชาได้"
                )
            return

        # ── KPI Row ───────────────────────────────────────────────────────────
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("💳 งบรวมที่เหมาะสมที่สุด", f"฿{result.total_cost:,.0f}")
        k2.metric(
            "⏱️ ชั่วโมงเรียนรวม",
            f"{result.total_hours:,.1f} ชม.",
            delta=f"เฉลี่ย ฿{result.effective_pph:,.1f}/ชม.",
            delta_color="off",
        )
        if result.savings_vs_singles is not None and result.savings_pct is not None:
            k3.metric(
                "💰 เทียบซื้อแยกแต่ละวิชา",
                f"฿{result.baseline_singles_cost:,.0f}",
                delta=(
                    f"ประหยัด ฿{result.savings_vs_singles:,.0f} ({result.savings_pct:.1f}%)"
                    if result.savings_vs_singles >= 0
                    else f"เพิ่ม ฿{abs(result.savings_vs_singles):,.0f}"
                ),
                delta_color="normal" if result.savings_vs_singles >= 0 else "inverse",
            )
        else:
            k3.metric("💰 เทียบซื้อแยกแต่ละวิชา", "N/A", delta="คอร์สแยกไม่ครบทุกวิชา", delta_color="off")

        k4.metric(
            "🎯 ครอบคลุมวิชา",
            f"{len(result.covered_subjects)} / {len(selected_subjects)} วิชา",
            delta=f"HiGHS Optimal · {result.solve_time_ms:.1f} ms",
            delta_color="off",
        )

        if result.missing_subjects:
            st.warning(
                f"⚠️ ภายใต้งบและเงื่อนไขปัจจุบัน ยังไม่ครอบคลุมวิชา: "
                f"**{', '.join(sorted(result.missing_subjects))}**"
            )

        # ── Optimal Combo Table ───────────────────────────────────────────────
        st.markdown(
            f"""
        <div class="section-header" style="margin-top:.75rem;">
          <div class="icon">✨</div>
          <div>
            <h2>ชุดคอร์สที่ ILP แนะนำ <span class="count-badge">{len(result.selected_courses)} คอร์ส</span></h2>
            <p>{result.message}</p>
          </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        opt_cols = [
            col
            for col in [
                "institute_name",
                "course_name",
                "covered_subjects",
                "course_type",
                "total_hours",
                "price",
                "price_per_hour",
                "url",
            ]
            if col in result.selected_courses.columns
        ]
        st.dataframe(
            result.selected_courses[opt_cols],
            width="stretch",
            hide_index=True,
            column_config={
                "institute_name": "สถาบัน",
                "course_name": "ชื่อคอร์ส",
                "covered_subjects": "วิชาที่ครอบคลุม",
                "course_type": "ประเภท",
                "total_hours": st.column_config.NumberColumn("ชั่วโมง", format="%.1f"),
                "price": st.column_config.NumberColumn("ราคา (฿)", format="฿%,.0f"),
                "price_per_hour": st.column_config.NumberColumn("฿/ชม.", format="฿%.1f"),
                "url": st.column_config.LinkColumn("ลิงก์", help="คลิกเพื่อเปิดหน้าคอร์ส"),
            },
        )

        # ── Strategy Comparison Chart ─────────────────────────────────────────
        chart_rows = [
            {
                "Strategy": "ILP Optimal Combo (SciPy HiGHS)",
                "Cost (THB)": result.total_cost,
            }
        ]
        if result.baseline_singles_complete and not math.isnan(result.baseline_singles_cost):
            chart_rows.append(
                {
                    "Strategy": "Cheapest Singles (All Separate)",
                    "Cost (THB)": result.baseline_singles_cost,
                }
            )
        if not result.best_single_bundle_df.empty:
            full_cov_bundles = result.best_single_bundle_df[
                result.best_single_bundle_df["coverage_score"] >= 0.99
            ]
            if not full_cov_bundles.empty:
                chart_rows.append(
                    {
                        "Strategy": "Best Single All-in-One Bundle",
                        "Cost (THB)": float(full_cov_bundles.iloc[0]["ราคา (฿)"]),
                    }
                )

        if len(chart_rows) > 1:
            comp_df = pd.DataFrame(chart_rows)
            fig_comp = px.bar(
                comp_df,
                x="Cost (THB)",
                y="Strategy",
                orientation="h",
                color="Strategy",
                text_auto=",.0f",
                color_discrete_map={
                    "ILP Optimal Combo (SciPy HiGHS)": "#2563EB",
                    "Cheapest Singles (All Separate)": "#94A3B8",
                    "Best Single All-in-One Bundle": "#10B981",
                },
                labels={"Cost (THB)": "งบรวม (บาท)", "Strategy": ""},
            )
            fig_comp.update_layout(
                showlegend=False,
                height=240,
                margin=dict(l=16, r=16, t=24, b=16),
                title="เปรียบเทียบงบรวม: ILP Hybrid Combo vs. Baseline",
            )
            st.plotly_chart(fig_comp, width="stretch")

        st.divider()

        # ── Side-by-Side Baseline Reference ───────────────────────────────────
        left, right = st.columns(2)

        with left:
            st.markdown(
                """
            <div class="section-header">
              <div class="icon">🧾</div>
              <div>
                <h2>Baseline 1: ซื้อแยกถูกสุดต่อวิชา</h2>
                <p>Cheapest single-subject course per target subject</p>
              </div>
            </div>
            """,
                unsafe_allow_html=True,
            )
            singles_df = result.baseline_singles_df
            missing_singles = singles_df[singles_df["ราคา (฿)"].isna()]["วิชา"].tolist()
            display_singles = singles_df.copy()
            display_singles["ราคา (฿)"] = display_singles["ราคา (฿)"].apply(
                lambda x: f"฿{x:,.0f}" if pd.notna(x) else "ไม่มีคอร์สแยก"
            )
            st.dataframe(
                display_singles[["วิชา", "คอร์ส", "สถาบัน", "ราคา (฿)"]],
                width="stretch",
                hide_index=True,
            )
            if missing_singles:
                st.warning(
                    f"⚠️ ไม่พบคอร์สแยกสำหรับ: {', '.join(missing_singles)} "
                    "(อาจถูกกรองออกโดย Smart Filters)"
                )

        with right:
            st.markdown(
                """
            <div class="section-header">
              <div class="icon" style="background:linear-gradient(135deg,#10B981,#059669);">&#128230;</div>
              <div>
                <h2>Baseline 2: แพ็กเกจเดี่ยวที่คุ้มสุด</h2>
                <p>Top single bundle packages ranked by coverage &amp; price</p>
              </div>
            </div>
            """,
                unsafe_allow_html=True,
            )
            if result.best_single_bundle_df.empty:
                st.info("ไม่พบคอร์สแพ็กเกจเดี่ยวที่ครอบคลุมวิชาที่เลือก")
            else:
                disp_b = result.best_single_bundle_df.copy()
                disp_b["coverage_score"] = disp_b["coverage_score"].apply(lambda x: f"{x * 100:.0f}%")
                disp_b["ราคา (฿)"] = disp_b["ราคา (฿)"].apply(lambda x: f"฿{x:,.0f}")
                st.dataframe(
                    disp_b[["คอร์ส", "สถาบัน", "ครอบคลุมวิชา", "coverage_score", "ชั่วโมง", "ราคา (฿)"]].rename(
                        columns={"coverage_score": "ครอบคลุม %"}
                    ),
                    width="stretch",
                    hide_index=True,
                )

        # ── Mathematical Formulation Expander ─────────────────────────────────
        with st.expander("📐 Mathematical Formulation (Integer Linear Programming)"):
            st.markdown(
                r"""
Let binary decision variable $x_i \in \{0, 1\}$ indicate whether course $i \in \{1,\dots,N\}$ with price $p_i$, hours $h_i$, and covered subject set $C_i$ is selected for target subjects $S$:

**Mode 1 — Minimum Cost Set Cover (`min_cost`)**:
$$\min_{x \in \{0,1\}^N} \sum_{i=1}^{N} (p_i + \varepsilon)\, x_i \quad \text{s.t.} \quad \sum_{i:\, s \in C_i} x_i \ge 1 \;\; \forall s \in S, \qquad \sum_{i=1}^{N} p_i x_i \le B_{\max}$$

**Mode 2 — Budget-Constrained Value Maximization (`max_value`)** with subject indicator $y_s \in \{0,1\}$:
$$\max_{x, y} \left( W \sum_{s \in S} y_s + \sum_{i=1}^{N} h_i x_i \right) \quad \text{s.t.} \quad y_s \le \sum_{i:\, s \in C_i} x_i, \;\; \sum_{i:\, s \in C_i} x_i \le 2, \;\; \sum_{i=1}^{N} p_i x_i \le B_{\max}$$

When **Single Institute Only** is active, binary indicators $z_k \in \{0,1\}$ enforce $\sum_k z_k \le 1$ and $x_i \le z_{k(i)}$ for every course $i$ belonging to institute $k(i)$.
                """
            )
