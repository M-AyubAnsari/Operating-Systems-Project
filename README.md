# Persistence of Sensitive Data on Android After App Closure

**Course:** Applied Operating Systems, Cyber Defense and AI Agents (CS 330)  
**Institution:** Habib University, Karachi, Pakistan  
**Instructors:** Dr. Bilal Wajid, Z. Iqbal, S. Tahir, A. S. Shaikh  
**Team Members:**
- **Muhammad Ayub Ansari**
- **Muhammad Rashad Wahedna**
- **Mahad Khan Khoso**

---

## What Is This Project About?

When you close a mobile app on your phone, you normally assume that anything sensitive you typed—like a password, a session token, or private files—gets cleared.

In this project, we wanted to see if that actually happens on real Android phones. Instead of using emulators, we built a real installable Android app (`CanaryApp.apk`) with real lifecycle callbacks (`onCreate`, `onStop`, `onDestroy`) and ran **700 live trials** across **seven batches (100 trials each)** on **six physical smartphones** running **Android 15, 16, and 17**.

In every trial, the app writes a unique test secret (a "canary" string) into **five places on the phone** plus the **system log**:
1. Internal app files (`sensitive_vault.txt`)
2. SQLite database (`canary_store.db`)
3. SharedPreferences (`canary_prefs.xml`)
4. Temporary app cache (`session_cache.tmp`)
5. External app storage (`backup_token.dat`)
6. Android system log (`logcat`, only when logging is turned on)

Then we close the app in **five different ways**:
* **Graceful Exits:** Pressing the **Home** button or the **Back** button.
* **Abrupt Exits:** Using **Force Stop**, simulating a **Low-Memory Kill** after pressing Home, or triggering a **Crash (`SIGSEGV`)** inside the app.

---

## What We Found (700 Trials)

1. **`onDestroy()` Cleanup Does Not Run When You Expect It To (H1 & H5):**
   * **Pressing Home:** Kept the app alive in background memory in **100.0% (140 of 140)** of runs and triggered `onStop()`, but **never ran `onDestroy()` (0.0%)**, leaving all five storage locations untouched.
   * **Abrupt Exits (Force Stop, Low-Memory Kill, Crash):** Killed the app immediately in **100.0% (420 of 420)** of runs and **skipped `onDestroy()` in every single run (0.0%)** across Android 15, 16, and 17.
   * **Pressing Back:** Ran `onDestroy()` in **99.3% (139 of 140)** of runs (and 100% of all cleanup runs).
2. **A Plain SQLite `DELETE` Does Not Erase the Bytes (H2):**
   * On `BACK` exits under `PLAIN_CLEANUP`, normal SQLite `SELECT` queries returned **0 rows**, making the database look empty.
   * However, pulling the database from the phone and scanning its raw bytes still recovered the canary in **100.0% (35 of 35)** of runs.
   * Turning on `PRAGMA secure_delete = ON` and running `VACUUM` (`SECURE_WIPE`) dropped raw recovery to **0.0% (0 of 35)**.
3. **System Log Leaks & Cleanup Limits (H3 & H4):**
   * Leaving debug logging on (`BASELINE`) leaked the canary to `logcat` in **100.0% (175 of 175)** of runs. Turning logs off dropped log leaks to **0.0% (0 of 525)**.
   * Out of all 20 combinations of configuration and exit mode, **only `SECURE_WIPE + BACK`** cleared all 7 checked channels.
4. **On-Device Entropy & Time Cost:**
   * Real Shannon entropy measured on the pulled files showed **4.46–4.50 bits/byte** for intact text files, **0.2686–0.2699 bits/byte** for unvacuumed databases (including `PLAIN_CLEANUP BACK`), and **0.2119 bits/byte** after `SECURE_WIPE BACK`.
   * `SECURE_WIPE` added **52.2% to 136.0%** to cleanup time compared to `PLAIN_CLEANUP`, which was under **15 ms** per exit on every phone.

---

## Team Contributions

* **Muhammad Ayub Ansari:** Built the installable Android test app (`android_app/` -> `CanaryApp.apk`) and the C ADB runner (`src/apk_experiment_runner.c`), ran 300 trials on the Redmi 13, Galaxy A15, and Galaxy A34, and put together the statistical analysis and revised paper.
* **Muhammad Rashad Wahedna:** Ran 400 cross-validation trials on the Galaxy A14 (Android 15), Galaxy A56 (two batches on Android 17), and Galaxy S26 Ultra (Android 17).
* **Mahad Khan Khoso:** Designed the raw SQLite database carving approach (`src/forensic_carver.c`), multi-device data compilation (`src/data_compiler.c`), and presentation materials.

---

## Project Folder Structure

