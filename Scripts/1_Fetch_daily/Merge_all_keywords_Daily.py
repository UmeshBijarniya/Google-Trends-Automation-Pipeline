import os
import pandas as pd

# =====================================================
# CONFIG
# =====================================================
HISTORY_ROOT = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE\Data\History\Daily"
PROCESSED_ROOT = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE\Data\Processed\Daily"

GEOGRAPHIES = {"India": "IN"}
SEARCH_TYPES = {"youtube": "youtube"}


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


# =====================================================
# 1️⃣ LOAD FULL HISTORY
# =====================================================
def load_full_history(geo_code, gprop):

    exam_dfs = []

    for exam in os.listdir(HISTORY_ROOT):

        exam_folder = os.path.join(HISTORY_ROOT, exam, geo_code, gprop)
        if not os.path.exists(exam_folder):
            continue

        files = sorted(f for f in os.listdir(exam_folder) if f.endswith(".csv"))
        dfs = []

        for file in files:
            file_path = os.path.join(exam_folder, file)
            df = pd.read_csv(file_path)

            if "Date" not in df.columns:
                continue
            
            # ‼️🛠️ CHANGE 1: Flexible Date Parsing
            # Remove strict format="%d-%m-%Y". dayfirst=True handles DD-MM-YYYY and YYYY-MM-DD well.

            # df["Date"] = pd.to_datetime(df["Date"], format="%d-%m-%Y", errors="coerce")
            df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
            df = df.dropna(subset=["Date"])

            value_cols = [c for c in df.columns if c.lower() != "date"]
            if not value_cols:
                continue

            # Rename value column to exam name
            df = df.rename(columns={value_cols[0]: exam})

            # ‼️🛠️ CHANGE 2: Keep only Date + exam column
            dfs.append(df[["Date", exam]])
            # dfs.append(df)

        if dfs:
            merged_exam = (
                pd.concat(dfs, ignore_index=True)
                .sort_values("Date")
                .drop_duplicates("Date", keep="last")
            )
            exam_dfs.append(merged_exam)

    if not exam_dfs:
        return None

    return exam_dfs


# =====================================================
# 2️⃣ MERGE ALL EXAMS 
# =====================================================
def merge_exam_dfs(exam_dfs):

    merged = exam_dfs[0].copy()

    for df in exam_dfs[1:]:
        merged = pd.merge(merged, df, on="Date", how="outer")

    return merged.sort_values("Date").reset_index(drop=True)


# =====================================================
# 3️⃣ MAIN MERGE 
# =====================================================
def merge_all_history(geo_code, gprop):

    print(f"\n🔄 Full merge for {geo_code}/{gprop}")

    exam_dfs = load_full_history(geo_code, gprop)
    if exam_dfs is None:
        print("⏭️ No history data found")
        return

    final = merge_exam_dfs(exam_dfs)

    # Clean & format Date
    final["Date"] = pd.to_datetime(final["Date"], errors="coerce")
    final = final.dropna(subset=["Date"])

    # ‼️updated
    # Standardize to DD-MM-YYYY for the final output file
    final["Date"] = final["Date"].dt.strftime("%d-%m-%Y")
    
    
    # ‼️removed

    # final["Date"] = final["Date"].apply(
    #     lambda d: d.strftime("%d-%m-%Y")
    # )

    # OPTIONAL: remove exams with zero data ever
    final = final.dropna(axis=1, how="all")

    # Save
    out_dir = os.path.join(PROCESSED_ROOT, geo_code, gprop)
    ensure_dir(out_dir)

    out_path = os.path.join(out_dir, "All_exams_daily.csv")
    final.to_csv(out_path, index=False)

    print(f"✅ Saved → {out_path}")
    print(f"📅 Date range: {final['Date'].iloc[0]} → {final['Date'].iloc[-1]}")
    print(f"📊 Rows: {len(final)} | Exams: {len(final.columns) - 1}")


# =====================================================
# 4️⃣ RUNNER
# =====================================================
def main():

    print("\n=== 🚀 FULL DAILY MERGE STARTED ===")

    for geo_code in GEOGRAPHIES.values():
        for gprop in SEARCH_TYPES.values():
            merge_all_history(geo_code, gprop)

    print("\n🎉 DONE — Full merge complete!\n")


if __name__ == "__main__":
    main()
