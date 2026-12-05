"""
Real-APK Master Compiler, Statistical Significance Tester, and Plotter
Automatically merges all output/apk_runs_*.csv files, computes per-location
persistence rates, SQLite forensic carving recovery rates, process-table
survival rates, real on-device Shannon entropy, and statistical tests.
"""

import os
import glob
import csv
import math
import statistics
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def normal_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def welch_t_test(a, b):
    """Two-sided Welch's t-test with normal approximation for p-value."""
    if len(a) < 2 or len(b) < 2:
        return 0.0, 1.0
    ma, mb = statistics.mean(a), statistics.mean(b)
    va, vb = statistics.variance(a), statistics.variance(b)
    se = math.sqrt(va / len(a) + vb / len(b))
    if se == 0.0:
        return 0.0, 1.0
    t_stat = (ma - mb) / se
    p_val = 2.0 * (1.0 - normal_cdf(abs(t_stat)))
    return t_stat, p_val


def mann_whitney_u(a, b):
    """Two-sided Mann-Whitney U test with tie-free normal approximation."""
    n1, n2 = len(a), len(b)
    if n1 == 0 or n2 == 0:
        return 0.0, 1.0
    combined = [(val, 0) for val in a] + [(val, 1) for val in b]
    combined.sort(key=lambda x: x[0])

    ranks = [0.0] * len(combined)
    i = 0
    while i < len(combined):
        j = i
        while j + 1 < len(combined) and combined[j + 1][0] == combined[i][0]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[k] = avg_rank
        i = j + 1

    r1 = sum(ranks[idx] for idx, (_, grp) in enumerate(combined) if grp == 0)
    u1 = r1 - n1 * (n1 + 1) / 2.0
    mu = n1 * n2 / 2.0
    sigma = math.sqrt(n1 * n2 * (n1 + n2 + 1) / 12.0)
    if sigma == 0.0:
        return u1, 1.0
    z = (u1 - mu) / sigma
    p_val = 2.0 * (1.0 - normal_cdf(abs(z)))
    return u1, p_val


def fisher_exact_or_z_prop(k1, n1, k2, n2):
    """Two-proportion z-test for binary persistence / recovery rates."""
    if n1 == 0 or n2 == 0:
        return 0.0, 1.0
    p1 = k1 / n1
    p2 = k2 / n2
    p_pool = (k1 + k2) / (n1 + n2)
    denom = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2))
    if denom == 0.0:
        return 0.0, 1.0
    z = (p1 - p2) / denom
    p_val = 2.0 * (1.0 - normal_cdf(abs(z)))
    return z, p_val


def mean_sd(vals):
    if not vals:
        return 0.0, 0.0
    if len(vals) == 1:
        return vals[0], 0.0
    return statistics.mean(vals), statistics.stdev(vals)


