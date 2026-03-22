# fetch_daily_data.py
# updated for serapi

import os
import time
import random
import pandas as pd
import serpapi
from datetime import datetime, timedelta
from pytrends.request import TrendReq
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import warnings
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", module="pytrends")

# --------------------------------
# CONFIG
# --------------------------------
CSV_PATH = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE\Data\Keywordslist.csv"

GEOGRAPHIES = {"India": "IN"}
SEARCH_TYPES = {"YouTube Search": "youtube"}

RAW_DIR = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE\Data\Raw\Daily"
HISTORY_DIR = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE\Data\History\Daily"

SERP_API_KEY = "f112317882bd3d6a9c0aa5b736c6ab2768db7f8d344603eb6e4e56dd1ca8c9c"

START_DATE = "2021-01-01"
WINDOW_DAYS = 269

RETRIES = 3
MAX_BACKOFF = 20
BASE_DELAY = (1, 3)

BATCH_SIZE = 2
BATCH_NUMBER = 1

MAX_THREADS = 10
MAX_RETRIES = 3

# pytrends = TrendReq(hl="en-US", tz=330)

# ---------------- UTILITIES ----------------
def safe_name(name: str):
    return "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in name).strip("_")


def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def generate_chunks(start_date, end_date, window_days):
    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")

    chunks = []
    cur = start
    while cur <= end:
        nxt = min(cur + timedelta(days=window_days - 1), end)
        chunks.append((cur.strftime("%Y-%m-%d"), nxt.strftime("%Y-%m-%d")))
        cur += timedelta(days=window_days)

    return chunks


# ---------------- BACKOFF ----------------
def backoff_sleep(attempt):
    delay = min(random.uniform(*BASE_DELAY) * (2 ** attempt), MAX_BACKOFF)
    print(f"🔁 Retry {attempt + 1}/{RETRIES} — sleeping {delay:.1f}s")
    time.sleep(delay)

# updated backoff fuction for serpapi
def backoff_sleep(attempt, exam_name="Unknown"):
    # We cap it at MAX_BACKOFF to prevent infinitely long waits
    delay = min(random.uniform(*BASE_DELAY) * (2 ** attempt), MAX_BACKOFF)
    print(f"\n[Thread-{exam_name}] 🔁 Retry {attempt + 1}/{MAX_RETRIES} — Sleeping {delay:.1f}s")
    
    time.sleep(delay)


# ---------------- FETCH ----------------
# serpapi fetch logic 

def fetch_chunk(keyword, col_name, exam_name, start, end, geo, gprop):
    timeframe = f"{start} {end}"
    
    # Setup paths
    raw_folder = os.path.join(RAW_DIR, exam_name, geo, gprop)
    os.makedirs(raw_folder, exist_ok=True)

    client = serpapi.Client(api_key=SERP_API_KEY)

    file_name = f"{exam_name.replace(' ', '_')}_{geo}_{gprop}_{start}_to_{end}.csv"
    raw_file = os.path.join(raw_folder, file_name)

    # Define parameters
    params = {
        "engine": "google_trends",
        "q": keyword,
        "geo": geo,
        "date": timeframe,
        "data_type": "TIMESERIES",
        "api_key": "f112317882bd3d6a9c0aa5b736c6ab2768db7f8d344603eb6e4e56dd1ca8c9c",
        "tz": "330",
        "gprop": gprop if gprop != "web" else ""
    }
    
    for attempt in range(MAX_RETRIES):
        try:
            # Change: Calling through the serpapi module
            # this is for old library of serpapi
            # search = serpapi.google_search.GoogleSearch(params)
            # results = search.get_dict()

            results = client.search(params)
            
            if "error" in results:
                raise ValueError(results["error"])

            interest_data = results.get("interest_over_time", {}).get("timeline_data", [])

            if interest_data:
                processed_rows = []
                for entry in interest_data:
                    # SerpApi returns a Unix timestamp string
                    dt = datetime.fromtimestamp(int(entry["timestamp"]))
                    
                    # Extract the value from the first item in the values list
                    val = entry["values"][0].get("extracted_value", 0)
                    
                    processed_rows.append({
                        "Date": dt.strftime("%d-%m-%Y"),
                        col_name: val
                    })

                df = pd.DataFrame(processed_rows)
                df.to_csv(raw_file, index=False)
                print(f"✅ Saved (SerpApi): {file_name}")
                return

            else:
                raise ValueError("No timeline data found in SerpApi response")

        except Exception as e:
            print(f"⚠️ Error fetching [{exam_name}] via SerpApi | attempt {attempt + 1}/{RETRIES}")
            print(f"   ↳ {type(e).__name__}: {e}")
            backoff_sleep(attempt, exam_name=exam_name)

    # ZERO fallback
    print(f"❌ All retries failed — writing ZERO file: {file_name}")
    dates = pd.date_range(start=start, end=end, freq="D").strftime("%d-%m-%Y")
    pd.DataFrame({"Date": dates, col_name: 0}).to_csv(raw_file, index=False)

