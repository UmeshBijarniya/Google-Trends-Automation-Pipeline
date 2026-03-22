import os
import numpy as np
import pandas as pd
from tqdm import tqdm

# =====================================================
# CONFIG
# =====================================================
BASE_DIR = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE"

RAW_DAILY_ROOT = os.path.join(BASE_DIR, "Data", "History", "Daily")
WEEKLY_ROOT = os.path.join(BASE_DIR, "Data", "Processed", "Weekly")

HISTORY_OUT_ROOT = os.path.join(BASE_DIR, "Data", "History", "Daily_scaled_Weekly")
PROCESSED_OUT_ROOT = os.path.join(BASE_DIR, "Data", "Processed", "Daily_scaled_Weekly")

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)

def safe(name):
    return "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in name)


# =====================================================
# SCALING FUNCTION
# =====================================================
def scale_single_chunk_to_weekly(chunk_df, weekly_df, exam_name):

    df = chunk_df.copy()

    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
    df = df.dropna(subset=["Date"]).sort_values("Date")

    col = exam_name

    max_val = df[col].max()
    if max_val <= 0:
        df[col] = 0
    else:
        df[col] = (df[col] / max_val) * 100

    weekly = weekly_df.copy()
    weekly["Week"] = pd.to_datetime(weekly["Week"], errors="coerce")
    weekly = weekly.dropna(subset=["Week"]).sort_values("Week")
    weekly = weekly.set_index("Week")

    # 🚀 FIX: Remove daily before weekly starts
    first_week_date = weekly.index.min()
    df = df[df["Date"] >= first_week_date]
    if df.empty:
        return df.drop(columns=["Week"], errors="ignore")

    def map_prev_week(d):
        valid = weekly.index[weekly.index <= d]
        if len(valid) > 0:
            return valid.max()
        return weekly.index.min()

    df["Week"] = df["Date"].apply(map_prev_week)

    scaled_vals = []

    for week_val, group in df.groupby("Week"):

        if week_val not in weekly.index:
            scaled_vals.extend(group[col].values)
            continue

        weekly_point = weekly.loc[week_val, col]

        if weekly_point <= 0:
            scaled_vals.extend(group[col].values)
            continue

        daily_mean = group[col].mean()

        if daily_mean <= 0:
            scaled_vals.extend(group[col].values)
            continue

        factor = weekly_point / daily_mean
        factor = max(min(factor, 2.0), 0.5)

        scaled_vals.extend(group[col].values * factor)

    if len(scaled_vals) != len(df):
        raise ValueError("Scaling mismatch length error")

    df[col] = scaled_vals
    df[col] = df[col].clip(0, 100)

    df["Date"] = df["Date"].dt.strftime("%d-%m-%Y")

    return df.drop(columns=["Week"])


# =====================================================
# PROCESS ALL EXAMS 
# =====================================================
def main():
    GEOS = ["IN"]
    SEARCHES = ["youtube"]

    for geo in GEOS:
        for gprop in SEARCHES:

            print("\n=====================================")
            print(f"🌍 GEO: {geo} | 🔍 SEARCH: {gprop}")
            print("=====================================")

            all_exam_dfs = []
            all_exam_names = []

            for exam_name in os.listdir(RAW_DAILY_ROOT):

                raw_exam_path = os.path.join(RAW_DAILY_ROOT, exam_name, geo, gprop)
                if not os.path.exists(raw_exam_path):
                    continue

                weekly_file = os.path.join(
                    WEEKLY_ROOT, geo, gprop, "All_exams_weekly.csv"
                )
                if not os.path.exists(weekly_file):
                    print(f"❌ Weekly missing for: {exam_name} ({geo}/{gprop})")
                    continue

                weekly_df = pd.read_csv(weekly_file)
                weekly_df["Week"] = pd.to_datetime(weekly_df["Date"], dayfirst=True)
                weekly_df = weekly_df.drop(columns=["Date"], errors="ignore")

                scaled_chunks = []
                files = sorted([f for f in os.listdir(raw_exam_path) if f.endswith(".csv")])

                for f in tqdm(files, desc=f"{exam_name} {geo}-{gprop}", unit="chunk"):
                    df = pd.read_csv(os.path.join(raw_exam_path, f))

                    date_cols = [c for c in df.columns if c.lower() in ["date", "day"]]
                    if not date_cols:
                        continue
                    df.rename(columns={date_cols[0]: "Date"}, inplace=True)

                    if exam_name not in df.columns:
                        others = [c for c in df.columns if c != "Date"]
                        if len(others) == 1:
                            df.rename(columns={others[0]: exam_name}, inplace=True)
                        else:
                            continue

                    scaled = scale_single_chunk_to_weekly(df, weekly_df, exam_name)
                    if scaled is not None and not scaled.empty:
                        scaled_chunks.append(scaled)

                if not scaled_chunks:
                    continue

                final = (
                    pd.concat(scaled_chunks)
                    .sort_values("Date")
                    .drop_duplicates("Date", keep="last")
                )

                final["Date"] = pd.to_datetime(final["Date"], format="%d-%m-%Y")

                all_exam_dfs.append(final)
                all_exam_names.append(exam_name)

            if not all_exam_dfs:
                print(f"⚠️ No exams processed for {geo}-{gprop}")
                continue

            merged = all_exam_dfs[0]
            for df in all_exam_dfs[1:]:
                merged = pd.merge(merged, df, on="Date", how="outer")

            merged = merged.sort_values("Date")

            full_range = pd.date_range(merged["Date"].min(), merged["Date"].max(), freq="D")
            merged = merged.set_index("Date").reindex(full_range).fillna(0)

            merged.index = merged.index.strftime("%d-%m-%Y")
            merged = merged.reset_index().rename(columns={"index": "Date"})

            hist_folder = os.path.join(HISTORY_OUT_ROOT, geo, gprop)
            proc_folder = os.path.join(PROCESSED_OUT_ROOT, geo, gprop)

            ensure_dir(hist_folder)
            ensure_dir(proc_folder)

            hist_path = os.path.join(hist_folder, "all_exams_daily_scaled_weekly_history.csv")
            proc_path = os.path.join(proc_folder, "all_exams_daily_scaled_weekly.csv")

            merged.to_csv(hist_path, index=False)
            merged.to_csv(proc_path, index=False)

            print(f"📘 Saved HISTORY → {hist_path}")
            print(f"📦 Saved PROCESSED → {proc_path}")

    print("\n🎯 Merged successfully!")


if __name__ == "__main__":
    main()
