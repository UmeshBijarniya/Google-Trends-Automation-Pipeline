# Daily_scaled_ref_Exam.py

import os
import pandas as pd
import numpy as np
    

# =====================================================
# CONFIG
# =====================================================
BASE_DIR = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE"
PROCESSED_DIR = os.path.join(BASE_DIR, "Data", "Processed")
HISTORY_DIR = os.path.join(BASE_DIR, "Data", "History")
KEYWORDS_CSV = os.path.join(BASE_DIR, "Data", "Keywordslist.csv")

REF_EXAM = "UPSC Exam"      # Reference exam for scaling

GEOGRAPHIES = {"India": "IN"}
SEARCH_TYPES = {"youtube": "youtube"}

DAILY_FOLDER = "Daily_scaled_Weekly"
WEEKLY_FOLDER = "Weekly"

DAILY_OUT = "Daily_scaled_ref_Exam"
WEEKLY_OUT = "Weekly_scaled_ref_Exam"


# =====================================================
# HELPERS
# =====================================================
def normalize(x: str) -> str:
    return str(x).strip().lower().replace("_", " ").replace("-", " ")


def parse_dates(df, col="Date"):
    df[col] = pd.to_datetime(df[col], errors="coerce", dayfirst=True)
    return df.dropna(subset=[col]).sort_values(col).reset_index(drop=True)


def load_keywords_order():
    df = pd.read_csv(KEYWORDS_CSV, dtype=str)
    return df["Exam"].dropna().tolist()


def load_daily(geo, gprop):
    path = os.path.join(PROCESSED_DIR, DAILY_FOLDER, geo, gprop, "all_exams_daily_scaled_weekly.csv")
    print(f"📥 Daily → {path}")
    return parse_dates(pd.read_csv(path, on_bad_lines="skip"))


def load_weekly(geo, gprop):
    path = os.path.join(PROCESSED_DIR, WEEKLY_FOLDER, geo, gprop, "All_exams_weekly.csv")
    print(f"📥 Weekly → {path}")
    return parse_dates(pd.read_csv(path, on_bad_lines="skip"))


def fuzzy_match(columns, target):
    target_norm = normalize(target)

    # exact match
    for c in columns:
        if normalize(c) == target_norm:
            return c

    # partial match
    for c in columns:
        if target_norm in normalize(c):
            return c

    return None


# =====================================================
# ALIGN DAILY + WEEKLY RANGE
# =====================================================
def align_ranges(daily_df, weekly_df):

    min_date = max(daily_df["Date"].min(), weekly_df["Date"].min())
    max_date = min(daily_df["Date"].max(), weekly_df["Date"].max())

    daily_df = daily_df[(daily_df["Date"] >= min_date) & (daily_df["Date"] <= max_date)]
    weekly_df = weekly_df[(weekly_df["Date"] >= min_date) & (weekly_df["Date"] <= max_date)]

    return daily_df.reset_index(drop=True), weekly_df.reset_index(drop=True)


# =====================================================
# DAILY SCALING LOGIC
# =====================================================
def scale_daily_ref(daily_df, weekly_df, ref_exam):

    daily_df = daily_df.copy()
    weekly_df = weekly_df.copy()

    # numeric conversion
    for df in [daily_df, weekly_df]:
        for c in df.columns:
            if c != "Date":
                df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)

    # ---------------------------------------------------------
    # SAFE REFERENCE COLUMN CHECK
    # ---------------------------------------------------------
    ref_col = fuzzy_match(daily_df.columns, ref_exam)

    if ref_col is None:
        print("\n❌ Reference exam NOT FOUND in daily_df columns!")
        print("👉 Columns available:", list(daily_df.columns))
        print("👉 Reference exam searched:", ref_exam)
        print("⚠️ Scaling skipped.\n")
        return daily_df

    print(f"🎯 Reference column detected: {ref_col}")

    # Weekly sums from daily
    daily_weekly = (
        daily_df.set_index("Date")
        .resample("W-SUN")
        .sum()
        .reset_index()
    )

    # Merge daily-sum with weekly true values
    merged = pd.merge(
        daily_weekly,
        weekly_df,
        on="Date",
        how="left",
        suffixes=("_daily", "_weekly")
    )

    ref_daily = ref_col + "_daily"
    ref_weekly = ref_col + "_weekly"

    # scale factor = weekly_true / weekly_sum_of_daily
    merged["scale_factor"] = merged[ref_weekly] / merged[ref_daily].replace(0, np.nan)
    merged["scale_factor"] = merged["scale_factor"].replace([np.inf, -np.inf], np.nan)
    merged["scale_factor"] = merged["scale_factor"].ffill().bfill().fillna(1)
    merged["scale_factor"] = merged["scale_factor"].clip(0.2, 5)

    factor_map = dict(zip(merged["Date"], merged["scale_factor"]))

    # assign scale factor to daily rows
    daily_df["Week_Ending"] = daily_df["Date"] + pd.offsets.Week(weekday=6)
    daily_df["scale_factor"] = daily_df["Week_Ending"].map(factor_map).fillna(1)

    # SCALE ALL EXAMS EXCEPT THE REFERENCE EXAM
    for c in daily_df.columns:
        if c in ("Date", "Week_Ending", "scale_factor"):
            continue
        if c == ref_col:
            continue   # reference exam stays RAW
        daily_df[c] = daily_df[c] * daily_df["scale_factor"]
        daily_df[c] = daily_df[c].clip(0, 100)

    return daily_df.drop(columns=["Week_Ending", "scale_factor"])


