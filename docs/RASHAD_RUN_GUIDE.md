# Real-APK Execution Guide for Muhammad Rashad Wahedna (3–4 Android Phones)

**Role:** Cross-Validation & Statistical Lead  
**App Package:** `CanaryApp.apk` (`com.osproject.canaryapp`)  
**Runner Binary:** `apk_experiment_runner.exe` (pure C, statically linked with SQLite3)  

---

## What Changed (Why We Are Re-Running With `CanaryApp.apk`)

To satisfy the evaluation feedback, we replaced the `/data/local/tmp` native CLI test with a **real installable Android APK (`CanaryApp.apk`)** that uses real `Activity` lifecycle callbacks (`onCreate()`, `onStop()`, `onDestroy()`).

For every single trial (100 trials per phone, ~7–8 minutes per phone), `apk_experiment_runner.exe` automatically:
1. Launches `com.osproject.canaryapp/.MainActivity` via `am start -W`.
2. Writes a unique high-entropy canary across all 5 Android storage locations + Logcat (`BASELINE` only) and runs a positive control check.
3. Triggers real OS exits (`HOME`, `BACK`, `FORCE_STOP`, `LOW_MEM_KILL`, `CRASH` via `Os.kill(..., SIGSEGV)`).
4. Checks real process survival (`pidof com.osproject.canaryapp`) and verifies whether `onStop()` / `onDestroy()` actually ran.
5. Pulls all 5 on-device storage files via `adb exec-out run-as` + checks `adb logcat -d`.
6. Runs SQLite `SELECT` **and** raw binary carving (`Carve=0/1`) on the **actual pulled on-device `canary_store.db`** (including `SECURE_WIPE`).
7. Measures **real on-device Shannon entropy** (`entropy_db_bits`, `entropy_file_bits`) from the pulled device files.

---

## Step-by-Step Instructions for Each of Your 3–4 Android Phones

Repeat these steps for each physical phone you have:

### Step 1: Connect the Phone via USB
1. Enable **Developer Options** (*Settings → About Phone → tap Build Number 7 times*).
2. Enable **USB Debugging** (*Settings → Developer Options → USB Debugging ON*).
   * *Note for Xiaomi / Redmi / POCO phones:* Also turn ON **"Install via USB"** and **"USB debugging (Security settings)"** right below USB Debugging.
3. Plug the phone into your laptop via USB, choose **"Transferring files / Android Auto"**, and tap **"Always allow from this computer" → Allow**.

### Step 2: Run the 1-Click Batch Script
Double-click **`scripts\run_apk_batch.bat`** in the project root folder.

When prompted, enter:
* **Operator Name:** `RASHAD`
* **Device Tag:** e.g. `GALAXY_A56`, `RASHAD_DEV2`, `RASHAD_DEV3`, `RASHAD_DEV4`
* **Output CSV filename:** Use a unique name per phone, e.g.:
  * Phone 1: `apk_runs_rashad_a56.csv`
  * Phone 2: `apk_runs_rashad_dev2.csv`
  * Phone 3: `apk_runs_rashad_dev3.csv`
  * Phone 4: `apk_runs_rashad_dev4.csv`

*(Keep the phone screen unlocked/awake while the 100 trials run; each phone takes ~7–8 minutes.)*

### Step 3: Send the Output CSVs Back to Ayub
Once all your phones finish, send all `output\apk_runs_rashad_*.csv` files back to **Ayub** so we can:
1. Merge all 6–7 physical devices (600–700 real-APK trials) into `output\master_apk_experiment_data.csv`.
2. Run statistical significance tests (Mann-Whitney U / Welch's t-test / Kruskal-Wallis $p$-values).
3. Generate the updated report charts (real on-device Shannon entropy, per-location persistence rates, SQLite forensic carving recovery rates, and process-table survival).
