# Persistence of Sensitive Data on Android After App Closure

**Muhammad Rashad Wahedna, Ayub Ansari, Mahad Khan Khoso**  
Dhanani School of Science & Engineering, Habib University, Karachi, Pakistan

---

**Abstract—** Users assume that closing a mobile app erases what they typed, but Android apps keep state in files, databases, preference files, caches, and system logs. We built an installable Android test application (com.osproject.canaryapp) that implements real Activity lifecycle callbacks and measured where a planted canary secret persisted after five ways of ending the app (Home, Back, Force Stop, a simulated low-memory kill, and a native SIGSEGV crash) under four protection configurations: baseline logging, no logging, plain cleanup, and secure wipe. The experiment ran 700 trials across seven batches (100 trials per batch) on six physical smartphones covering Android 15, 16, and 17. Every trial passed its positive control. Cleanup code inside onDestroy() ran only on Back exits (99.3%, or 139 of 140 runs), never on Home (0 of 140) and never on any of the 420 abrupt-exit trials (0 of 420). Pressing Home kept the app process alive in cached memory in 100.0% of runs, while abrupt exits killed the process in every run. After plain cleanup on Back exits, logical SQLite queries returned zero rows, yet a raw-byte carver recovered the canary from the pulled on-device database file in 100.0% (35 of 35) of runs. Secure wipe (PRAGMA secure_delete = ON with VACUUM) reduced carved recovery to 0.0% (0 of 35; z = 8.367, p < 10^-16) and lowered measured database Shannon entropy from 0.2686 to 0.2119 bits per byte, while adding 52.2% to 136.0% to cleanup time (t = 5.637, p = 1.73 x 10^-8).

**Keywords—** Android, sensitive data persistence, SQLite, forensic carving, secure deletion, process termination, storage forensics

---

## I. Introduction

Mobile users routinely type passwords, session tokens, messages, and payment details into apps, and they reasonably expect that closing an app ends the session and removes what they entered. Android is built differently. Apps keep state alive for speed and convenience: cached processes, database files, preference files, caches, and log buffers can all outlive the screen the user just left. Deleting data usually removes a reference to it rather than the bytes themselves, so a deleted record can remain readable on the storage medium until that space is reused [1], [2].

Developers often place cleanup code in lifecycle callbacks such as onDestroy() or onStop(), which run only when the operating system gives the app a chance to shut down. Pressing Home leaves the app cached in the background without calling onDestroy(). A force stop, a kill under memory pressure, or a crash ends the process before any cleanup code runs. Sensitive data can therefore remain after the user believes it is gone.

This project asks where sensitive data persists on a physical Android device after an app is closed, which ways of closing the app fail to trigger lifecycle cleanup, and which protections remove which leftovers at what cost. We evaluate five hypotheses: H1, that abrupt OS exits (Force Stop, low-memory kill, and crash) bypass onDestroy() cleanup and leave sensitive data on disk; H2, that a standard SQLite DELETE leaves carvable plaintext bytes in the on-device database while secure wipe removes them; H3, that baseline logging leaks canary tokens to logcat across all exit modes while suppressing logs removes logcat persistence; H4, that no single non-cryptographic exit-time protection clears all storage locations across all exit modes; and H5, that pressing Home keeps the process alive in cached memory while skipping onDestroy().

We planted a unique canary value inside a real installed Android application, closed it in five different ways across 700 trials on physical phones, checked each storage location on the device, scanned the pulled database with a raw-byte forensic carver, measured on-device Shannon entropy, and timed each cleanup routine. Section II reviews related work. Section III describes the test application, the physical devices, and the verification pipeline. Section IV reports the timing, lifecycle, carving, and entropy results. Section V interprets them against our hypotheses and states their limits. Section VI concludes and lists future work.

---

## II. Related Work

Digital forensics work has shown for years that logical deletion in SQLite does not erase the underlying record bytes. Pereira [1] studied Firefox 3 SQLite databases and showed that deleted records stay recoverable from unallocated space inside database pages unless secure deletion overwrites them. Wagner et al. [2] expanded on internal format parsing by carving dropped rows and B-tree leaf pages directly from raw database files without relying on database engine APIs.