# =====================================================
# SAVE + HISTORY
# =====================================================
def save_output(df, folder, geo, gprop, filename):

    df_out = df.copy()

    df_out["Date"] = pd.to_datetime(df_out["Date"], errors="coerce").apply(
        lambda x: x.strftime("%d-%m-%Y") if pd.notnull(x) else ""
    )

    out_dir = os.path.join(PROCESSED_DIR, folder, geo, gprop)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, filename)
    df_out.to_csv(path, index=False)
    print(f"✅ Saved → {path}")

    hist_dir = os.path.join(HISTORY_DIR, folder, geo, gprop)
    os.makedirs(hist_dir, exist_ok=True)
    hist_path = os.path.join(hist_dir, filename.replace(".csv", "_history.csv"))

    if os.path.exists(hist_path):
        hist_df = pd.read_csv(hist_path, parse_dates=["Date"], dayfirst=True)
    else:
        hist_df = pd.DataFrame(columns=df_out.columns)

    new_df = df_out.copy()
    new_df["Date"] = pd.to_datetime(new_df["Date"], dayfirst=True)
    hist_df["Date"] = pd.to_datetime(hist_df["Date"], dayfirst=True)

    add = new_df[~new_df["Date"].isin(hist_df["Date"])]

    if not add.empty:
        hist_df = pd.concat([hist_df, add])
        hist_df = hist_df.sort_values("Date").drop_duplicates("Date")

        hist_df["Date"] = pd.to_datetime(hist_df["Date"], errors="coerce").apply(
            lambda x: x.strftime("%d-%m-%Y") if pd.notnull(x) else ""
        )

        hist_df.to_csv(hist_path, index=False)
        print(f"🕓 History updated: {hist_path}")
    else:
        print("ℹ️ No new history rows")


# =====================================================
# MAIN
# =====================================================
def main():

    exam_order = load_keywords_order()

    for geo_name, geo in GEOGRAPHIES.items():
        for gprop in SEARCH_TYPES.values():

            print(f"\n🌍 Processing → {geo} | 🔍 {gprop}")

            daily_df = load_daily(geo, gprop)
            weekly_df = load_weekly(geo, gprop)

            # Align ranges
            daily_df, weekly_df = align_ranges(daily_df, weekly_df)

            # Scale
            scaled_daily = scale_daily_ref(daily_df, weekly_df, REF_EXAM)

            available = [c for c in scaled_daily.columns if c != "Date"]
            ordered = [c for c in exam_order if c in available]
            extras = [c for c in available if c not in ordered]
            final_cols = ["Date"] + ordered + extras

            scaled_daily = scaled_daily[final_cols]

            # Save daily
            daily_file = f"{geo}_{gprop}_daily_scaled_ref.csv"
            save_output(scaled_daily, DAILY_OUT, geo, gprop, daily_file)

            # ---------------------------------------------------------
            # CREATE WEEKLY 
            # ---------------------------------------------------------

            ref_col = fuzzy_match(scaled_daily.columns, REF_EXAM)
            orig_ref_col = fuzzy_match(weekly_df.columns, REF_EXAM)

            # Step 1: Make weekly from scaled daily (for NON-reference exams)
            weekly_scaled_from_daily = (
                scaled_daily.set_index("Date")[final_cols[1:]]
                .resample("W-SUN")
                .mean()                # weekly average from scaled daily
                .reset_index()
            )

            # Step 2: Start with original weekly 
            scaled_weekly = weekly_df.copy()

            # Step 3: Replace non-reference exam weekly with scaled versions
            for col in scaled_weekly.columns:
                if col == "Date":
                    continue
                if col == orig_ref_col:
                    continue  
                if col in weekly_scaled_from_daily.columns:
                    scaled_weekly[col] = weekly_scaled_from_daily[col]

            # Clip 0–100
            for c in scaled_weekly.columns:
                if c != "Date":
                    scaled_weekly[c] = scaled_weekly[c].clip(0, 100)

            # Save weekly
            weekly_file = f"{geo}_{gprop}_weekly_scaled_ref.csv"
            save_output(scaled_weekly, WEEKLY_OUT, geo, gprop, weekly_file)

    print("\n🎉 ALL DONE — Reference scaling successful!")


if __name__ == "__main__":
    main()
