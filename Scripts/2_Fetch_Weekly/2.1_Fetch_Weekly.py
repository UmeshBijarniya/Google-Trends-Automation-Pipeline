# weekly_batch_fetch.py

from asyncio import tasks
import os
import time
import random
import pandas as pd
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import serpapi
from tqdm import tqdm
import warnings

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", module="pytrends")

# ================= CONFIG =================
CSV_PATH = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE\Data\Keywordslist.csv"

GEOGRAPHIES = {"India": "IN"}
SEARCH_TYPES = {"YouTube Search": "youtube"}

RAW_DIR = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE\Data\Raw\Weekly"
HISTORY_DIR = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE\Data\History\Weekly"

SERP_API_KEY = "f112317882bd3d6a9c0aa5b736c6ab2768db7f8d344603eb6e4e56dd1ca8c9c6"
MAX_THREADS = 10

START_DATE = "2021-01-01"
CHUNK_YEARS = 5

BATCH_SIZE = 2
BATCH_NUMBER = 1

# ‼️removed the cooldown for 45 seconds

# adding the max_threads for parellel execution 
MAX_THREADS = 10

RETRIES = 3
# changed base delay from (4,9) to (1,3)
BASE_DELAY = (1, 3)
MAX_BACKOFF = 20

# pytrends = TrendReq(hl="en-US", tz=330)

WEEKLY_MIN = datetime.strptime("03-01-2021", "%d-%m-%Y")

# ================= UTILITIES =================
def ensure(path):
    os.makedirs(path, exist_ok=True)

def safe_name(s):
    return str(s).strip().replace(" ", "_").replace("-", "_")

def last_sunday(d):
    return d if d.weekday() == 6 else d - timedelta(days=(d.weekday() + 1) % 7) + timedelta(days=6)

def generate_chunks(start_date, end_date, years):
    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")
    chunks = []
    cur = start
    while cur <= end:
        nxt = min(cur + timedelta(days=365 * years - 1), end)
        chunks.append((cur.strftime("%Y-%m-%d"), nxt.strftime("%Y-%m-%d")))
        cur = nxt + timedelta(days=1)
    return chunks

def backoff_sleep(attempt: int):
    delay = min(random.uniform(*BASE_DELAY) * (2 ** attempt), MAX_BACKOFF)
    print(f"🔁 Retry {attempt + 1}/{RETRIES} — sleeping {delay:.1f}s")
    time.sleep(delay)

# ================= HISTORY CHECK =================
def history_is_latest(history_folder, expected_end):
    if not os.path.exists(history_folder):
        return False

    files = [f for f in os.listdir(history_folder) if f.endswith(".csv")]
    if not files:
        return False

    df = pd.read_csv(os.path.join(history_folder, files[0]))
    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")

    if df.empty:
        return False

    return df["Date"].max() >= expected_end

# ================= FETCH WEEKLY =================