At the physical flash layer, Wei et al. [3] showed at FAST '11 that overwriting an individual file in software does not guarantee physical erasure on flash-based solid-state drives because the Flash Translation Layer (FTL) performs wear-leveling and out-of-place writes. On Android specifically, Daraghmi et al. [4] introduced FORC to recognize extensionless and fragmented SQLite databases by their header signatures, and Sharma et al. [5] introduced ForensicLLM in 2025 to help examiners parse unfamiliar app schemas and locate leftover user data.

From a standards and OS perspective, NIST SP 800-88 Rev. 2 [6] defines media sanitization levels and stresses verifying that data is actually removed rather than assuming a delete call worked. On Android, the Low Memory Killer Daemon (lmkd) documentation [7] describes how the OS tracks memory pressure through kernel cgroups and terminates cached background processes with SIGKILL. Unlike studies that inspect static post-mortem images of third-party apps, our work exercises real Activity lifecycle callbacks inside an installed app across 700 controlled trials on Android 15 to 17 devices, combining per-location inspection with raw-byte SQLite carving and on-device entropy checks.

---

## III. Methods

### A. Installed Test Application and Experimental Design

We built and signed a debuggable Android application (com.osproject.canaryapp, minSdkVersion 24, targetSdkVersion 34) whose MainActivity implements onCreate(), onNewIntent(), onStop(), and onDestroy(). On launch, MainActivity reads the trial configuration and writes a unique high-entropy canary of the form CANARY_RUN<nnn>_<hex>_<timestamp> to five Android storage locations: an internal file (getFilesDir()/sensitive_vault.txt flushed with FD.sync()), a SQLite database (canary_store.db with PRAGMA journal_mode = DELETE), a SharedPreferences XML file (canary_prefs.xml via commit()), a cache file (getCacheDir()/session_cache.tmp), and an external app file (getExternalFilesDir(null)/backup_token.dat). Immediately after writing, the app reads back all five locations as an in-app positive control and writes a non-secret SETUP_DONE line to logcat.

The experiment is a full factorial design with four protection configurations and five exit modes. BASELINE writes the canary to all five locations and to logcat under tag CANARY_HARNESS, with no cleanup. NO_LOGGING writes the same five locations with log output suppressed. PLAIN_CLEANUP suppresses logs and, inside onDestroy(), runs PRAGMA secure_delete = OFF followed by DELETE FROM secrets WHERE id=1 on the database and calls File.delete() on the other four files. SECURE_WIPE suppresses logs and, inside onDestroy(), runs PRAGMA secure_delete = ON, DELETE FROM secrets, and VACUUM on the database (keeping the vacuumed file on disk so the carver can check it), and overwrites the other four files with zeros flushed via FD.sync() before calling delete().

MainActivity does not branch on the exit mode; all cleanup runs strictly inside onDestroy(). The five exit modes are HOME (keyevent 3), BACK (keyevent 4), FORCE_STOP (am force-stop), LOW_MEM_KILL (the app is backgrounded with Home, then killed via kill -9 and am kill to stand in for lmkd preemption [7]), and CRASH (a broadcast triggers Os.kill(Process.myPid(), OsConstants.SIGSEGV) inside the app process).

### B. Physical Device Matrix

All runs were executed on six physical Android smartphones across seven 100-trial batches (4 configurations x 5 exit modes x 5 repeats = 100 trials per batch, 700 in total): a Xiaomi Redmi 13 (2404ARN45A) on Android 16, a Samsung Galaxy A14 (SM-A145F) on Android 15, a Samsung Galaxy A15 (SM-A155F) on Android 15, a Samsung Galaxy A34 (SM-A346E) on Android 16, a Samsung Galaxy A56 (SM-A566B) on Android 17 run in two separate 100-trial batches (A56 and A56-B2), and a Samsung Galaxy S26 Ultra (SM-S948B) on Android 17.

### C. On-Device Verification, Carving, and Statistics