def main():
    files = sorted(glob.glob(os.path.join("output", "apk_runs_*.csv")))
    if not files:
        print("[ERROR] No output/apk_runs_*.csv files found!")
        return

    all_rows = []
    fieldnames = None
    for path in files:
        batch_name = os.path.basename(path).replace("apk_runs_", "").replace(".csv", "")
        with open(path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if fieldnames is None:
                fieldnames = reader.fieldnames
            for row in reader:
                row["_batch"] = batch_name
                all_rows.append(row)

    # Assign sequential global_run_id and write master CSV
    master_csv = os.path.join("output", "master_apk_experiment_data.csv")
    master_fields = ["global_run_id"] + fieldnames
    with open(master_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=master_fields)
        writer.writeheader()
        for idx, row in enumerate(all_rows, start=1):
            out_row = {k: v for k, v in row.items() if k != "_batch"}
            out_row["global_run_id"] = idx
            writer.writerow(out_row)

    print(f"[MASTER] Compiled {len(all_rows)} trials from {len(files)} device files -> {master_csv}")

    os.makedirs(os.path.join("output", "figures", "apk"), exist_ok=True)
    summary_path = os.path.join("output", "apk_statistical_summary.txt")

    by_dev = defaultdict(list)
    for r in all_rows:
        tag = "GALAXY_A56_B2" if r["_batch"] == "rashad_a56_2" else ("GALAXY_S26_ULTRA" if r["device_model"] == "SM-S948B" else r["device_tag"])
        key = f"{tag} ({r['device_model']}, Android {r['android_version']})"
        by_dev[key].append(r)

    lines = []
    lines.append("=" * 72)
    lines.append("   REAL-APK ON-DEVICE PERSISTENCE & FORENSIC STATISTICAL SUMMARY")
    lines.append(f"   Total Trials: {len(all_rows)} across {len(by_dev)} Physical Devices")
    lines.append("=" * 72 + "\n")

    lines.append("1. PER-DEVICE TIMING & CONTROL SUMMARY (mean ± SD)")
    lines.append("-" * 72)
    dev_keys = sorted(by_dev.keys())
    for dk in dev_keys:
        rows = by_dev[dk]
        pos_rate = sum(int(r["positive_control_passed"]) for r in rows) / len(rows) * 100.0
        tl_m, tl_sd = mean_sd([float(r["t_launch_ms"]) for r in rows])
        ts_m, ts_sd = mean_sd([float(r["t_setup_ms"]) for r in rows])
        plain_back = [float(r["t_cleanup_ms"]) for r in rows if r["config_name"] == "PLAIN_CLEANUP" and r["exit_mode_name"] == "BACK" and int(r["on_destroy_ran"]) == 1]
        wipe_back = [float(r["t_cleanup_ms"]) for r in rows if r["config_name"] == "SECURE_WIPE" and r["exit_mode_name"] == "BACK" and int(r["on_destroy_ran"]) == 1]
        pb_m, pb_sd = mean_sd(plain_back)
        wb_m, wb_sd = mean_sd(wipe_back)
        overhead = ((wb_m - pb_m) / pb_m * 100.0) if pb_m > 0 else 0.0
        lines.append(f"{dk} (n={len(rows)}, PosCtrl={pos_rate:.1f}%):")
        lines.append(f"  Launch: {tl_m:.2f} ± {tl_sd:.2f} ms | Setup: {ts_m:.2f} ± {ts_sd:.2f} ms")
        lines.append(f"  BACK Plain Cleanup: {pb_m:.2f} ± {pb_sd:.2f} ms | BACK Secure Wipe: {wb_m:.2f} ± {wb_sd:.2f} ms (+{overhead:.1f}%)")

    lines.append("\n2. PROCESS SURVIVAL (H5) & onDestroy() EXECUTION RATE BY EXIT MODE")
    lines.append("-" * 72)
    exits = ["HOME", "BACK", "FORCE_STOP", "LOW_MEM_KILL", "CRASH"]
    for em in exits:
        sub = [r for r in all_rows if r["exit_mode_name"] == em]
        alive_pct = sum(int(r["process_alive"]) for r in sub) / len(sub) * 100.0
        stop_pct = sum(int(r["on_stop_ran"]) for r in sub) / len(sub) * 100.0
        dest_pct = sum(int(r["on_destroy_ran"]) for r in sub) / len(sub) * 100.0
        lines.append(f"  {em:<13} (n={len(sub):3d}): process_alive={alive_pct:5.1f}% | onStop={stop_pct:5.1f}% | onDestroy={dest_pct:5.1f}%")

    lines.append("\n3. PER-LOCATION PERSISTENCE & SQLITE CARVING RATES (%)")
    lines.append("-" * 72)
    vectors = [
        ("file_persisted", "Files"),
        ("db_sql_persisted", "DB_SQL"),
        ("db_carved_persisted", "DB_Carve"),
        ("prefs_persisted", "Prefs"),
        ("cache_persisted", "Cache"),
        ("external_persisted", "External"),
        ("logcat_persisted", "Logcat"),
    ]
    configs = ["BASELINE", "NO_LOGGING", "PLAIN_CLEANUP", "SECURE_WIPE"]
    header = f"{'Config':<14} {'ExitMode':<13} | " + " ".join(f"{lbl:>8}" for _, lbl in vectors)
    lines.append(header)
    lines.append("-" * len(header))
    for cfg in configs:
        for em in exits:
            sub = [r for r in all_rows if r["config_name"] == cfg and r["exit_mode_name"] == em]
            vals = [f"{(sum(int(r[col]) for r in sub)/len(sub)*100.0):7.1f}%" for col, _ in vectors]
            lines.append(f"{cfg:<14} {em:<13} | " + " ".join(vals))

    lines.append("\n4. ON-DEVICE SHANNON ENTROPY (bits/byte, mean ± SD)")
    lines.append("-" * 72)
    for cfg in configs:
        for em_group, em_list in [("HOME", ["HOME"]), ("BACK", ["BACK"]), ("ABRUPT", ["FORCE_STOP", "LOW_MEM_KILL", "CRASH"])]:
            sub = [r for r in all_rows if r["config_name"] == cfg and r["exit_mode_name"] in em_list]
            db_e = [float(r["entropy_db_bits"]) for r in sub if float(r["entropy_db_bits"]) >= 0]
            f_e = [float(r["entropy_file_bits"]) for r in sub if float(r["entropy_file_bits"]) >= 0]
            db_m, db_sd = mean_sd(db_e)
            f_m, f_sd = mean_sd(f_e)
            db_str = f"{db_m:.4f} ± {db_sd:.4f} (n={len(db_e)})" if db_e else "N/A (absent)"
            f_str = f"{f_m:.4f} ± {f_sd:.4f} (n={len(f_e)})" if f_e else "N/A (deleted)"
            lines.append(f"  {cfg:<14} | {em_group:<6} | DB Entropy: {db_str:<24} | File Entropy: {f_str}")

    lines.append("\n5. STATISTICAL SIGNIFICANCE TESTS")
    lines.append("-" * 72)
    plain_lat = [float(r["t_cleanup_ms"]) for r in all_rows if r["config_name"] == "PLAIN_CLEANUP" and r["exit_mode_name"] == "BACK" and int(r["on_destroy_ran"]) == 1]
    wipe_lat = [float(r["t_cleanup_ms"]) for r in all_rows if r["config_name"] == "SECURE_WIPE" and r["exit_mode_name"] == "BACK" and int(r["on_destroy_ran"]) == 1]
    t_pw, p_t_pw = welch_t_test(wipe_lat, plain_lat)
    u_pw, p_u_pw = mann_whitney_u(wipe_lat, plain_lat)
    lines.append(f"  Cleanup Latency (SECURE_WIPE vs PLAIN_CLEANUP on BACK): Welch t={t_pw:.3f} (p={p_t_pw:.3e}), Mann-Whitney U={u_pw:.1f} (p={p_u_pw:.3e})")

    # Carved DB persistence: PLAIN_CLEANUP BACK vs SECURE_WIPE BACK
    pc_back = [r for r in all_rows if r["config_name"] == "PLAIN_CLEANUP" and r["exit_mode_name"] == "BACK"]
    sw_back = [r for r in all_rows if r["config_name"] == "SECURE_WIPE" and r["exit_mode_name"] == "BACK"]
    z_carve, p_carve = fisher_exact_or_z_prop(
        sum(int(r["db_carved_persisted"]) for r in pc_back), len(pc_back),
        sum(int(r["db_carved_persisted"]) for r in sw_back), len(sw_back)
    )
    lines.append(f"  SQLite Carved Recovery (PLAIN_CLEANUP vs SECURE_WIPE on BACK): z={z_carve:.3f} (p={p_carve:.3e})")

    # Logcat persistence: BASELINE vs NO_LOGGING
    base_all = [r for r in all_rows if r["config_name"] == "BASELINE"]
    nolog_all = [r for r in all_rows if r["config_name"] == "NO_LOGGING"]
    z_log, p_log = fisher_exact_or_z_prop(
        sum(int(r["logcat_persisted"]) for r in base_all), len(base_all),
        sum(int(r["logcat_persisted"]) for r in nolog_all), len(nolog_all)
    )
    lines.append(f"  Logcat Persistence (BASELINE vs NO_LOGGING): z={z_log:.3f} (p={p_log:.3e})")

    # Process survival: HOME vs ABRUPT
    home_all = [r for r in all_rows if r["exit_mode_name"] == "HOME"]
    abrupt_all = [r for r in all_rows if r["exit_mode_name"] in ("FORCE_STOP", "LOW_MEM_KILL", "CRASH")]
    z_proc, p_proc = fisher_exact_or_z_prop(
        sum(int(r["process_alive"]) for r in home_all), len(home_all),
        sum(int(r["process_alive"]) for r in abrupt_all), len(abrupt_all)
    )
    lines.append(f"  Process Survival (HOME vs Abrupt Exits): z={z_proc:.3f} (p={p_proc:.3e})")

    summary_text = "\n".join(lines)
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(summary_text)
    print(summary_text)

    # ==========================================================
    # GENERATE 5 PUBLICATION-GRADE CHARTS
    # ==========================================================
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"
    plt.rcParams["axes.edgecolor"] = "#334155"

    # Figure 1: Setup & Cleanup Latency across devices
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.7), dpi=200)
    label_map = {
        "GALAXY_A14": "A14",
        "GALAXY_A56": "A56",
        "GALAXY_A56_B2": "A56-B2",
        "GALAXY_S26_ULTRA": "S26U",
        "REDMI_13_HYPEROS": "Redmi13",
        "SAMSUNG_A15": "A15",
        "SAMSUNG_A34": "A34",
    }
    short_labels = []
    for dk in dev_keys:
        name = dk.split(" (")[0]
        api = dk.split(", ")[1].replace(")", "")
        short_labels.append(f"{label_map.get(name, name)} ({api})")
    x = np.arange(len(dev_keys))

    s_means = [mean_sd([float(r["t_setup_ms"]) for r in by_dev[dk]])[0] for dk in dev_keys]
    s_sds = [mean_sd([float(r["t_setup_ms"]) for r in by_dev[dk]])[1] for dk in dev_keys]
    ax1.bar(x, s_means, yerr=s_sds, capsize=4, color="#3b82f6", width=0.55)
    ax1.set_xticks(x)
    ax1.set_xticklabels(short_labels, fontsize=8.5, rotation=25, ha="right")
    ax1.set_ylabel("Setup Latency (ms)")
    ax1.set_title("On-Device Setup Latency (mean ± SD)")
    ax1.grid(axis="y", linestyle="--", alpha=0.5)

    p_means = [mean_sd([float(r["t_cleanup_ms"]) for r in by_dev[dk] if r["config_name"] == "PLAIN_CLEANUP" and r["exit_mode_name"] == "BACK" and int(r["on_destroy_ran"]) == 1])[0] for dk in dev_keys]
    p_sds = [mean_sd([float(r["t_cleanup_ms"]) for r in by_dev[dk] if r["config_name"] == "PLAIN_CLEANUP" and r["exit_mode_name"] == "BACK" and int(r["on_destroy_ran"]) == 1])[1] for dk in dev_keys]
    w_means = [mean_sd([float(r["t_cleanup_ms"]) for r in by_dev[dk] if r["config_name"] == "SECURE_WIPE" and r["exit_mode_name"] == "BACK" and int(r["on_destroy_ran"]) == 1])[0] for dk in dev_keys]
    w_sds = [mean_sd([float(r["t_cleanup_ms"]) for r in by_dev[dk] if r["config_name"] == "SECURE_WIPE" and r["exit_mode_name"] == "BACK" and int(r["on_destroy_ran"]) == 1])[1] for dk in dev_keys]

    w = 0.35
    ax2.bar(x - w/2, p_means, w, yerr=p_sds, capsize=4, label="Plain Cleanup (BACK)", color="#10b981")
    ax2.bar(x + w/2, w_means, w, yerr=w_sds, capsize=4, label="Secure Wipe (BACK)", color="#ef4444")
    ax2.set_xticks(x)
    ax2.set_xticklabels(short_labels, fontsize=8.5, rotation=25, ha="right")
    ax2.set_ylabel("Cleanup Latency (ms)")
    ax2.set_title("Graceful onDestroy() Cleanup Cost (mean ± SD)")
    ax2.legend(fontsize=8.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(os.path.join("output", "figures", "apk", "fig1_setup_and_cleanup_latency.png"), dpi=200)
    plt.close()

    # Figure 2: Per-Location Persistence Heatmap
    row_labels = []
    matrix = []
    for cfg in configs:
        for em in exits:
            row_labels.append(f"{cfg} | {em}")
            sub = [r for r in all_rows if r["config_name"] == cfg and r["exit_mode_name"] == em]
            matrix.append([sum(int(r[col]) for r in sub) / len(sub) * 100.0 for col, _ in vectors])

    mat_np = np.array(matrix)
    fig, ax = plt.subplots(figsize=(10, 8), dpi=200)
    im = ax.imshow(mat_np, cmap="RdYlGn_r", aspect="auto", vmin=0, vmax=100)
    ax.set_xticks(np.arange(len(vectors)))
    ax.set_xticklabels([lbl for _, lbl in vectors], fontsize=9.5, fontweight="bold")
    ax.set_yticks(np.arange(len(row_labels)))
    ax.set_yticklabels(row_labels, fontsize=8.5)
    for i in range(mat_np.shape[0]):
        for j in range(mat_np.shape[1]):
            val = mat_np[i, j]
            ax.text(j, i, f"{val:.0f}%", ha="center", va="center",
                    color="white" if val > 65 or val < 15 else "black", fontsize=8, fontweight="bold")
    ax.set_title(f"On-Device Per-Location Persistence Rates (%) across {len(all_rows)} Real-APK Trials", fontweight="bold")
    fig.colorbar(im, ax=ax, label="Persistence Rate (%)")
    plt.tight_layout()
    plt.savefig(os.path.join("output", "figures", "apk", "fig2_per_location_persistence_heatmap.png"), dpi=200)
    plt.close()

    # Figure 3: SQLite Forensic Recovery (SQL SELECT vs Raw Carving)
    cats = ["BASELINE\n(All Exits)", "PLAIN_CLEANUP\n(BACK)", "SECURE_WIPE\n(BACK)", "SECURE_WIPE\n(Abrupt Kills)"]
    groups = [
        [r for r in all_rows if r["config_name"] == "BASELINE"],
        [r for r in all_rows if r["config_name"] == "PLAIN_CLEANUP" and r["exit_mode_name"] == "BACK"],
        [r for r in all_rows if r["config_name"] == "SECURE_WIPE" and r["exit_mode_name"] == "BACK"],
        [r for r in all_rows if r["config_name"] == "SECURE_WIPE" and r["exit_mode_name"] in ("FORCE_STOP", "LOW_MEM_KILL", "CRASH")],
    ]
    sql_rates = [sum(int(r["db_sql_persisted"]) for r in g) / len(g) * 100.0 for g in groups]
    carve_rates = [sum(int(r["db_carved_persisted"]) for r in g) / len(g) * 100.0 for g in groups]

    x3 = np.arange(len(cats))
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
    ax.bar(x3 - 0.18, sql_rates, 0.35, label="SQL Query (SELECT)", color="#3b82f6")
    ax.bar(x3 + 0.18, carve_rates, 0.35, label="Raw Binary Carving (forensic_carver)", color="#ef4444")
    for idx, (s_v, c_v) in enumerate(zip(sql_rates, carve_rates)):
        ax.text(idx - 0.18, s_v + 2, f"{s_v:.0f}%", ha="center", fontsize=9, fontweight="bold")
        ax.text(idx + 0.18, c_v + 2, f"{c_v:.0f}%", ha="center", fontsize=9, fontweight="bold")
    ax.set_xticks(x3)
    ax.set_xticklabels(cats, fontsize=9.5)
    ax.set_ylim(0, 115)
    ax.set_ylabel("Recovery Rate (%)")
    ax.set_title("On-Device SQLite Recovery: Logical SQL vs. Raw Binary Carving")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(os.path.join("output", "figures", "apk", "fig3_sqlite_forensic_recovery.png"), dpi=200)
    plt.close()

    # Figure 4: Process-Table Survival & onDestroy() Execution Rate
    alive_rates = [sum(int(r["process_alive"]) for r in all_rows if r["exit_mode_name"] == em) / len([r for r in all_rows if r["exit_mode_name"] == em]) * 100.0 for em in exits]
    dest_rates = [sum(int(r["on_destroy_ran"]) for r in all_rows if r["exit_mode_name"] == em) / len([r for r in all_rows if r["exit_mode_name"] == em]) * 100.0 for em in exits]
    x4 = np.arange(len(exits))
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
    ax.bar(x4 - 0.18, alive_rates, 0.35, label="Process Alive Post-Exit (pidof)", color="#6366f1")
    ax.bar(x4 + 0.18, dest_rates, 0.35, label="onDestroy() Callback Executed", color="#10b981")
    for idx, (a_v, d_v) in enumerate(zip(alive_rates, dest_rates)):
        ax.text(idx - 0.18, a_v + 2, f"{a_v:.1f}%", ha="center", fontsize=8.5, fontweight="bold")
        ax.text(idx + 0.18, d_v + 2, f"{d_v:.1f}%", ha="center", fontsize=8.5, fontweight="bold")
    ax.set_xticks(x4)
    ax.set_xticklabels(exits, fontsize=9.5)
    ax.set_ylim(0, 115)
    ax.set_ylabel("Rate (%)")
    ax.set_title("Process Survival (H5) and Lifecycle Callback Execution by Exit Mode")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(os.path.join("output", "figures", "apk", "fig4_process_survival_and_ondestroy.png"), dpi=200)
    plt.close()

    # Figure 5: Real On-Device Shannon Entropy
    ent_labels = [
        "DB: BASELINE\n(On-Device)",
        "DB: PLAIN_CLEANUP\n(BACK, Carved)",
        "DB: SECURE_WIPE\n(BACK, Vacuumed)",
        "DB: SECURE_WIPE\n(Abrupt Kills)",
        "File: BASELINE\n(sensitive_vault.txt)"
    ]
    ent_groups = [
        [float(r["entropy_db_bits"]) for r in all_rows if r["config_name"] == "BASELINE" and float(r["entropy_db_bits"]) >= 0],
        [float(r["entropy_db_bits"]) for r in all_rows if r["config_name"] == "PLAIN_CLEANUP" and r["exit_mode_name"] == "BACK" and float(r["entropy_db_bits"]) >= 0],
        [float(r["entropy_db_bits"]) for r in all_rows if r["config_name"] == "SECURE_WIPE" and r["exit_mode_name"] == "BACK" and float(r["entropy_db_bits"]) >= 0],
        [float(r["entropy_db_bits"]) for r in all_rows if r["config_name"] == "SECURE_WIPE" and r["exit_mode_name"] in ("FORCE_STOP", "LOW_MEM_KILL", "CRASH") and float(r["entropy_db_bits"]) >= 0],
        [float(r["entropy_file_bits"]) for r in all_rows if r["config_name"] == "BASELINE" and float(r["entropy_file_bits"]) >= 0],
    ]
    e_means = [mean_sd(g)[0] for g in ent_groups]
    e_sds = [mean_sd(g)[1] for g in ent_groups]
    x5 = np.arange(len(ent_labels))
    fig, ax = plt.subplots(figsize=(9, 4.5), dpi=200)
    bars = ax.bar(x5, e_means, yerr=e_sds, capsize=4, width=0.55, color=["#3b82f6", "#f59e0b", "#10b981", "#ef4444", "#8b5cf6"])
    for idx, m in enumerate(e_means):
        ax.text(idx, m + e_sds[idx] + 0.12, f"{m:.3f}", ha="center", fontsize=9, fontweight="bold")
    ax.set_xticks(x5)
    ax.set_xticklabels(ent_labels, fontsize=8.5)
    ax.set_ylim(0, 5.5)
    ax.set_ylabel("Shannon Entropy (bits / byte)")
    ax.set_title("On-Device Measured Shannon Entropy of Pulled Storage Artifacts (mean ± SD)")
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(os.path.join("output", "figures", "apk", "fig5_on_device_shannon_entropy.png"), dpi=200)
    plt.close()

    print("[FIGURES] Saved all 5 publication figures in output/figures/apk/")


if __name__ == "__main__":
    main()
