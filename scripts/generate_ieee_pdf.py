"""
Generate an IEEE Two-Column Academic PDF matching the simple, human-readable
English and exact typography of the group's original report, updated with the
700-trial real-APK on-device findings.
"""

import os
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FIG_DIR = os.path.join(ROOT, "output", "figures", "apk")

def file_uri(path):
    return "file:///" + path.replace("\\", "/")

html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Persistence of Sensitive Data on Android After App Closure</title>
<style>
  @page {{
    size: letter;
    margin: 0.68in 0.62in 0.68in 0.62in;
  }}
  body {{
    font-family: "Times New Roman", Times, serif;
    font-size: 9.5pt;
    line-height: 1.24;
    color: #000000;
    margin: 0;
    padding: 0;
    text-align: justify;
    hyphens: auto;
    -webkit-hyphens: auto;
    overflow-wrap: break-word;
  }}
  .title-block {{
    text-align: center;
    margin-bottom: 12px;
  }}
  .title-block h1 {{
    font-size: 19pt;
    font-weight: bold;
    margin: 0 0 6px 0;
    line-height: 1.15;
  }}
  .title-block .authors {{
    font-size: 10.5pt;
    margin: 0 0 2px 0;
  }}
  .title-block .affil {{
    font-size: 9.5pt;
    font-weight: normal;
    margin: 0;
  }}
  .two-col {{
    column-count: 2;
    column-gap: 0.22in;
  }}
  .abstract, .keywords {{
    font-size: 9pt;
    line-height: 1.22;
    margin-bottom: 7px;
  }}
  .abstract .lead, .keywords .lead {{
    font-weight: bold;
    font-style: italic;
  }}
  .keywords {{
    margin-bottom: 10px;
  }}
  h2 {{
    font-size: 10pt;
    font-weight: bold;
    text-align: center;
    text-transform: uppercase;
    margin: 10px 0 5px 0;
    break-after: avoid;
  }}
  h3 {{
    font-size: 9.5pt;
    font-weight: bold;
    font-style: normal;
    text-align: left;
    margin: 7px 0 3px 0;
    break-after: avoid;
  }}
  p {{
    margin: 0 0 5px 0;
    text-indent: 1em;
  }}
  p.noindent {{
    text-indent: 0;
  }}
  .fig-box {{
    text-align: center;
    margin: 6px 0 8px 0;
    break-inside: avoid;
  }}
  .fig-box img {{
    max-width: 100%;
    height: auto;
  }}
  .fig-caption {{
    font-size: 8.2pt;
    text-align: justify;
    margin-top: 2px;
    line-height: 1.15;
  }}
  .table-box {{
    margin: 6px 0 8px 0;
    break-inside: avoid;
  }}
  .table-title {{
    font-size: 8.2pt;
    text-align: center;
    text-transform: uppercase;
    margin-bottom: 3px;
    line-height: 1.18;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 8pt;
    line-height: 1.18;
  }}
  th, td {{
    padding: 2.5px 4px;
    text-align: left;
    white-space: nowrap;
  }}
  th {{
    font-weight: bold;
    border-top: 1pt solid #000000;
    border-bottom: 0.75pt solid #000000;
  }}
  tr:last-child td {{
    border-bottom: 1pt solid #000000;
  }}
  .num {{
    text-align: right;
  }}
  .ref-list {{
    font-size: 8.4pt;
    line-height: 1.18;
    padding-left: 0;
    list-style: none;
    margin: 4px 0;
  }}
  .ref-list li {{
    margin-bottom: 4px;
    padding-left: 1.8em;
    text-indent: -1.8em;
    text-align: justify;
  }}
  .full-span {{
    column-span: all;
    margin: 6px 0 8px 0;
    break-inside: avoid;
  }}
  .full-span img {{
    max-height: 2.35in;
    width: auto;
    max-width: 100%;
  }}
</style>
</head>
<body>

<div class="title-block">
  <h1>Persistence of Sensitive Data on Android After App Closure</h1>
  <div class="authors">Muhammad Rashad Wahedna, Ayub Ansari, Mahad Khan Khoso</div>
  <div class="affil">Dhanani School of Science &amp; Engineering, Habib University, Karachi, Pakistan</div>