A pure-C orchestrator (apk_experiment_runner.exe) clears app state between trials with pm clear and logcat -c, starts MainActivity with am start -W, records launch latency, waits 450 ms for setup, and triggers the exit mode. After each exit, the runner checks adb shell pidof com.osproject.canaryapp for process survival, parses ON_STOP and ON_DESTROY lines from logcat, and pulls all sandbox files using binary-safe adb exec-out run-as. It records binary persistence (0 or 1) for Files, Prefs, Cache, External, Logcat, SQLite SELECT queries, and raw-byte SQLite carving (a memcmp scan across the pulled canary_store.db bytes). It also computes Shannon entropy directly on the pulled canary_store.db and sensitive_vault.txt files. For significance testing, we used two-sided Welch t-tests, Mann-Whitney U tests, and two-proportion z-tests.

---

## IV. Results

### A. Process Survival and Lifecycle Execution

The positive control passed in all 700 trials (100.0%), so every run began with verified data across all five storage locations. Table I and Fig. 2 report post-exit process survival and callback execution across all 700 trials (140 per exit mode).

Under HOME, the process stayed alive in cached memory in 100.0% (140 of 140) of runs, and onStop() executed in 100.0%, while onDestroy() ran in 0.0%. Under BACK, onDestroy() executed in 99.3% (139 of 140) of runs, including 100.0% of all PLAIN_CLEANUP and SECURE_WIPE runs (one BASELINE run on the Galaxy A15 deferred onDestroy() past the 900 ms window). Under all three abrupt exit modes (FORCE_STOP, LOW_MEM_KILL, CRASH), process_alive dropped to 0.0% (0 of 420; z = 23.664, p < 10^-16 compared to HOME) and onDestroy() executed in 0.0% (0 of 420) of trials across Android 15, 16, and 17 alike.

| Exit Mode | process_alive | onStop() | onDestroy() |
| :--- | ---: | ---: | ---: |
| HOME | 100.0% | 100.0% | 0.0% |
| BACK | 100.0% | 99.3% | 99.3% |
| FORCE_STOP | 0.0% | 0.0% | 0.0% |
| LOW_MEM_KILL | 0.0% | 66.4% | 0.0% |
| CRASH | 0.0% | 0.0% | 0.0% |

### B. Cross-Device Timing Results

Table II reports launch latency, on-device setup latency, and graceful BACK onDestroy() cleanup latency across all seven batches. Cleanup timings are reported only for BACK exits under PLAIN_CLEANUP and SECURE_WIPE, because HOME and abrupt exits never invoked onDestroy().

| Device Batch (OS) | Launch (ms) | Setup (ms) | Plain BACK (ms) | Wipe BACK (ms) | Cost |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Galaxy A14 (A15) | 1259.1 ± 34.9 | 100.4 ± 11.9 | 17.40 ± 1.11 | 31.91 ± 3.99 | +83.3% |
| Galaxy A15 (A15) | 675.0 ± 77.9 | 47.2 ± 17.0 | 11.31 ± 0.52 | 17.71 ± 0.94 | +56.6% |
| Redmi 13 (A16) | 1104.4 ± 43.2 | 57.4 ± 9.1 | 12.73 ± 1.62 | 24.30 ± 3.34 | +91.0% |
| Galaxy A34 (A16) | 531.0 ± 29.7 | 31.5 ± 7.0 | 8.31 ± 1.10 | 14.54 ± 0.70 | +74.9% |
| Galaxy A56 (A17) | 535.0 ± 25.4 | 44.5 ± 7.2 | 11.14 ± 1.60 | 25.33 ± 5.41 | +127.4% |
| Galaxy A56 B2 (A17) | 511.6 ± 29.2 | 43.7 ± 10.1 | 10.85 ± 1.64 | 25.60 ± 3.66 | +136.0% |
| Galaxy S26U (A17) | 254.3 ± 11.1 | 11.3 ± 1.2 | 2.21 ± 0.14 | 3.37 ± 0.30 | +52.2% |

*Setup and cleanup latency.* Fig. 1 shows that mean setup time ranged from 11.33 ms on the Galaxy S26 Ultra to 100.44 ms on the Galaxy A14. Across every device, SECURE_WIPE on BACK took longer than PLAIN_CLEANUP, adding +52.2% on the Galaxy S26 Ultra and up to +136.0% on the Galaxy A56 second batch. Pooling all BACK cleanup runs across devices, SECURE_WIPE was significantly slower than PLAIN_CLEANUP (Welch t = 5.637, p = 1.73 x 10^-8; Mann-Whitney U = 1034.0, p = 7.38 x 10^-7). In absolute terms, however, the extra time was under 15 ms per exit on every device, which is small for a single app close.