#  serpapi fetching logic complete 

# ---------------- HISTORY ----------------
def update_history(exam_name, geo, gprop):
    raw_folder = os.path.join(RAW_DIR, exam_name, geo, gprop)
    hist_folder = os.path.join(HISTORY_DIR, exam_name, geo, gprop)
    ensure_dir(hist_folder)

    raw_files = [f for f in os.listdir(raw_folder) if f.endswith(".csv")]
    if not raw_files:
        return
    
    raw_files.sort()
    latest = raw_files[-1]


    for f in os.listdir(hist_folder):
        if f.split("_")[-3] == latest.split("_")[-3]:
            os.remove(os.path.join(hist_folder, f))

    pd.read_csv(os.path.join(raw_folder, latest)).to_csv(
        os.path.join(hist_folder, latest), index=False
    )

    print(f"📚 History updated: {latest}")

# ---------------- MAIN ----------------
# 

# updated main funciton for serpapi 

def main():
    kw = pd.read_csv(CSV_PATH, on_bad_lines="skip")


    start = (BATCH_NUMBER - 1) * BATCH_SIZE
    end = start + BATCH_SIZE
    
    batch = kw.iloc[start : end]

    today = datetime.today().strftime("%Y-%m-%d")
    print(f"\n=== 🚀 Running SerpApi Threaded Batch #{BATCH_NUMBER} ({len(batch)} Exams) ===")

    # We collect all chunks that NEED fetching across all geos and search types
    tasks = []

    for geo_name, geo_code in GEOGRAPHIES.items():
        for label, gprop in SEARCH_TYPES.items():
            
            for _, row in batch.iterrows():
                exam = row["Name"].strip()
                keyword = row["Google_Trends_keyword"].strip()
                
                # Check History to skip existing files
                hist_folder = os.path.join(HISTORY_DIR, exam, geo_code, gprop)
                ensure_dir(hist_folder)
                history_files = set(os.listdir(hist_folder))

                chunks = generate_chunks(START_DATE, today, WINDOW_DAYS)

                # identifying the last window to refresh data
                last_chunk = chunks[-1] if chunks else None

                for s, e in chunks:
                    fname = f"{safe_name(exam)}_{geo_code}_{gprop}_{s}_to_{e}.csv"

                    # fetch if files is missing or is last window
                    is_last_window = (s, e) == last_chunk

                    # if fname not in history_files or is_last_window:
                    #     # Add to the queue: (keyword, col_name, exam_name, start, end, geo, gprop)
                    #     tasks.append((keyword, exam, exam, s, e, geo_code, gprop))

                    if fname not in history_files or is_last_window:
                        if is_last_window and fname in history_files:
                            print(f"🔄 Refreshing last window for: {fname}")
                        tasks.append((keyword, exam, exam, s, e, geo_code, gprop))
                    else:
                        # skip of it's an olk chunk 
                        pass

    if not tasks:
        print("📊 All chunks already exist in history. Nothing to fetch!")
        return

    print(f"📦 Total chunks to fetch: {len(tasks)}")

    # 4. Execute Fetching with ThreadPoolExecutor
    results_count = 0
    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        # Submit all tasks
        future_to_chunk = {
            executor.submit(fetch_chunk, *task): task for task in tasks
        }

        # Monitor progress with tqdm
        for future in tqdm(as_completed(future_to_chunk), total=len(future_to_chunk), desc="Fetching Chunks", unit="chunk"):
            task_details = future_to_chunk[future]
            exam_name, geo, gprop = task_details[2], task_details[5], task_details[6]
            
            try:
                future.result()
                results_count += 1
            except Exception as e:
                print(f"\n❌ Failed task for {exam_name} ({geo}): {e}")

    # 5. Post-Processing: Update History
    # Since threads handle fetching, we run update_history once per exam/geo/gprop at the end
    print("\n📚 Updating History Folders...")
    for geo_name, geo_code in GEOGRAPHIES.items():
        for label, gprop in SEARCH_TYPES.items():
            for _, row in batch.iterrows():
                update_history(row["Name"].strip(), geo_code, gprop)

    print(f"\n🎉 All Done! {results_count} chunks processed successfully.\n")

if __name__ == "__main__":
    main()