# ‼️this fetch chunk funciton conntains the fetching logic and parsing the json data, changing it into dataframe
def fetch_chunk(keyword, col_name, exam, start, end, geo, gprop):

    folder = os.path.join(RAW_DIR, exam, geo, gprop)
    ensure(folder)

    fname = f"{safe_name(exam)}_{start}_to_{end}.csv"
    raw_file = os.path.join(folder, fname)

    data = None

    # for f in os.listdir(folder):
    #     if f != fname:
    #         os.remove(os.path.join(folder, f))
    if os.path.exists(raw_file):
        os.remove(raw_file)
    
    

    client = serpapi.Client(api_key=SERP_API_KEY)

    params = {
        "engine": "google_trends",
        "q": keyword,
        "geo": geo,
        "date": F"{start} {end}",
        "data_type": "TIMESERIES",
        "tz": "330",
        "gprop": gprop if gprop != "web" else ""
    }

    data = client.search(params)

    # ‼️Fetching and paarsing the json response
    try:
        results = client.search(params)
        # extract timeline list
        # checking for API response first
        if "error" in results:
            print(f"❌ API returned Error for {exam}: {results['error']}")
            data = None
        else:
            timeline = results.get("interest_over_time", {}).get("timeline_data", [])

            if not timeline:
                data = None
            else:
                parsed_data = []
                for item in timeline:
                    # safe TIMESAMP conversion
                    raw_ts = item.get("timestamp")
                    if isinstance(raw_ts,str):
                        ts = int(raw_ts)
                    else:
                        ts = raw_ts # ‼️already an int

                    dt = datetime.fromtimestamp(ts)

                    #  safe value extraction
                    vals = item.get("values",[])
                    if vals:
                        first_val = vals[0]

                        # Get 'extracted_value' safely. Default to 0 if missing.
                        # This returns an INT (e.g., 75). Do NOT use [0] after this.
                        trend_value = first_val.get("extracted_value", 0)
                    else:
                        trend_value = 0

                    parsed_data.append({
                        "Date": dt,
                        col_name: trend_value
                    })
                data = pd.DataFrame(parsed_data)
    
    except Exception as e:
        print(f"❌ API Error parsing {exam}:{e}")
        data = None

    # Processing the data 
    if data is None or data.empty:

        # ‼️add zerofill logic 
        # ‼️create a dummy DF if it fails

        df = pd.DataFrame({
            "Date":pd.date_range(start,end,freq="W-SUN"),col_name: 0
        })
    else:
        # ‼️removing the ispartial

        # if "isPartial" in data.columns:
        #     data = data.drop(columns=["isPartial"])
        # df = data.reset_index()[["date", keyword]]
        # df.columns = ["Date", col_name]
        # df = df.set_index("Date").resample("W-SUN")[col_name].max().reset_index()
        df = data.copy()

        # ensure Date = datetime
        df["Date"] = pd.to_datetime(df["Date"])
        df = df.set_index("Date").resample("W-SUN")[col_name].max().reset_index()

    # final formatting same code
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date"])
    df = df[df["Date"] >= WEEKLY_MIN]
    df["Date"] = df["Date"].apply(lambda x: x.strftime("%d-%m-%Y"))
    df[col_name] = df[col_name].fillna(0)




    # if data is None or data.empty:
    #     df = pd.DataFrame({
    #         "Date": pd.date_range(start=start, end=end, freq="W-SUN"),
    #         col_name: 0
    #     })
    # else:
    #     if "isPartial" in data.columns:
    #         data = data.drop(columns=["isPartial"])
    #     df = data.reset_index()[["date", keyword]]
    #     df.columns = ["Date", col_name]
    #     df = df.set_index("Date").resample("W-SUN")[col_name].max().reset_index()

    # df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    # df = df.dropna(subset=["Date"])
    # df = df[df["Date"] >= WEEKLY_MIN]
    # df["Date"] = df["Date"].apply(lambda x: x.strftime("%d-%m-%Y"))
    # df[col_name] = df[col_name].fillna(0)

    df.to_csv(raw_file, index=False)
    return raw_file, exam, geo, gprop

# ================= UPDATE HISTORY =================
def update_history(raw_file, exam, geo, gprop):
    hist_folder = os.path.join(HISTORY_DIR, exam, geo, gprop)
    ensure(hist_folder)

    fname = os.path.basename(raw_file)
    hist_file = os.path.join(hist_folder, fname)

    for f in os.listdir(hist_folder):
        if f != fname:
            os.remove(os.path.join(hist_folder, f))

    pd.read_csv(raw_file).to_csv(hist_file, index=False)
    print(f"📘 HISTORY saved: {hist_file}")

# ================= MAIN =================
#  updated: 24-12-2025
# ‼️main funciton includes parallel execution logic 