### C. Per-Location Persistence and SQLite Carving

Table III and Fig. 3 summarize persistence across all seven checked channels. BASELINE leaked the canary into logcat in 100.0% (175 of 175) of runs, while NO_LOGGING, PLAIN_CLEANUP, and SECURE_WIPE kept logcat persistence at 0.0% (0 of 525; z = 18.708, p < 10^-16). Because onDestroy() did not run on HOME or on any abrupt exit, 100.0% of the five storage locations stayed intact outside BACK.

On graceful BACK exits under PLAIN_CLEANUP, Files, SharedPreferences, Cache, External storage, and logical SQLite SELECT queries all dropped to 0.0%. However, raw-byte carving of the pulled canary_store.db file recovered the intact plaintext canary in 100.0% (35 of 35) of PLAIN_CLEANUP BACK runs (Fig. 4). Under SECURE_WIPE BACK, PRAGMA secure_delete = ON followed by VACUUM reduced carved recovery to 0.0% (0 of 35; z = 8.367, p < 10^-16).

| Config | Exit | Files | SQL | Carve | Prefs | Cache | Ext | Log |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BASELINE | All 5 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| NO_LOG | All 5 | 100 | 100 | 100 | 100 | 100 | 100 | 0 |
| PLAIN | HOME/Abr. | 100 | 100 | 100 | 100 | 100 | 100 | 0 |
| PLAIN | BACK | 0 | 0 | 100 | 0 | 0 | 0 | 0 |
| WIPE | HOME/Abr. | 100 | 100 | 100 | 100 | 100 | 100 | 0 |
| WIPE | BACK | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

### D. On-Device Measured Shannon Entropy

Shannon entropy gives a simple measure of how distinguishable leftover bytes are from surrounding page slack. For a block of bytes where byte value i occurs with frequency p_i, entropy is H = -sum p_i log2 p_i bits per byte, ranging from 0 (all bytes identical) to 8 (uniformly random). Fig. 5 reports real Shannon entropy measured directly on the pulled device files.

Intact sensitive_vault.txt files showed high text entropy between 4.46 and 4.50 bits per byte across 560 present files. Unvacuumed canary_store.db files (BASELINE, NO_LOGGING, abrupt exits, and PLAIN_CLEANUP BACK) clustered tightly between 0.2686 and 0.2699 bits per byte because the 4096-byte SQLite header and zero-padded page slack dominate the file. Even after PLAIN_CLEANUP BACK, the unlinked canary bytes kept database entropy at 0.2686 ± 0.0005 bits per byte (n = 35). After SECURE_WIPE BACK (PRAGMA secure_delete = ON and VACUUM), database entropy dropped to 0.2119 ± 0.0001 bits per byte (n = 35), matching the removal of the record and compaction of the file.

---

## V. Discussion

### A. Interpretation of the Hypotheses

Our 700-trial on-device dataset resolves all five hypotheses. Hypothesis H1, that abrupt OS exits bypass onDestroy() cleanup and leave sensitive data on disk, is supported: onDestroy() ran in 0.0% (0 of 420) of abrupt exits across Android 15, 16, and 17, leaving all five storage locations intact. This matches POSIX SIGKILL rules and Android's lmkd design [7].

Hypothesis H2, that a plain SQLite DELETE leaves carvable plaintext bytes while secure wipe removes them, is supported: on BACK exits, PLAIN_CLEANUP caused SQL SELECT queries to return zero rows, yet raw carving recovered the canary from the pulled database in 100.0% (35 of 35) of runs, confirming Pereira [1] and Wagner et al. [2] on physical phones, while SECURE_WIPE reduced carved recovery to 0.0% (0 of 35, p < 10^-16).