</div>

<div class="two-col">

  <div class="abstract">
    <span class="lead">Abstract&mdash;</span>Users assume that closing a mobile app erases what they typed, but Android apps keep state in files, databases, preference files, caches, and system logs. We built a test Android application with real lifecycle callbacks and measured where a planted canary secret persisted after five ways of ending an app (Home, Back, Force Stop, a simulated low-memory kill, and a native crash) under four protection configurations: baseline logging, no logging, plain cleanup, and secure wipe. The test ran 700 trials across seven batches (100 per batch) on six physical smartphones covering Android 15, 16, and 17. Every trial passed its positive control. Cleanup inside onDestroy() ran only on Back exits (99.3%, or 139 of 140 runs), never on Home (0 of 140) and never on any of the 420 abrupt-exit trials. Pressing Home kept the app alive in memory in 100.0% of runs, while abrupt exits killed the process in every run. After plain cleanup on Back exits, normal SQLite queries returned zero rows, yet a raw-byte carver recovered the canary from the phone's database file in 100.0% (35 of 35) of runs. Secure wipe removed all carvable bytes (0 of 35) and lowered database entropy from 0.2686 to 0.2119 bits per byte, while increasing cleanup time by 52.2% to 136.0%.
  </div>

  <div class="keywords">
    <span class="lead">Keywords&mdash;</span>Android, sensitive data persistence, SQLite, forensic carving, secure deletion, process termination, storage forensics
  </div>

  <h2>I. Introduction</h2>
  <p class="noindent">Mobile users routinely type passwords, session tokens, messages, and payment details into apps, and they reasonably expect that closing an app ends the session and removes what they entered. Android is built differently. Apps keep state alive for speed and convenience: cached processes, database files, preference files, caches, and log buffers can all outlive the screen the user just left. Deleting data usually removes a reference to it rather than the bytes themselves, so a deleted record can remain readable on the storage medium until that space is reused [1], [2].</p>
  <p>Developers often place cleanup code in lifecycle callbacks such as onDestroy() or onStop(), which run only when the operating system gives the app a chance to shut down. Pressing Home leaves the app waiting in the background without calling onDestroy(). A force stop, a kill under memory pressure, or a crash ends the process before any cleanup code runs. Sensitive data can therefore remain after the user believes it is gone.</p>
  <p>This project asks where sensitive data persists on a physical Android device after an app is closed, which ways of closing the app fail to clear it, and which protections remove which leftovers at what cost. We planted a unique canary value inside a real installed Android application, closed it in five different ways across 700 trials on physical phones, checked each storage location on the device, scanned the pulled database with a raw-byte forensic carver, measured on-device Shannon entropy, and timed each cleanup routine. The work evaluates five questions: whether abrupt exits skip onDestroy() cleanup (H1), whether a plain SQLite delete leaves carvable bytes while secure wipe removes them (H2), whether baseline logging leaks secrets to the system log (H3), whether any single non-encrypted cleanup covers every case (H4), and whether pressing Home keeps the app alive in memory (H5).</p>
  <p>Section II reviews related work. Section III describes the test setup and the verification pipeline. Section IV reports the timing, lifecycle, carving, and entropy results. Section V interprets them against our hypotheses and states their limits. Section VI concludes and lists future work.</p>

  <h2>II. Related Work</h2>
  <p class="noindent">Earlier forensics studies showed that deleting a row in SQLite does not erase the data on disk. Pereira [1] examined Firefox 3 SQLite databases and found that deleted records stay recoverable inside unused page space unless secure deletion overwrites them. Wagner et al. [2] showed that internal structure carving can pull dropped rows directly from raw database files without using SQLite itself.</p>
  <p>At the hardware level, Wei et al. [3] showed that overwriting a file in software does not guarantee erasure on flash storage because flash controllers move data around for wear-leveling. On Android, Daraghmi et al. [4] built a tool to find fragmented SQLite databases by their headers, and Sharma et al. [5] used language models in 2025 to inspect leftover app data. Standards such as NIST SP 800-88 Rev. 2 [6] recommend checking that data is actually gone rather than trusting a delete call, while Android's low-memory killer documentation [7] explains how the system kills background apps with SIGKILL when memory runs low. Unlike studies that only inspect static app files, we test real Android lifecycle callbacks across 700 live trials on Android 15 to 17 phones.</p>

  <h2>III. Methods</h2>
  <h3>A. Test Application and Experimental Design</h3>
  <p class="noindent">We built an installable Android test application that stores one canary value in five places on the phone: the app's files directory, a SQLite database, a SharedPreferences file, its cache directory, and external app storage. Each run uses a unique canary of the form CANARY_<wbr>RUN&lt;nnn&gt;_<wbr>&lt;hex&gt;_<wbr>&lt;timestamp&gt;, so a leftover from one run cannot be mistaken for another. Right after writing the canary, the app reads back all five locations as a positive control to confirm the data is actually stored.</p>
  <p>The experiment is a full factorial design with four protection configurations and five exit modes. BASELINE writes the canary to all five locations and to the system log, with no cleanup. NO_<wbr>LOGGING writes the same five locations with log output turned off. PLAIN_<wbr>CLEANUP turns off logging and, inside onDestroy(), removes the four files with standard delete calls and runs a normal SQLite DELETE on the database. SECURE_<wbr>WIPE turns off logging and, inside onDestroy(), overwrites the four files with zeros before deleting them, sets PRAGMA secure_delete = ON, and runs DELETE followed by VACUUM on the database.</p>
  <p>The app does not check how it is being closed; all cleanup sits strictly inside onDestroy(). The five exit modes are HOME (the Home key event), BACK (the Back key event), FORCE_<wbr>STOP (am force-stop, which sends SIGKILL), LOW_MEM_<wbr>KILL (the app is sent to the background with Home, then killed to stand in for the low-memory killer [7]), and CRASH (an unhandled SIGSEGV crash triggered inside the app).</p>

  <h3>B. Physical Devices and Verification</h3>
  <p class="noindent">All runs were carried out on six physical Android phones across seven 100-trial batches (4 configurations &times; 5 exit modes &times; 5 repeats = 100 trials per batch, 700 in total): a Xiaomi Redmi 13 on Android 16, a Samsung Galaxy A14 and Galaxy A15 on Android 15, a Galaxy A34 on Android 16, a Galaxy A56 on Android 17 tested in two batches (A56 and A56-B2), and a Galaxy S26 Ultra on Android 17.</p>
  <p>A C runner clears app data between trials, launches the app, records launch and setup time, waits briefly for setup to finish, and triggers the exit mode. After each exit, the runner checks whether the app process is still alive, checks the system log to see if onStop() and onDestroy() ran, and pulls the app's sandbox files from the phone. It records whether the canary survived in each of the five storage locations, in the system log, in a normal SQLite query, and in a raw-byte scan of the pulled database file. It also measures Shannon entropy directly on the pulled database and text files, and runs standard statistical tests (Welch t-tests, Mann-Whitney U tests, and proportion z-tests).</p>

  <h2>IV. Results</h2>
  <h3>A. Process Survival and Lifecycle Execution</h3>
  <p class="noindent">The positive control passed in all 700 trials (100.0%), so every run started with verified data in all five locations. Table I and Fig. 2 show how often the app stayed alive and how often onDestroy() ran across the 700 trials (140 per exit mode).</p>
  <p>Under HOME, the app stayed alive in background memory in 100.0% (140 of 140) of runs and triggered onStop() in 100.0%, while onDestroy() ran in 0.0%. Under BACK, onDestroy() ran in 99.3% (139 of 140) of runs, including every single PLAIN_CLEANUP and SECURE_WIPE run (one BASELINE run on the Galaxy A15 delayed onDestroy() past the check window). Under all three abrupt exits (FORCE_STOP, LOW_MEM_KILL, CRASH), process survival dropped to 0.0% (0 of 420; p &lt; 0.001 compared to HOME) and onDestroy() never ran (0 of 420) across Android 15, 16, and 17 alike.</p>

  <div class="table-box">
    <div class="table-title">TABLE I<br>PROCESS SURVIVAL AND CALLBACK EXECUTION (N = 140 PER MODE)</div>
    <table>
      <thead>
        <tr>
          <th>Exit Mode</th>
          <th class="num">Process Alive</th>
          <th class="num">onStop()</th>
          <th class="num">onDestroy()</th>
        </tr>
      </thead>
      <tbody>
        <tr><td>HOME</td><td class="num">100.0%</td><td class="num">100.0%</td><td class="num">0.0%</td></tr>
        <tr><td>BACK</td><td class="num">100.0%</td><td class="num">99.3%</td><td class="num">99.3%</td></tr>
        <tr><td>FORCE_STOP</td><td class="num">0.0%</td><td class="num">0.0%</td><td class="num">0.0%</td></tr>
        <tr><td>LOW_MEM_KILL</td><td class="num">0.0%</td><td class="num">66.4%</td><td class="num">0.0%</td></tr>
        <tr><td>CRASH</td><td class="num">0.0%</td><td class="num">0.0%</td><td class="num">0.0%</td></tr>
      </tbody>
    </table>
  </div>

  <h3>B. Cross-Device Timing Results</h3>
  <p class="noindent">Table II reports launch time, setup time, and graceful Back cleanup time across all seven batches. Cleanup times are reported only for Back exits under PLAIN_CLEANUP and SECURE_WIPE, because Home and abrupt exits never ran onDestroy().</p>

  <div class="full-span">
    <div class="table-box">
      <div class="table-title">TABLE II<br>CROSS-DEVICE TIMING SUMMARY (MS, MEAN &plusmn; SD, N = 100 PER BATCH)</div>
      <table>
        <thead>
          <tr>
            <th>Device Batch (Model, OS)</th>
            <th class="num">Launch (ms)</th>
            <th class="num">Setup (ms)</th>
            <th class="num">Plain Cleanup (BACK)</th>
            <th class="num">Secure Wipe (BACK)</th>
            <th class="num">Overhead</th>
          </tr>
        </thead>
        <tbody>
          <tr><td>Galaxy A14 (SM-A145F, Android 15)</td><td class="num">1259.10 &plusmn; 34.85</td><td class="num">100.44 &plusmn; 11.85</td><td class="num">17.40 &plusmn; 1.11</td><td class="num">31.91 &plusmn; 3.99</td><td class="num">+83.3%</td></tr>
          <tr><td>Galaxy A15 (SM-A155F, Android 15)</td><td class="num">674.95 &plusmn; 77.93</td><td class="num">47.15 &plusmn; 16.96</td><td class="num">11.31 &plusmn; 0.52</td><td class="num">17.71 &plusmn; 0.94</td><td class="num">+56.6%</td></tr>
          <tr><td>Redmi 13 (2404ARN45A, Android 16)</td><td class="num">1104.42 &plusmn; 43.23</td><td class="num">57.40 &plusmn; 9.13</td><td class="num">12.73 &plusmn; 1.62</td><td class="num">24.30 &plusmn; 3.34</td><td class="num">+91.0%</td></tr>
          <tr><td>Galaxy A34 (SM-A346E, Android 16)</td><td class="num">531.00 &plusmn; 29.67</td><td class="num">31.52 &plusmn; 6.95</td><td class="num">8.31 &plusmn; 1.10</td><td class="num">14.54 &plusmn; 0.70</td><td class="num">+74.9%</td></tr>
          <tr><td>Galaxy A56 (SM-A566B, Android 17)</td><td class="num">534.95 &plusmn; 25.37</td><td class="num">44.50 &plusmn; 7.20</td><td class="num">11.14 &plusmn; 1.60</td><td class="num">25.33 &plusmn; 5.41</td><td class="num">+127.4%</td></tr>
          <tr><td>Galaxy A56 B2 (SM-A566B, Android 17)</td><td class="num">511.60 &plusmn; 29.22</td><td class="num">43.65 &plusmn; 10.08</td><td class="num">10.85 &plusmn; 1.64</td><td class="num">25.60 &plusmn; 3.66</td><td class="num">+136.0%</td></tr>
          <tr><td>Galaxy S26 Ultra (SM-S948B, Android 17)</td><td class="num">254.30 &plusmn; 11.09</td><td class="num">11.33 &plusmn; 1.21</td><td class="num">2.21 &plusmn; 0.14</td><td class="num">3.37 &plusmn; 0.30</td><td class="num">+52.2%</td></tr>
        </tbody>
      </table>
    </div>

    <div class="fig-box">
      <img src="{file_uri(os.path.join(FIG_DIR, 'fig1_setup_and_cleanup_latency.png'))}" alt="Figure 1">
      <div class="fig-caption">Fig. 1. On-device setup latency and graceful onDestroy() cleanup cost (mean &plusmn; SD) across all 7 physical device batches (N = 700).</div>
    </div>
  </div>

  <p><i>Setup and cleanup latency.</i> Fig. 1 shows that mean setup time ranged from 11.33 ms on the Galaxy S26 Ultra to 100.44 ms on the Galaxy A14. Across every device, SECURE_WIPE took longer than PLAIN_CLEANUP, adding +52.2% on the Galaxy S26 Ultra and up to +136.0% on the Galaxy A56 second batch. Across all Back cleanup runs, this slowdown is statistically significant (Welch t = 5.64, p &lt; 0.001). In absolute terms, however, the added delay was under 15 ms per exit on every phone, which is barely noticeable for a single app close.</p>

  <div class="fig-box">
    <img src="{file_uri(os.path.join(FIG_DIR, 'fig4_process_survival_and_ondestroy.png'))}" alt="Figure 2">
    <div class="fig-caption">Fig. 2. Process-table survival (pidof) and onDestroy() callback execution rates by exit mode (N = 700).</div>
  </div>

  <h3>C. Per-Location Persistence and SQLite Carving</h3>
  <p class="noindent">Table III and Fig. 3 summarize what stayed on the phone across all seven channels. BASELINE leaked the canary into the system log in 100.0% (175 of 175) of runs, while the other three configurations kept log leaks at 0.0% (0 of 525; p &lt; 0.001). Because onDestroy() did not run on Home or on abrupt exits, 100.0% of the five storage locations stayed intact outside Back.</p>
  <p>On Back exits under PLAIN_CLEANUP, files, preferences, caches, external storage, and normal SQLite queries all dropped to 0.0%. However, our raw-byte carver still found the intact plaintext canary inside the pulled database file in 100.0% (35 of 35) of PLAIN_CLEANUP Back runs (Fig. 4). Under SECURE_WIPE Back, setting PRAGMA secure_delete = ON and running VACUUM reduced carved recovery to 0.0% (0 of 35; p &lt; 0.001).</p>

  <div class="table-box">
    <div class="table-title">TABLE III<br>ON-DEVICE PER-LOCATION PERSISTENCE (%) ACROSS 700 TRIALS</div>
    <table>
      <thead>
        <tr>
          <th>Config</th>
          <th>Exit</th>
          <th class="num">Files</th>
          <th class="num">SQL</th>
          <th class="num">Carve</th>
          <th class="num">Prefs</th>
          <th class="num">Cache</th>
          <th class="num">Ext</th>
          <th class="num">Log</th>
        </tr>
      </thead>
      <tbody>
        <tr><td>BASELINE</td><td>All 5</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td></tr>
        <tr><td>NO_LOG</td><td>All 5</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">0</td></tr>
        <tr><td>PLAIN</td><td>HOME/Abr.</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">0</td></tr>
        <tr><td>PLAIN</td><td>BACK</td><td class="num">0</td><td class="num">0</td><td class="num">100</td><td class="num">0</td><td class="num">0</td><td class="num">0</td><td class="num">0</td></tr>
        <tr><td>WIPE</td><td>HOME/Abr.</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">100</td><td class="num">0</td></tr>
        <tr><td>WIPE</td><td>BACK</td><td class="num">0</td><td class="num">0</td><td class="num">0</td><td class="num">0</td><td class="num">0</td><td class="num">0</td><td class="num">0</td></tr>
      </tbody>
    </table>
  </div>

  <div class="fig-box">
    <img src="{file_uri(os.path.join(FIG_DIR, 'fig2_per_location_persistence_heatmap.png'))}" alt="Figure 3">
    <div class="fig-caption">Fig. 3. Per-location persistence heatmap (%) across all protection configurations and exit modes (N = 700).</div>
  </div>

  <div class="fig-box">
    <img src="{file_uri(os.path.join(FIG_DIR, 'fig3_sqlite_forensic_recovery.png'))}" alt="Figure 4">
    <div class="fig-caption">Fig. 4. On-device SQLite recovery comparing logical SELECT queries against raw binary carving.</div>
  </div>

  <h3>D. On-Device Measured Shannon Entropy</h3>
  <p class="noindent">Shannon entropy gives a simple measure of how easily leftover data stands out from surrounding space. For a block of bytes where byte value <i>i</i> occurs with frequency <i>p<sub>i</sub></i>, entropy is <i>H</i> = &minus;&Sigma; <i>p<sub>i</sub></i> log<sub>2</sub> <i>p<sub>i</sub></i> bits per byte, ranging from 0 (all bytes identical) to 8 (uniformly random). Fig. 5 reports real entropy measured directly on the files pulled from the phones.</p>
  <p>Intact text files showed high entropy between 4.46 and 4.50 bits per byte across 560 present files. Unvacuumed database files (including PLAIN_CLEANUP Back) stayed tightly clustered between 0.2686 and 0.2699 bits per byte because the 4096-byte SQLite header and zero-padded empty space make up most of the file, while the unlinked canary bytes still add a small amount of entropy. After SECURE_WIPE Back, database entropy dropped cleanly to 0.2119 bits per byte, reflecting the removal of the record and compaction of the file.</p>

  <div class="fig-box">
    <img src="{file_uri(os.path.join(FIG_DIR, 'fig5_on_device_shannon_entropy.png'))}" alt="Figure 5">
    <div class="fig-caption">Fig. 5. On-device measured Shannon entropy (mean &plusmn; SD, bits/byte) of pulled database and text files.</div>
  </div>

  <h2>V. Discussion</h2>
  <h3>A. Interpretation of the Hypotheses</h3>
  <p class="noindent">Our 700-trial dataset answers all five hypotheses clearly. Hypothesis H1, that abrupt exits skip onDestroy() cleanup and leave sensitive data on disk, is supported: onDestroy() ran in 0.0% (0 of 420) of abrupt exits across Android 15, 16, and 17, leaving all five storage locations intact.</p>
  <p>Hypothesis H2, that a plain SQLite delete leaves carvable bytes while secure wipe removes them, is supported: on Back exits, PLAIN_CLEANUP made normal SQL queries return zero rows, yet raw carving recovered the canary in 100.0% (35 of 35) of runs, while SECURE_WIPE reduced carved recovery to 0.0% (0 of 35). This confirms earlier SQLite forensics work [1], [2] on physical Android phones.</p>
  <p>Hypothesis H3, that baseline logging leaks secrets into the system log while suppressing logs stops it, is supported: BASELINE leaked in 100.0% of runs while NO_LOGGING leaked in 0.0%. Hypothesis H4, that no single non-encrypted exit cleanup protects every storage location across all exit modes, is also supported. Hypothesis H5, that pressing Home keeps the app alive in memory while skipping onDestroy(), is supported: the process stayed alive in 100.0% (140 of 140) of Home exits while onDestroy() stayed at 0.0%.</p>

  <h3>B. Limitations</h3>
  <p class="noindent">The study has several limits. Because our test phones are unrooted, we inspected logical files inside the app's sandbox rather than raw flash memory blocks. As Wei et al. [3] and NIST SP 800-88 [6] note, flash wear-leveling can keep old physical copies even after a file is overwritten. Also, our low-memory kill test uses a manual kill after pressing Home rather than filling system RAM to force a natural OS kill. Finally, each Android version was tested on different phone hardware, so timing differences between devices reflect hardware speed as well as software.</p>

  <h2>VI. Conclusion and Future Work</h2>
  <p class="noindent">This study measured where a planted canary persisted across 700 trials in an installed Android app on six physical phones spanning Android 15, 16, and 17. Cleanup inside onDestroy() ran only on Back exits (99.3%) and never ran when pressing Home (0 of 140) or on abrupt exits (0 of 420), leaving all five storage locations intact. A plain SQLite delete left 100.0% of Back databases carvable even when SQL queries returned zero rows, while secure wipe removed all carvable residue at a 52.2% to 136.0% cleanup time cost.</p>
  <p>These results show a real risk for everyday apps such as banking apps, password managers, and healthcare portals that rely on lifecycle callbacks like onDestroy() to clear sensitive data. Because backgrounding and abrupt kills skip onDestroy(), apps should not wait until exit to protect secrets. Sensitive values should stay in memory where possible, buffers should be cleared right after use, debug logs of secrets should be removed in release builds, and stored data should be encrypted at rest using hardware-backed keys (such as Android KeyStore) so that any leftover bytes remain unreadable.</p>
  <p>Future work should test hardware-backed encrypted storage against exit-time wiping, trigger organic low-memory kills under real RAM pressure, and inspect raw flash blocks on rooted devices.</p>

  <h2>References</h2>
  <ol class="ref-list">
    <li>[1] M. T. Pereira, "Forensic analysis of the Firefox 3 Internet history and recovery of deleted SQLite records," <i>Digital Investigation</i>, vol. 5, no. 3&ndash;4, pp. 93&ndash;103, Mar. 2009, doi: 10.1016/j.diin.2009.01.003.</li>
    <li>[2] J. Wagner, A. Rasin, and J. Grier, "Database forensic analysis through internal structure carving," <i>Digital Investigation</i>, vol. 14, pp. S106&ndash;S115, Aug. 2015, doi: 10.1016/j.diin.2015.05.011.</li>
    <li>[3] M. Wei, L. M. Grupp, F. E. Spada, and S. Swanson, "Reliably erasing data from flash-based solid state drives," in <i>Proc. 9th USENIX Conf. on File and Storage Technologies (FAST '11)</i>, San Jose, CA, Feb. 2011, pp. 105&ndash;117.</li>
    <li>[4] E. Daraghmi, Z. Qaroush, M. Hamdi, and O. Cheikhrouhou, "FORC: Forensic Operations for Recognizing SQLite Content," <i>Applied Sciences</i>, vol. 13, no. 19, p. 10736, Sep. 2023, doi: 10.3390/app131910736.</li>
    <li>[5] B. Sharma, J. Ghawaly, K. McCleary, A. M. Webb, and I. Baggili, "ForensicLLM: A local large language model for digital forensics," <i>Forensic Science International: Digital Investigation</i>, vol. 52, p. 301872, Mar. 2025, doi: 10.1016/j.fsidi.2025.301872.</li>
    <li>[6] R. Chandramouli and E. A. Hibbard, "Guidelines for Media Sanitization," NIST Special Publication 800-88, Revision 2, National Institute of Standards and Technology, Gaithersburg, MD, Sep. 2025, doi: 10.6028/NIST.SP.800-88r2.</li>
    <li>[7] Google LLC, "Low Memory Killer Daemon (lmkd)," Android Open Source Project (AOSP) Core Documentation, 2024. [Online]. Available: https://source.android.com/docs/core/perf/lmkd</li>
  </ol>

</div>
</body>
</html>
"""

html_path = os.path.join(ROOT, "docs", "FINAL_PAPER_REVISED.html")
pdf_path = os.path.join(ROOT, "Persistence_of_Sensitive_Data_on_Android_After_App_Closure_REVISED.pdf")

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)

chrome_paths = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]
browser_exe = next((p for p in chrome_paths if os.path.exists(p)), None)
if not browser_exe:
    raise FileNotFoundError("Chrome/Edge executable not found for PDF generation")

cmd = [
    browser_exe,
    "--headless",
    "--disable-gpu",
    "--no-pdf-header-footer",
    f"--print-to-pdf={pdf_path}",
    file_uri(html_path),
]
subprocess.run(cmd, check=True)
print(f"[SUCCESS] Generated IEEE PDF: {pdf_path}")
