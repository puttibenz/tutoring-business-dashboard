# 🎓 แดชบอร์ดวิเคราะห์ตลาดคอร์สกวดวิชาในประเทศไทย (Thailand Tutoring Market Intelligence)

> 🌐 **ภาษา**: [English Version (Primary)](README.md) | **ภาษาไทย**

แพลตฟอร์ม **Applied Math & Data Science** แบบครบวงจรสำหรับวิเคราะห์ตลาดคอร์สเรียนกวดวิชาในประเทศไทย รวบรวมข้อมูลจริง **439 คอร์ส** จาก **5 สถาบันชั้นนำ** (**59 ติวเตอร์**, **639 ความสัมพันธ์คอร์ส–ติวเตอร์**) ตั้งแต่ขั้นตอน Web Scraping (Selenium), Data Cleaning, การวิเคราะห์เชิงพรรณนา (EDA) ไปจนถึงการหาชุดคอร์สคุ้มค่าที่สุดด้วย **Integer Linear Programming (ILP)** และการประเมินราคายุติธรรมด้วย **Log-Linear Ridge Regression**

- **Live Dashboard (Streamlit Cloud)**: [`https://tutoring-business-dashboard-gtfhnsmpsef5usaalbsg5c.streamlit.app/`](https://tutoring-business-dashboard-gtfhnsmpsef5usaalbsg5c.streamlit.app/)

---

## ✨ ฟีเจอร์หลัก (5 แท็บ)

1. **🎓 Course Finder**: ค้นหาและกรองคอร์สจาก 439 คอร์สแบบ Real-time, Export เป็น CSV และเปรียบเทียบติวเตอร์รายบุคคล
2. **💼 Market Analysis**: วิเคราะห์ค่าเฉลี่ย/มัธยฐานราคาต่อชั่วโมง, Heatmap สถาบัน × วิชา, กลยุทธ์ Bulk Pricing และติดตาม **Key Man Risk**
3. **🧮 Bundle Optimizer (SciPy HiGHS MILP)**: ใช้คณิตศาสตร์ **Mixed-Integer Linear Programming** หาชุดคอร์สผสมที่คุ้มที่สุด รองรับ 2 โหมด:
   - **Minimize Cost**: หาชุดคอร์สราคาถูกสุดที่ครอบคลุมทุกวิชาที่เลือก (ประหยัด **7.4%** บนชุด 3 วิชาหลัก `฿3,770` vs `฿4,070`)
   - **Maximize Coverage & Hours**: เก็บจำนวนวิชาและชั่วโมงเรียนให้มากที่สุดภายใต้งบประมาณ (ได้ถึง **288.0 ชม.** ในงบ `฿9,770` เฉลี่ย `฿33.9/ชม.` ภายใต้งบ `฿10,000`)
   - รองรับเงื่อนไข **Full Course เท่านั้น** และ **สถาบันเดียวเท่านั้น**
4. **🧑‍🏫 Tutor Profile**: เจาะลึกประวัติติวเตอร์ 59 คน สัดส่วนประเภทคอร์ส และคอร์สคุ้มสุด 3 อันดับแรก
5. **🏷️ Price Valuation (5-Fold CV Ridge Regression)**: ประเมิน Fair Market Price แบบ Out-of-Fold (กัน data leakage) ด้วย Log-Linear RidgeCV + Duan Smearing:
   - **5-Fold CV $R^2$ (Log)**: `0.857` (THB Scale $R^2 = 0.885$) | **CV MAE**: `฿854` | **CV Median APE**: `14.4%`
   - **Bulk Discount Elasticity ($\hat{\beta}_{\text{hours}}$)**: `0.643` (เพิ่มชั่วโมง 1% → ราคาเพิ่มเพียง +0.64%)
   - ตรวจจับคอร์ส **Underpriced (120)** / **Fair (232)** / **Overpriced (87)** พร้อม **What-If Price Estimator**

---

## 💡 สรุป Insights สำคัญ (Key Business Findings)

| ประเด็นวิเคราะห์ | ตัวเลขที่พบจริง (439 คอร์ส, 5 สถาบัน) | ความหมายเชิงกลยุทธ์ |
|---|---|---|
| **Bulk Pricing** | คอร์ส $\ge 100$ ชม. ($n=97$) มีมัธยฐาน **35.5 บาท/ชม.** (**88.7%** ต่ำกว่า **50 บาท/ชม.**) เทียบกับแพ็กเกจเร่งรัด **312–541 บาท/ชม.** | ยิ่งชั่วโมงมาก ราคา/ชม. ยิ่งลดลงแบบ Sub-linear ($\hat{\beta}_{\text{hours}} = 0.643$) |
| **Subject Value (2.1×–2.4×)** | อังกฤษ **103.2**, เคมี **96.4**, ชีวะ **92.0**, ฟิสิกส์ **87.1 บาท/ชม.** เทียบกับคณิตศาสตร์ **43.0 บาท/ชม.** | คณิตศาสตร์เป็นตลาด Red Ocean แข่งขันสูง ส่วนอังกฤษและวิทย์เฉพาะทางตั้งราคาต่อชั่วโมงได้สูงกว่า ~2 เท่า+ |
| **Business Positioning** | **WE By The Brain** เน้นคอร์สเนื้อหาแยกส่วน **100%** ขณะที่ **SmartMathPro** เน้นคอร์สแพ็กเกจถึง **70.5%** | ความต่างเชิงโมเดลธุรกิจระหว่างคอร์สแก้จุดเฉพาะทาง vs. คอร์สมัดรวม |
| **Key Man Risk** | ติวเตอร์อันดับ 1 (`พี่ปั้น SmartMathPro`) ถือครองถึง **102 คอร์ส** (**23.2%** ของทั้งตลาด และ **79.1%** ของสถาบัน) | ความเสี่ยงสูงจากการพึ่งพา Star Tutor เพียงคนเดียว |

---

## 📸 ภาพตัวอย่าง Dashboard & กราฟ EDA

| ภาพรวม Dashboard (`Market Analysis`) | ILP Smart Bundle Optimizer |
| :---: | :---: |
| ![Dashboard Overview](pic/dashboard_overview.png) | ![ILP Optimizer](pic/dashboard_ilp_optimizer.png) |
| **ML Price Valuation (`Actual vs Fair Price`)** | **Bulk Pricing Curve (`EDA`)** |
| ![Price Valuation](pic/dashboard_price_valuation.png) | ![Bulk Pricing](pic/scatter_hours_price.png) |

ดูรายละเอียดสถาปัตยกรรม สมการคณิตศาสตร์ และกราฟ EDA ครบทั้ง 4 รูปได้ที่ [README.md](README.md)

---

## 🚀 การติดตั้ง การทดสอบ และการใช้งาน

```bash
# ติดตั้งสำหรับรัน Dashboard
pip install -r requirements.txt
streamlit run main.py

# ติดตั้งชุด Dev และรัน Automated Tests (pytest)
pip install -r requirements-dev.txt
pytest -v
```

---
*โปรเจกต์นี้พัฒนาขึ้นเพื่อการวิเคราะห์ข้อมูล การวิจัยดำเนินงาน (Operations Research) และการศึกษาตลาดกวดวิชา*
