import os
import sys
import time
import schedule
import subprocess
import socket
from datetime import datetime


# ===============================
# CONFIGURATION
# ===============================
BASE_DIR = rf"C:\Users\u9610\Projects\2_Google Trend Analysis IN-YOUTUBE\Scripts"

SCRIPTS_TO_RUN = [
    os.path.join(BASE_DIR, "1_Fetch_daily"),          # FOLDER
    os.path.join(BASE_DIR, "2_Fetch_Weekly"),         # FOLDER
    os.path.join(BASE_DIR, "3_Scale_daily_to_weekly.py"),
    os.path.join(BASE_DIR, "4_Scaling_Reference_Exam.py")
]

LAST_RUN_FILE = os.path.join(BASE_DIR, "Last_run.txt")


# ===============================
# HELPERS
# ===============================
def is_internet_available(host="8.8.8.8", port=53, timeout=3):
    """Check for internet availability."""
    try:
        socket.setdefaulttimeout(timeout)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, port))
        return True
    except Exception:
        return False


def run_with_retry(command):
    """Retry script with exponential backoff."""
    retries = 3
    delays = [15, 30, 60]

    for attempt in range(retries):
        try:
            subprocess.run(command, check=True)
            return True
        except Exception as e:
            print(f"⚠️ Attempt {attempt + 1} failed: {e}")
            if attempt < retries - 1:
                print(f"⏳ Retrying in {delays[attempt]} seconds...")
                time.sleep(delays[attempt])
            else:
                print("❌ All retries failed.")
                return False


# ===============================
# NUMERIC SORTING FUNCTION
# ===============================
def extract_number(filename):
    """
    Extracts major.minor from filenames like 1.10_Fetch_Daily.py
    Returns tuple (major, minor) → used for numeric sorting.
    """
    import re
    match = re.match(r"(\d+)\.(\d+)_", filename)
    if match:
        major = int(match.group(1))
        minor = int(match.group(2))
        return major, minor

    # Merge scripts should run last
    if "merge" in filename.lower():
        return (999, 999)

    # temp files last
    return (1000, 1000)


# ===============================
# SCRIPT RUNNER
# ===============================
def run_script(script_path):
    """Run a single script OR all scripts inside a folder."""

    # ----------- FOLDER MODE -----------
    if os.path.isdir(script_path):
        print(f"\n📁 Folder detected: {script_path}")
        print("🔄 Running ALL Python scripts inside this folder...\n")

        py_files = [
            f for f in os.listdir(script_path)
            if f.lower().endswith(".py")
        ]

        # NUMERIC SORT
        py_files = sorted(py_files, key=extract_number)

        for py in py_files:
            full_path = os.path.join(script_path, py)
            print(f"\n🚀 Running: {py}")
            start = datetime.now()

            success = run_with_retry([sys.executable, full_path])

            if success:
                print(f"✅ Completed {py} (Duration: {datetime.now() - start})")
            else:
                print(f"❌ FAILED {py}. Continuing...\n")

        return

    # ----------- SINGLE FILE MODE -----------
    if not os.path.exists(script_path):
        print(f"⚠️ Script not found: {script_path}")
        return

    script_name = os.path.basename(script_path)
    print(f"\n🚀 Running: {script_name}")
    start = datetime.now()

    success = run_with_retry([sys.executable, script_path])

    if success:
        print(f"✅ Completed {script_name} (Duration: {datetime.now() - start})")
    else:
        print(f"❌ FAILED after retries. Continuing...")


# ===============================
# PIPELINE RUNNER
# ===============================
def run_all_scripts():
    if not is_internet_available():
        print("🌐 No internet. Retrying every 30 seconds...")
        return

    print("\n==============================")
    print(f"🕛 Starting Full Pipeline — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("==============================")

    for script in SCRIPTS_TO_RUN:
        run_script(script)

    # Save timestamp
    with open(LAST_RUN_FILE, "w") as f:
        f.write(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    print("🎯 ALL SCRIPTS COMPLETED SUCCESSFULLY")
    print("==============================\n")


# ===============================
# AUTO-RUN IN MORNING IF MISSED
# ===============================
def get_last_run_time():
    if not os.path.exists(LAST_RUN_FILE):
        return None
    try:
        return datetime.strptime(open(LAST_RUN_FILE).read().strip(), "%Y-%m-%d %H:%M:%S")
    except:
        return None


def catch_up_run_if_missed():
    """Runs in morning if 12AM run was missed."""
    last_run = get_last_run_time()
    now = datetime.now()

    if last_run is None:
        print("⏰ First run — running now.")
        run_all_scripts()
        return

    hours_since = (now - last_run).total_seconds() / 3600

    if hours_since >= 23:
        print("📅 Missed midnight run — running now.")
        run_all_scripts()
    else:
        print(f"🕐 Last run {hours_since:.1f} hours ago — No catch-up needed.")


# ===============================
# MAIN LOOP
# ===============================
if __name__ == "__main__":
    print("🚀 Auto Scheduler Started")
    print("📅 Pipeline runs daily at 12:00 AM")
    print("🌐 Auto-runs when internet returns")
    print("📂 Working directory:", BASE_DIR)

    # catch_up_run_if_missed()

    # schedule.every().day.at("00:00").do(run_all_scripts)
    run_all_scripts()  # Initial run on start

    while True:
        if is_internet_available():
            schedule.run_pending()
        else:
            print("🌐 Waiting for internet...")
        time.sleep(30)