```text
├── android_app/                          # Android test app source & build scripts
│   ├── AndroidManifest.xml
│   ├── src/com/osproject/canaryapp/MainActivity.java
│   ├── jni/native_canary.c
│   └── build_apk.sh
│
├── src/                                  # C source code
│   ├── apk_experiment_runner.c           # ADB runner for the 700 APK trials
│   ├── sqlite3.c / sqlite3.h             # SQLite amalgamation
│   └── forensic_carver.c                 # Raw SQLite byte carver
│
├── output/                               # 700-trial CSV data, stats, and figures
│   ├── master_apk_experiment_data.csv    # Merged 700-trial dataset
│   ├── apk_statistical_summary.txt       # Summary of averages, stats tests, and entropy
│   ├── apk_runs_redmi13.csv              # 100 trials — Xiaomi Redmi 13 (Android 16)
│   ├── apk_runs_samsung_a15.csv          # 100 trials — Samsung Galaxy A15 (Android 15)
│   ├── apk_runs_samsung_a34.csv          # 100 trials — Samsung Galaxy A34 (Android 16)
│   ├── apk_runs_rashad_a14.csv           # 100 trials — Samsung Galaxy A14 (Android 15)
│   ├── apk_runs_rashad_a56.csv           # 100 trials — Samsung Galaxy A56 Batch 1 (Android 17)
│   ├── apk_runs_rashad_a56_2.csv         # 100 trials — Samsung Galaxy A56 Batch 2 (Android 17)
│   ├── apk_runs_rashad_s26_ultra.csv     # 100 trials — Samsung Galaxy S26 Ultra (Android 17)
│   └── figures/apk/                      # 5 PNG charts used in the report
│
├── scripts/                              # Python & batch scripts
│   ├── analyze_apk_results.py            # Generates master CSV, stats, and 5 figures
│   ├── generate_ieee_pdf.py              # Builds the 4-page IEEE PDF
│   └── run_apk_batch.bat                 # Runs a 100-trial batch on a connected phone
│
├── docs/                                 # Report & setup guides
│   ├── FINAL_PAPER_REVISED.md
│   ├── FINAL_PAPER_REVISED.html
│   └── RASHAD_RUN_GUIDE.md
│
├── CanaryApp.apk                         # Signed test APK
├── apk_experiment_runner.exe             # Pre-compiled Windows runner
├── Persistence_of_Sensitive_Data_on_Android_After_App_Closure_REVISED.pdf
├── adb.exe, AdbWinApi.dll, AdbWinUsbApi.dll
└── README.md
```

---

## How to Run It

### 1. Re-run the Analysis, Charts, and PDF (No Phone Needed)
To recompute the stats and regenerate all 5 PNG charts from the 700 trials:
```cmd
python scripts\analyze_apk_results.py
```

To rebuild the 4-page IEEE PDF:
```cmd
python scripts\generate_ieee_pdf.py
```

### 2. Run a Live 100-Trial Batch on a Physical Phone
1. Turn on **Developer Options** and **USB Debugging** on the Android phone and plug it in over USB.
2. Check that ADB detects the phone:
   ```cmd
   adb.exe devices
   ```
3. Run the batch script:
   ```cmd
   scripts\run_apk_batch.bat MY_DEVICE output\apk_runs_my_device.csv
   ```

---

## Phones Tested (700 Trials Total)

| Batch | Phone | Model | Android Version | Trials | Positive Control |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **1** | Samsung Galaxy A14 | `SM-A145F` | Android 15 | 100 | 100.0% |
| **2** | Samsung Galaxy A15 | `SM-A155F` | Android 15 | 100 | 100.0% |
| **3** | Xiaomi Redmi 13 | `2404ARN45A` | Android 16 | 100 | 100.0% |
| **4** | Samsung Galaxy A34 5G | `SM-A346E` | Android 16 | 100 | 100.0% |
| **5** | Samsung Galaxy A56 5G (Batch 1) | `SM-A566B` | Android 17 | 100 | 100.0% |
| **6** | Samsung Galaxy A56 5G (Batch 2) | `SM-A566B` | Android 17 | 100 | 100.0% |
| **7** | Samsung Galaxy S26 Ultra | `SM-S948B` | Android 17 | 100 | 100.0% |

---

## Report & Data Links

* **Revised IEEE Paper (PDF):** [Persistence_of_Sensitive_Data_on_Android_After_App_Closure_REVISED.pdf](Persistence_of_Sensitive_Data_on_Android_After_App_Closure_REVISED.pdf)
* **Revised Paper (Markdown):** [docs/FINAL_PAPER_REVISED.md](docs/FINAL_PAPER_REVISED.md)
* **Master 700-Trial Dataset:** [output/master_apk_experiment_data.csv](output/master_apk_experiment_data.csv)
* **Statistical Summary:** [output/apk_statistical_summary.txt](output/apk_statistical_summary.txt)
* **Android App Source:** [android_app/src/com/osproject/canaryapp/MainActivity.java](android_app/src/com/osproject/canaryapp/MainActivity.java)
* **ADB C Runner Source:** [src/apk_experiment_runner.c](src/apk_experiment_runner.c)
