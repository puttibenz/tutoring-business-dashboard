# 🎓 Tutoring Business Dashboard (Thailand)

แดชบอร์ดวิเคราะห์ตลาดคอร์สเรียนกวดวิชาในประเทศไทย รวบรวมข้อมูลจากสถาบันชั้นนำเพื่อวิเคราะห์ราคา ความคุ้มค่า และกลยุทธ์ทางการตลาดของติวเตอร์ชื่อดัง

## 🎯 วัตถุประสงค์
โปรเจกต์นี้พัฒนาขึ้นเพื่อรวบรวมข้อมูลคอร์สเรียนกวดวิชาในไทย (เช่น OnDemand, WE by the Brain, SmartMathPro เป็นต้น) มาประมวลผลและนำเสนอผ่าน Dashboard เพื่อให้ผู้ใช้งานสามารถเปรียบเทียบข้อมูลและเข้าใจภาพรวมของตลาดกวดวิชาได้อย่างรวดเร็ว

## ✨ ฟีเจอร์หลัก
Dashboard นี้ถูกแบ่งออกเป็น 4 ส่วนหลัก:
1.  **🔍 Course Finder:** ค้นหาคอร์สเรียนที่ต้องการ กรองตามรายวิชา สถาบัน และราคา
2.  **📊 Market Analysis:** วิเคราะห์ราคาเฉลี่ยต่อชั่วโมง (Price per Hour) ของแต่ละวิชาและสถาบัน
3.  **🧮 Bundle Calculator:** ระบบช่วยคำนวณราคาคอร์สเมื่อซื้อแบบรวมแพ็กเกจ
4.  **🧑‍🏫 Tutor Profile:** ดูประวัติและรายการคอร์สที่สอนโดยติวเตอร์แต่ละคน

## 📂 โครงสร้างโปรเจกต์
- `main.py`: ไฟล์หลักสำหรับรัน Streamlit Application
- `streamlit_app/`: รวบรวม Module ของ Dashboard แต่ละส่วน
- `src/`: Python scripts สำหรับการทำ Web Scraping (Selenium)
- `data/`: แหล่งเก็บข้อมูล CSV ทั้งไฟล์ดิบ (Raw) และไฟล์ที่ผ่านการคลีนแล้ว (Processed)
- `notebooks/`: ไฟล์สำหรับการวิเคราะห์ข้อมูลเบื้องต้น (EDA) และการ Clean ข้อมูล
- `pic/`: รูปภาพกราฟวิเคราะห์ที่ส่งออกจากการทำ EDA

## 🛠️ เทคโนโลยีที่ใช้
- **Frontend:** Streamlit
- **Data Scraping:** Selenium, Webdriver Manager
- **Data Analysis:** Pandas, NumPy
- **Visualization:** Plotly, Matplotlib, Seaborn

## 🚀 วิธีการติดตั้งและใช้งาน

1. **ติดตั้ง Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **การรัน Dashboard:**
   ```bash
   streamlit run main.py
   ```

3. **การดึงข้อมูลใหม่ (Scraping):**
   รัน script ในโฟลเดอร์ `src/` เช่น:
   ```bash
   python src/ondemand_scraper.py
   ```

## 💡 Insights จากการวิเคราะห์ (Key Findings)
จากการทำ EDA ในไฟล์ `notebooks/eda.ipynb` พบว่า:
- **Bulk Pricing:** คอร์สแพ็กเกจมีราคาต่อชั่วโมงที่ถูกกว่าคอร์สแยกบทอย่างเห็นได้ชัด
- **Subject Value:** วิชาภาษาอังกฤษและวิทยาศาสตร์เฉพาะทางมีมูลค่าต่อชั่วโมงสูงกว่าวิชาคณิตศาสตร์
- **Business Positioning:** แต่ละสถาบันมีจุดแข็งต่างกัน เช่น บางที่เน้นคอร์สย่อย บางที่เน้นคอร์สมัดรวม

---
*โปรเจกต์นี้พัฒนาขึ้นเพื่อการวิเคราะห์ข้อมูลและศึกษาตลาดเท่านั้น*
