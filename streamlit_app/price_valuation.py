from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from streamlit_app.pricing_model import (
    PricingModelBundle,
    classify_mispricing,
    predict_single_course,
)


class PriceValuationTab:
    """Tab 5 — Fair Price Valuation & Mispricing Engine (🏷️)"""

    def __init__(
        self,
        courses_df: pd.DataFrame,
        tutor_map_df: pd.DataFrame,
        model_bundle: PricingModelBundle,
    ):
        self.courses = courses_df
        self.tutor_map = tutor_map_df
        self.bundle = model_bundle

    def render(self, filtered: pd.DataFrame, filtered_tutor_map: pd.DataFrame) -> None:
        b = self.bundle

        st.markdown(
            """
        <div class="page-hero">
          <p class="eyebrow">Statistical Modeling · Log-Linear Ridge Regression (5-Fold CV)</p>
          <h1>🏷️ ประเมินราคายุติธรรม (Price Valuation)</h1>
          <p class="subtitle">แบบจำลอง Out-of-Fold Ridge Regression ประเมิน Fair Market Price ตรวจจับคอร์ส
            <strong>Underpriced / Overpriced</strong> และคำนวณ <strong>Bulk Discount Elasticity</strong></p>
        </div>
        """,
            unsafe_allow_html=True,
        )

        # ── Model Performance KPIs ────────────────────────────────────────────
        k1, k2, k3, k4 = st.columns(4)
        k1.metric(
            "5-Fold CV R² (Log)",
            f"{b.cv_r2_log:.3f}",
            delta=f"THB Scale R² = {b.cv_r2_thb:.3f}",
            delta_color="off",
        )
        k2.metric(
            "CV Median APE",
            f"{b.cv_mdape_pct:.1f}%",
            delta=f"Mean APE = {b.cv_mape_pct:.1f}%",
            delta_color="off",
        )
        k3.metric(
            "CV MAE",
            f"฿{b.cv_mae_thb:,.0f}",
            delta=f"Ridge α = {b.alpha_:.2f}",
            delta_color="off",
        )
        k4.metric(
            "Bulk Elasticity (β)",
            f"{b.beta_hours:.3f}",
            delta=f"1% more hrs → +{b.beta_hours:.2f}% price",
            delta_color="normal",
        )

        st.divider()

        # ── Threshold Control + Filtered Scoring ──────────────────────────────
        col_t, col_info = st.columns([1, 2])
        with col_t:
            threshold_pct = float(
                st.slider(
                    "🎯 เกณฑ์ตัดสิน Underpriced / Overpriced (±%)",
                    min_value=10,
                    max_value=30,
                    value=15,
                    step=1,
                    key="tab5_threshold_pct",
                )
            )

        if filtered.empty:
            st.info("ไม่พบคอร์สที่ตรงกับ Smart Filters ด้านซ้าย กรุณาปรับตัวกรองเพื่อดูกราฟและตารางประเมินราคา")
        else:
            scored_filtered = b.scored_df.merge(
                filtered[["institute_name", "course_name"]].drop_duplicates(),
                on=["institute_name", "course_name"],
                how="inner",
            ).copy()

            if scored_filtered.empty:
                st.info("ไม่พบข้อมูลที่ตรงกับตัวกรองปัจจุบัน")
            else:
                scored_filtered["valuation_label"] = classify_mispricing(
                    scored_filtered["mispricing_pct"],
                    threshold_pct=threshold_pct,
                )
                counts = scored_filtered["valuation_label"].value_counts()
                n_under = int(counts.get("Underpriced", 0))
                n_fair = int(counts.get("Fair", 0))
                n_over = int(counts.get("Overpriced", 0))

                with col_info:
                    st.markdown(
                        f"""
                    <div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:10px;
                                padding:0.9rem 1.2rem;margin-top:0.4rem;">
                      <span style="font-size:0.85rem;color:#334155;">
                        จาก <strong>{len(scored_filtered)}</strong> คอร์สที่กรอง:
                        &nbsp;🟢 <strong style="color:#059669;">Underpriced: {n_under}</strong>
                        &nbsp;|&nbsp;⚪ <strong style="color:#475569;">Fair (±{threshold_pct:.0f}%): {n_fair}</strong>
                        &nbsp;|&nbsp;🔴 <strong style="color:#DC2626;">Overpriced: {n_over}</strong>
                      </span>
                    </div>
                    """,
                        unsafe_allow_html=True,
                    )

                # ── Fair Price vs Actual Scatter ──────────────────────────────
                st.markdown(
                    """
                <div class="section-header" style="margin-top:1rem;">
                  <div class="icon">📈</div>
                  <div>
                    <h2>Actual Price vs. Fair Market Price (Out-of-Fold CV)</h2>
                    <p>จุดใต้เส้นประ (y = x) คือคอร์สที่ราคาจริงถูกกว่าราคาประเมินตลาด (Underpriced)</p>
                  </div>
                </div>
                """,
                    unsafe_allow_html=True,
                )

                fig_scatter = px.scatter(
                    scored_filtered,
                    x="fair_price",
                    y="price",
                    color="valuation_label",
                    category_orders={"valuation_label": ["Underpriced", "Fair", "Overpriced"]},
                    color_discrete_map={
                        "Underpriced": "#10B981",
                        "Fair": "#64748B",
                        "Overpriced": "#EF4444",
                    },
                    hover_name="course_name",
                    hover_data={
                        "institute_name": True,
                        "subject": True,
                        "total_hours": ":.1f",
                        "fair_price": ":,.0f",
                        "price": ":,.0f",
                        "mispricing_pct": ":+.1f",
                        "valuation_label": False,
                    },
                    labels={
                        "fair_price": "Fair Market Price (฿)",
                        "price": "Actual Price (฿)",
                        "valuation_label": "Valuation",
                        "mispricing_pct": "Mispricing (%)",
                    },
                )
                max_axis = float(
                    max(
                        scored_filtered["fair_price"].max(),
                        scored_filtered["price"].max(),
                    )
                ) * 1.05
                fig_scatter.add_shape(
                    type="line",
                    x0=0,
                    y0=0,
                    x1=max_axis,
                    y1=max_axis,
                    line=dict(color="#0F172A", width=1.5, dash="dash"),
                )
                fig_scatter.add_annotation(
                    x=max_axis * 0.72,
                    y=max_axis * 0.76,
                    text="Fair Value (y = x)",
                    showarrow=False,
                    bgcolor="rgba(255,255,255,0.88)",
                    bordercolor="#CBD5E1",
                    borderpad=3,
                    font=dict(size=11, color="#0F172A"),
                )
                fig_scatter.update_layout(
                    height=470,
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=1.02,
                        xanchor="right",
                        x=1.0,
                        title_text="",
                    ),
                    margin=dict(l=20, r=24, t=40, b=20),
                )
                st.plotly_chart(fig_scatter, width="stretch")

                # ── Top Underpriced & Overpriced Tables ───────────────────────
                col_u, col_o = st.columns(2)
                table_cols = [
                    "institute_name",
                    "course_name",
                    "subject",
                    "price",
                    "fair_price",
                    "mispricing_pct",
                    "url",
                ]
                col_cfg = {
                    "institute_name": "สถาบัน",
                    "course_name": "ชื่อคอร์ส",
                    "subject": "วิชา",
                    "price": st.column_config.NumberColumn("ราคาจริง", format="฿%,.0f"),
                    "fair_price": st.column_config.NumberColumn("Fair Price", format="฿%,.0f"),
                    "mispricing_pct": st.column_config.NumberColumn("ส่วนต่าง %", format="%+.1f%%"),
                    "url": st.column_config.LinkColumn("ลิงก์"),
                }

                with col_u:
                    st.markdown(
                        """
                    <div class="section-header">
                      <div class="icon" style="background:linear-gradient(135deg,#10B981,#059669);">💎</div>
                      <div>
                        <h2>Top 10 Underpriced Deals</h2>
                        <p>คอร์สที่คุ้มค่าเกินราคาตลาด (ราคาจริงต่ำกว่า Fair Price มากที่สุด)</p>
                      </div>
                    </div>
                    """,
                        unsafe_allow_html=True,
                    )
                    top_under = scored_filtered.sort_values("mispricing_pct", ascending=True).head(10)
                    st.dataframe(
                        top_under[table_cols],
                        width="stretch",
                        hide_index=True,
                        height=340,
                        column_config=col_cfg,
                    )

                with col_o:
                    st.markdown(
                        """
                    <div class="section-header">
                      <div class="icon" style="background:linear-gradient(135deg,#EF4444,#DC2626);">🔥</div>
                      <div>
                        <h2>Top 10 Premium / Overpriced</h2>
                        <p>คอร์สที่ตั้งราคาสูงกว่าค่าเฉลี่ยเชิงโครงสร้างของตลาดมากที่สุด</p>
                      </div>
                    </div>
                    """,
                        unsafe_allow_html=True,
                    )
                    top_over = scored_filtered.sort_values("mispricing_pct", ascending=False).head(10)
                    st.dataframe(
                        top_over[table_cols],
                        width="stretch",
                        hide_index=True,
                        height=340,
                        column_config=col_cfg,
                    )

        st.divider()

        # ── Feature Price Premiums Chart ──────────────────────────────────────
        st.markdown(
            """
        <div class="section-header">
          <div class="icon">🧬</div>
          <div>
            <h2>Market Pricing Drivers (Subject &amp; Institute Premiums)</h2>
            <p>ผลกระทบเชิงโครงสร้างต่อราคาคอร์ส (%) เมื่อควบคุมจำนวนชั่วโมงและปัจจัยอื่นคงที่</p>
          </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        drv = b.feature_effects_df[b.feature_effects_df["group"].isin(["Subject", "Institute"])].copy()
        drv["direction"] = np.where(drv["premium_pct"] >= 0, "Premium (+)", "Discount (-)")
        drv = drv.sort_values("premium_pct", ascending=True)
        drv["display_label"] = drv["group"] + ": " + drv["label"]

        fig_drv = px.bar(
            drv,
            x="premium_pct",
            y="display_label",
            color="direction",
            orientation="h",
            text_auto="+.1f",
            color_discrete_map={"Premium (+)": "#2563EB", "Discount (-)": "#F59E0B"},
            labels={"premium_pct": "Price Impact (%)", "display_label": ""},
        )
        fig_drv.update_layout(height=540, showlegend=True, margin=dict(l=16, r=16, t=24, b=16))
        st.plotly_chart(fig_drv, width="stretch")

        st.divider()

        # ── Interactive What-If Estimator ─────────────────────────────────────
        st.markdown(
            """
        <div class="section-header">
          <div class="icon" style="background:linear-gradient(135deg,#6366F1,#4F46E5);">🔮</div>
          <div>
            <h2>Interactive What-If Fair Price Estimator</h2>
            <p>จำลองคุณสมบัติคอร์สใหม่เพื่อประเมินราคายุติธรรมตามโครงสร้างตลาด</p>
          </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        w1, w2, w3 = st.columns(3)
        with w1:
            wi_subject = st.selectbox(
                "วิชา (Subject)",
                options=sorted(self.courses["subject"].dropna().unique()),
                key="tab5_wi_subject",
            )
            wi_institute = st.selectbox(
                "สถาบัน (Institute)",
                options=sorted(self.courses["institute_name"].dropna().unique()),
                key="tab5_wi_institute",
            )
        with w2:
            wi_type = st.selectbox(
                "ประเภทคอร์ส (Course Type)",
                options=sorted(self.courses["course_type"].dropna().unique()),
                key="tab5_wi_type",
            )
            wi_scope = st.selectbox(
                "ขอบเขต (Scope)",
                options=sorted(self.courses["course_scope"].dropna().unique()),
                key="tab5_wi_scope",
            )
        with w3:
            wi_hours = float(
                st.slider(
                    "จำนวนชั่วโมงรวม (Total Hours)",
                    min_value=4,
                    max_value=600,
                    value=60,
                    step=2,
                    key="tab5_wi_hours",
                )
            )
            wi_tutors = int(
                st.slider(
                    "จำนวนติวเตอร์ (Tutor Count)",
                    min_value=1,
                    max_value=7,
                    value=1,
                    step=1,
                    key="tab5_wi_tutors",
                )
            )

        pred = predict_single_course(
            b,
            total_hours=wi_hours,
            subject=wi_subject,
            institute_name=wi_institute,
            course_type=wi_type,
            course_scope=wi_scope,
            tutor_count=wi_tutors,
        )

        p1, p2, p3 = st.columns(3)
        p1.metric("🏷️ Estimated Fair Price", f"฿{pred['fair_price']:,.0f}")
        p2.metric("⏱️ Fair Price / Hour", f"฿{pred['fair_pph']:,.1f}/ชม.")
        p3.metric(
            "📊 80% Fair Market Range",
            f"฿{pred['ci_low']:,.0f} – ฿{pred['ci_high']:,.0f}",
        )