def main():
    kw = pd.read_csv(CSV_PATH, on_bad_lines="skip")
    total = len(kw)

    start_idx = (BATCH_NUMBER - 1) * BATCH_SIZE
    end_idx = min(start_idx + BATCH_SIZE, total)
    batch = kw.iloc[start_idx:end_idx]

    today = last_sunday(datetime.today())
    tasks = []

    print(f"\n=== WEEKLY Batch #{BATCH_NUMBER} ({start_idx+1}-{end_idx}) ===\n")


    for geo_name, geo_code in GEOGRAPHIES.items():
        for search_name, gprop in SEARCH_TYPES.items():
            for _, row in batch.iterrows():

                # ‼️removed the cooldown logic

                exam = row["Name"].strip()
                keyword = row["Google_Trends_keyword"].strip()
                col = exam

                history_folder = os.path.join(HISTORY_DIR, exam, geo_code, gprop)

                if history_is_latest(history_folder, today):
                    print(f"⏭️ Skipped (history up-to-date): {exam}")
                    continue

                print(f"\n▶ Fetching {exam}")

                chunks = generate_chunks(START_DATE, today.strftime("%Y-%m-%d"), CHUNK_YEARS)

                for s,e in chunks:
                    tasks.append((keyword, exam, exam, s, e, geo_code, gprop))

    # 2. EXECUTION PHASE (Parallel)
    # concept of parallel execution using ThreadPoolExecutor

    if tasks:
                print(f"🚀 Starting {len(tasks)} fetches with {MAX_THREADS} threads...")
                with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
                    # submit all tasks to the executor at once
                    futures = [executor.submit(fetch_chunk, *t) for t in tasks]

                    # process as they finish
                    for future in tqdm(as_completed(futures), total=len(futures)):
                        try:
                            # retrieving the return values from fetch chunk
                            raw_file, exam_name, geo, gprop = future.result()

                            # update history after finishing one thread
                            update_history(raw_file, exam_name, geo, gprop)
                        except Exception as e:
                            print(f"⚠️ Thread Error: {e}")

    print((f"\n✅ WEEKLY BATCH #{BATCH_NUMBER} COMPLETED\n"))

# updated main function - 23-12-2025

# def main():
#     kw_df = pd.read_csv(CSV_PATH).dropna(subset=["Name"])
#     start_idx = (BATCH_NUMBER - 1) * BATCH_SIZE
#     batch = kw_df.iloc[start_idx : start_idx + BATCH_SIZE]

#     # today = last_sunday(datetime.today()) # Use your existing logic here
#     today = datetime.today() 

#     print(f"\n=== 🚀 SERPAPI WEEKLY Batch #{BATCH_NUMBER} ===\n")

#     tasks = []

#     # 1. TASK COLLECTION PHASE
#     for geo_name, geo_code in GEOGRAPHIES.items():
#         for label, gprop in SEARCH_TYPES.items():
#             for _, row in batch.iterrows():
#                 exam_name = row["Name"].strip()
#                 keyword = row["Google_Trends_keyword"].strip()
                
#                 # --- FIX 1: Define history_files here ---
#                 hist_folder = os.path.join(HISTORY_DIR, exam_name, geo_code, gprop)
#                 ensure(hist_folder)
#                 # Create a set of existing filenames to check against
#                 history_files = set(os.listdir(hist_folder)) 

#                 chunks = generate_chunks(START_DATE, today.strftime("%Y-%m-%d"), CHUNK_YEARS)
                
#                 # --- FIX 2: Correct variable name typo (last_chunkk -> last_chunk) ---
#                 last_chunk = chunks[-1] if chunks else None

#                 for s, e in chunks:
#                     file_name = f"{safe_name(exam_name)}_{geo_code}_{gprop}_{s}_to_{e}.csv"

#                     # Now history_files and last_chunk are both defined and valid
#                     if file_name not in history_files or (s, e) == last_chunk:
#                         tasks.append((keyword, exam_name, exam_name, s, e, geo_code, gprop))

#     # 2. EXECUTION PHASE (Parallel)
#     if tasks:
#         print(f"🚀 Starting threaded fetch for {len(tasks)} chunks...")
#         with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
#             # Map the fetch_chunk function to the tasks
#             futures = {executor.submit(fetch_chunk, *t): t for t in tasks}

#             for future in tqdm(as_completed(futures), total=len(futures), desc="Fetching"):
#                 task = futures[future] # Retrieve task info if needed for error logging
                
#                 try:
#                     # --- FIX 3: Capture result and update history INSIDE the loop ---
#                     # fetch_chunk returns: (raw_file_path, exam, geo, gprop)
#                     result = future.result() 
                    
#                     if result: # Ensure result is not None
#                         raw_file, exam, geo, gprop = result
                        
#                         # Call update_history immediately for this specific file
#                         update_history(raw_file, exam, geo, gprop)

#                 except Exception as e:
#                     print(f"❌ Thread error for {task[1]}: {e}")

#     print(f"\n✅ Weekly Batch #{BATCH_NUMBER} Completed!")



if __name__ == "__main__":
    main()

