# 📊 Google Trends Automation Pipeline

## ✅ Overview

This project automates **daily & weekly Google Trends data fetching**, merging, scaling, validating, and updating across:

- 🌍 Multiple Geographies  
- 🔍 Multiple Platforms (web, news, youtube, images)  
- 📌 Multiple Keywords / Exams  
- 📅 Daily & Weekly frequencies  

It provides:

- Incremental updates  
- Zero-filled missing dates  
- Consistent DD-MM-YYYY formats  
- Sunday-aligned weekly outputs  
- Reference-based scaling  
- Clean automated folder structure  

---

# 📁 Project Structure

```

📁 Scripts/
    📁 1_Fetch_daily/
        1.1_Fetch_Daily.py
        1.2_Fetch_Daily.py
        1.3_Fetch_Daily.py
        1.4_Fetch_Daily.py
        1.5_Fetch_Daily.py
        1.6_Fetch_Daily.py
        1.7_Fetch_Daily.py
        1.8_Fetch_Daily.py
        1.9_Fetch_Daily.py
        1.10_Fetch_Daily.py
        1.11_Fetch_Daily.py
        1.12_Fetch_Daily.py
        1.13_Fetch_Daily.py
        1.14_Fetch_Daily.py
        1.15_Fetch_Daily.py
        1.16_Fetch_Daily.py
        1.17_Fetch_Daily.py
        Merge_all_keywords_Daily.py

    📁 2_Fetch_Weekly/
        2.1_Fetch_Weekly.py
        2.2_Fetch_Weekly.py
        2.3_Fetch_Weekly.py
        2.4_Fetch_Weekly.py
        2.5_Fetch_Weekly.py
        2.6_Fetch_Weekly.py
        2.7_Fetch_Weekly.py
        2.8_Fetch_Weekly.py
        2.9_Fetch_Weekly.py
        2.10_Fetch_Weekly.py
        2.11_Fetch_Weekly.py
        2.12_Fetch_Weekly.py
        2.13_Fetch_Weekly.py
        2.14_Fetch_Weekly.py
        2.15_Fetch_Weekly.py
        2.16_Fetch_Weekly.py
        2.17_Fetch_Weekly.py
        Merge_all_keywords_Weekly.py

    3_Scale_daily_to_weekly.py
    4_Scaling_Reference_Exam.py
    5_Daily_Update.py

 Main.py

```

---

# ✅ Script Descriptions

### **📌 Main.py**
Runs the entire pipeline automatically:
- Daily fetch  
- Weekly fetch  
- Merging  
- Scaling  
- Updating history  

---

## **📁 1_Fetch_daily/**
Contains 17 chunked fetch scripts used because Google Trends restricts date ranges.

### ✔ Responsibilities:
- Fetch daily Trends  
- Maintain 5-year rolling history (In 60 days windows)

### `Merge_all_keywords_Daily.py`
Combines all daily batches into one merged dataset.

---

## **📁 2_Fetch_Weekly/**
Contains 17 weekly fetch scripts.

### ✔ Responsibilities:
- Fetch weekly data up to the **latest Sunday**  
- Save data by keyword, geo, and platform  

### `Merge_all_keywords_Weekly.py`
Merges all weekly fetches into master weekly datasets.

---

## **3_Scale_daily_to_weekly.py**
- Aggregates daily → weekly  
- Scales daily data to match weekly trends  

---

## **4_Scaling_Reference_Exam.py**
- Normalizes trend values using a **reference exam**  
- Helps compare multiple keyword trends fairly  

---

## **5_Daily_Update.py**
A fully automated updater that:
- Fetches new daily data  
- Updates history  
- Re-runs scaling  
- Saves final datasets  

---

# 🚀 Usage

## **1️⃣ Run Daily Fetch**
```
python Scripts/1_Fetch_daily/1.1_Fetch_Daily.py
```

## **2️⃣ Run Weekly Fetch**
```
python Scripts/2_Fetch_Weekly/2.1_Fetch_Weekly.py
```

## **3️⃣ Merge**
```
python Scripts/1_Fetch_daily/Merge_all_keywords_Daily.py
python Scripts/2_Fetch_Weekly/Merge_all_keywords_Weekly.py
```

## **4️⃣ Scaling**
```
python Scripts/3_Scale_daily_to_weekly.py
python Scripts/4_Scaling_Reference_Exam.py
```

## **5️⃣ Auto-Update**
```
python Scripts/5_Daily_Update.py
```

## **🔥 Run Complete Pipeline**
```
python Main.py
```

---

# ⭐ Key Features

- Multi-keyword, multi-geo, multi-platform  
- Zero-filled missing values  
- Sunday-ending weekly series  
- Accurate scaling models  
- Clean outputs ready for ML, dashboards, forecasting  

---

# 📦 Requirements

```
pip install pandas pytrends tqdm matplotlib numpy
```

---

# 🎯 Use Cases

- Trend forecasting  
- Exam demand prediction  
- ML time-series datasets  
- Dashboarding (Power BI / Tableau)  
- Competitive analytics  

---