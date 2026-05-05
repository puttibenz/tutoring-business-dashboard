import streamlit as st
import pandas as pd
import plotly.express as px


class CourseFinderTab:
    """Tab 1 — Course Finder & Budget Optimizer (มุมมองผู้เรียน)"""

    def __init__(self, courses_df: pd.DataFrame, tutor_map_df: pd.DataFrame):
        self.courses = courses_df
        self.tutor_map = tutor_map_df

    def render(self, filtered: pd.DataFrame, filtered_tutor_map: pd.DataFrame) -> None:
        st.markdown("""
        <div class="page-hero">
          <p class="eyebrow">Course Finder &amp; Budget Optimizer</p>
          <h1>🎓 ค้นหาคอร์สที่คุ้มค่าที่สุด</h1>
          <p class="subtitle">ค้นหาและเปรียบเทียบคอร์สเรียนที่ตรงใจในงบที่คุณต้องการ</p>
        </div>
        """, unsafe_allow_html=True)

        # ── Search Bar ──────────────────────────────────────────────────────────
        search_query = st.text_input(
            "🔍 ค้นหาชื่อคอร์ส (Real-time Filter)",
            placeholder="พิมพ์ชื่อคอร์สที่ต้องการ... เช่น ตะลุยโจทย์, ม.4, PAT1",
            key="tab1_search_query"
        )

        if search_query:
            filtered = filtered[filtered["course_name"].str.contains(search_query, case=False, na=False)]

        # ── Results Table ───────────────────────────────────────────────────────────
        st.markdown(f"""
        <div class="section-header">
          <div class="icon">📋</div>
          <div>
            <h2>ผลลัพธ์ <span class="count-badge">{len(filtered)} คอร์ส</span></h2>
            <p>คลิกหัวคอลัมน์เพื่อเรียงลำดับ — เช่น price_per_hour หรือ total_hours</p>
          </div>
        </div>
        """, unsafe_allow_html=True)

        display_cols = [
            "institute_name", "course_name", "tutor", "subject",
            "course_type", "total_hours", "price", "price_per_hour", "course_scope", "url"
        ]
        st.dataframe(
            filtered[display_cols].sort_values("price_per_hour"),
            use_container_width=True,
            height=450,
            column_config={
                "url": st.column_config.LinkColumn("URL", help="คลิกเพื่อไปยังหน้าคอร์ส"),
                "price": st.column_config.NumberColumn("ราคา (฿)", format="฿%d"),
                "price_per_hour": st.column_config.NumberColumn("฿/ชม.", format="%.1f"),
            }
        )

        # ── Export to CSV ───────────────────────────────────────────────────
        csv_data = filtered.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="📥 Export to CSV",
            data=csv_data,
            file_name="filtered_courses.csv",
            mime="text/csv",
        )

        # ── Tutor Comparison ─────────────────────────────────────────────────
        st.markdown("""
        <div class="section-header" style="margin-top:1.5rem;">
          <div class="icon">👩‍🏫</div>
          <div>
            <h2>เปรียบเทียบติวเตอร์</h2>
            <p>เลือกติวเตอร์ 2–3 คนเพื่อดูเปรียบเทียบราคาและประเภทคอร์ส</p>
          </div>
        </div>
        """, unsafe_allow_html=True)

        tutor_detail = self.tutor_map.merge(
            self.courses[[
                "institute_name", "course_name", "subject", "course_type",
                "total_hours", "price", "price_per_hour", "course_scope"
            ]],
            on=["institute_name", "course_name"],
            how="left",
        )

        all_tutors = sorted(tutor_detail["individual_tutor"].dropna().unique())
        sel_tutors = st.multiselect(
            "เลือกติวเตอร์เพื่อเปรียบเทียบ (2-3 คน)",
            options=all_tutors,
            default=[],
            key="tab1_sel_tutors",
        )

        if sel_tutors:
            comp = tutor_detail[tutor_detail["individual_tutor"].isin(sel_tutors)]

            col1, col2 = st.columns(2)

            with col1:
                st.markdown("""
                <div style="font-size:.8rem;font-weight:600;color:#475569;
                            text-transform:uppercase;letter-spacing:.06em;
                            margin-bottom:.5rem;">
                  ราคาเฉลี่ย (฿/ชม.) ของแต่ละติวเตอร์
                </div>""", unsafe_allow_html=True)
                avg_price = (
                    comp.groupby("individual_tutor")["price_per_hour"]
                    .mean()
                    .reset_index()
                    .rename(columns={"price_per_hour": "avg_price_per_hour"})
                )
                fig_avg = px.bar(
                    avg_price, x="individual_tutor", y="avg_price_per_hour",
                    color="individual_tutor", text_auto=".1f",
                    labels={
                        "individual_tutor": "ติวเตอร์",
                        "avg_price_per_hour": "฿/ชม. เฉลี่ย",
                    },
                )
                fig_avg.update_layout(showlegend=False)
                st.plotly_chart(fig_avg, use_container_width=True)

            with col2:
                st.markdown("""
                <div style="font-size:.8rem;font-weight:600;color:#475569;
                            text-transform:uppercase;letter-spacing:.06em;
                            margin-bottom:.5rem;">
                  ประเภทคอร์สของแต่ละติวเตอร์
                </div>""", unsafe_allow_html=True)
                type_counts = (
                    comp.groupby(["individual_tutor", "course_type"])
                    .size()
                    .reset_index(name="count")
                )
                fig_type = px.bar(
                    type_counts, x="individual_tutor", y="count",
                    color="course_type", barmode="group", text_auto=True,
                    labels={
                        "individual_tutor": "ติวเตอร์",
                        "count": "จำนวนคอร์ส",
                        "course_type": "ประเภท",
                    },
                )
                st.plotly_chart(fig_type, use_container_width=True)

            st.dataframe(
                comp[[
                    "individual_tutor", "institute_name", "course_name",
                    "subject", "course_type", "price", "price_per_hour", "course_scope"
                ]].sort_values("price_per_hour"),
                use_container_width=True,
            )
        else:
            st.info("เลือกติวเตอร์ 2-3 คนจากรายการด้านบนเพื่อเปรียบเทียบ")
