# weekly_merge_all.py
import os
import pandas as pd

# ==========================================
# CONFIG
# ==========================================
HISTORY_ROOT = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE\Data\History\Weekly"
PROCESSED_ROOT = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE\Data\Processed\Weekly"

GEOGRAPHIES = {"India": "IN"}
SEARCH_TYPES = {"youtube": "youtube"}

# ==========================================
# HELPERS
# ==========================================
def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)

# ==========================================
# LOAD + MERGE WEEKLY FILES 
# ==========================================
def load_all_history(geo_code: str, gprop: str):

    exam_dfs = []

    for exam in os.listdir(HISTORY_ROOT):
        exam_dir = os.path.join(HISTORY_ROOT, exam)
        if not os.path.isdir(exam_dir):
            continue

        target_dir = os.path.join(exam_dir, geo_code, gprop)
        if not os.path.isdir(target_dir):
            continue

        # Expect exactly ONE weekly CSV
        files = [f for f in os.listdir(target_dir) if f.lower().endswith(".csv")]
        if not files:
            continue

        path = os.path.join(target_dir, files[0])

        try:
            df = pd.read_csv(path)
        except Exception as e:
            print(f"⚠️ Could not read {path}: {e}")
            continue

        if df.empty or "Date" not in df.columns:
            continue

        value_cols = [c for c in df.columns if c != "Date"]
        if not value_cols:
            continue

        # Keep Date + value
        df = df[["Date", value_cols[0]]].copy()
        df.rename(columns={value_cols[0]: exam}, inplace=True)

        exam_dfs.append(df)

    if not exam_dfs:
        return None

    # PURE OUTER MERGE
    merged = exam_dfs[0]
    for df in exam_dfs[1:]:
        merged = pd.merge(merged, df, on="Date", how="outer")

    return merged

# ==========================================
# MAIN MERGE
# ==========================================
def merge_weekly(geo_code: str, gprop: str):

    print(f"\n🔄 Weekly merge for {geo_code}/{gprop}")

    final = load_all_history(geo_code, gprop)

    if final is None:
        print("❌ NO WEEKLY DATA FOUND")
        return

    # 🔧 FIX DATE ORDER (THIS IS THE KEY FIX)
    final["Date"] = pd.to_datetime(
        final["Date"],
        dayfirst=True,
        errors="coerce"
    )

    final = final.dropna(subset=["Date"])
    final = final.sort_values("Date")

    # Convert back to original format
    final["Date"] = final["Date"].apply(
    lambda d: d.strftime("%d-%m-%Y") if pd.notna(d) else None
    )


    # Drop exams with no data ever
    final = final.dropna(axis=1, how="all")

    # Save
    out_dir = os.path.join(PROCESSED_ROOT, geo_code, gprop)
    ensure_dir(out_dir)

    out_file = os.path.join(out_dir, "All_exams_weekly.csv")
    final.to_csv(out_file, index=False)

    print(f"✅ Saved → {out_file}")
    print(f"📅 Date range: {final['Date'].iloc[0]} → {final['Date'].iloc[-1]}")
    print(f"📊 Rows: {len(final)} | Exams: {len(final.columns) - 1}")

# ==========================================
# RUNNER
# ==========================================
def main():

    print("\n=== 🚀 WEEKLY MERGE STARTED ===\n")

    for geo_code in GEOGRAPHIES.values():
        for gprop in SEARCH_TYPES.values():
            merge_weekly(geo_code, gprop)

    print("\n🎉 DONE — Weekly merge complete!\n")

if __name__ == "__main__":
    main()