Hypothesis H3, that baseline logging leaks secrets into logcat while suppressing logs eliminates it, is supported: BASELINE leaked in 100.0% of runs while NO_LOGGING leaked in 0.0%. Hypothesis H4, that no single non-cryptographic exit-time mitigation clears every storage vector across all exit modes, is also supported. Hypothesis H5, that pressing Home keeps the process alive in cached memory while skipping onDestroy(), is supported: process_alive was 100.0% (140 of 140) on HOME while onDestroy() stayed at 0.0%.

### B. Limitations

The study has several limits. Because our test phones are unrooted, adb exec-out run-as inspects logical files inside the app sandbox rather than raw NAND flash blocks. As Wei et al. [3] and NIST SP 800-88 Rev. 2 [6] point out, FTL wear-leveling can keep stale physical copies on flash even after a file is overwritten logically. Also, our LOW_MEM_KILL mode uses kill -9 after backgrounding with Home to stand in for lmkd preemption rather than filling system RAM to force a natural OS kill. Finally, each OS version is represented by different phone hardware, so cross-device timing differences reflect hardware as well as OS differences.

---

## VI. Conclusion and Future Work

This study measured where a planted canary persisted across 700 trials in an installed Android application on six physical phone models spanning Android 15, 16, and 17. Cleanup tied to onDestroy() ran only on graceful Back exits (99.3%) and never ran on Home backgrounding (0 of 140) or abrupt exits (0 of 420), leaving all five storage locations intact. A plain SQLite DELETE left 100.0% of Back databases carvable at the raw byte level even when SQL queries returned zero rows, whereas PRAGMA secure_delete = ON with VACUUM removed all carvable residue at a 52.2% to 136.0% cleanup time cost.

These results show a clear risk for real mobile apps such as banking portals, password managers, and healthcare apps that rely on lifecycle callbacks like onDestroy() to clear sensitive state. Because backgrounding and abrupt termination skip onDestroy(), apps should not wait until exit to protect secrets. Sensitive tokens should stay in volatile RAM where possible, memory buffers should be cleared immediately after use, debug logs of secrets should be removed in release builds, and any local storage should use hardware-backed encryption at rest (such as Android KeyStore with AES-256-GCM) so that leftover bytes remain unreadable without the key.

Future work should benchmark hardware-backed EncryptedSharedPreferences and SQLCipher at-rest encryption against exit-time wiping, induce organic system memory pressure for lmkd testing, and inspect raw block-device remanence on rooted Android devices.

---

## References

[1] M. T. Pereira, "Forensic analysis of the Firefox 3 Internet history and recovery of deleted SQLite records," *Digital Investigation*, vol. 5, no. 3–4, pp. 93–103, Mar. 2009, doi: 10.1016/j.diin.2009.01.003.  
[2] J. Wagner, A. Rasin, and J. Grier, "Database forensic analysis through internal structure carving," *Digital Investigation*, vol. 14, pp. S106–S115, Aug. 2015, doi: 10.1016/j.diin.2015.05.011.  
[3] M. Wei, L. M. Grupp, F. E. Spada, and S. Swanson, "Reliably erasing data from flash-based solid state drives," in *Proc. 9th USENIX Conf. on File and Storage Technologies (FAST '11)*, San Jose, CA, Feb. 2011, pp. 105–117.  
[4] E. Daraghmi, Z. Qaroush, M. Hamdi, and O. Cheikhrouhou, "FORC: Forensic Operations for Recognizing SQLite Content," *Applied Sciences*, vol. 13, no. 19, p. 10736, Sep. 2023, doi: 10.3390/app131910736.  
[5] B. Sharma, J. Ghawaly, K. McCleary, A. M. Webb, and I. Baggili, "ForensicLLM: A local large language model for digital forensics," *Forensic Science International: Digital Investigation*, vol. 52, p. 301872, Mar. 2025, doi: 10.1016/j.fsidi.2025.301872.  
[6] R. Chandramouli and E. A. Hibbard, "Guidelines for Media Sanitization," NIST Special Publication 800-88, Revision 2, National Institute of Standards and Technology, Gaithersburg, MD, Sep. 2025, doi: 10.6028/NIST.SP.800-88r2.  
[7] Google LLC, "Low Memory Killer Daemon (lmkd)," Android Open Source Project (AOSP) Core Documentation, 2024. [Online]. Available: https://source.android.com/docs/core/perf/lmkd
