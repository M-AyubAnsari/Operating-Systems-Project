/*
 * Real-APK On-Device Persistence & Forensic Experiment Runner (Pure C)
 * Drives installed com.osproject.canaryapp over ADB, triggers real Android
 * lifecycle and OS termination modes, verifies process survival, inspects all
 * 5 on-device storage vectors + logcat, carves pulled SQLite databases, and
 * computes real on-device Shannon entropy.
 */

#include "common.h"
#include "sqlite3.h"
#include <math.h>

#if defined(_WIN32)
#define SLEEP_MS(ms) Sleep(ms)
#define DEVNULL "nul"
#else
#define SLEEP_MS(ms) usleep((ms) * 1000)
#define DEVNULL "/dev/null"
#endif

#define PKG_NAME "com.osproject.canaryapp"
#define ACT_NAME "com.osproject.canaryapp/.MainActivity"

static void generate_unique_canary(char *buf, size_t max_len, int run_id) {
    uint32_t r1 = (uint32_t)rand();
    uint32_t r2 = (uint32_t)rand();
    uint64_t t = (uint64_t)time(NULL);
    snprintf(buf, max_len, "CANARY_RUN%03d_%08X%08X_%llu", run_id, r1, r2, (unsigned long long)t);
}

static double compute_shannon_entropy(const unsigned char *data, size_t len) {
    if (!data || len == 0) return -1.0;
    size_t counts[256] = {0};
    for (size_t i = 0; i < len; i++) {
        counts[data[i]]++;
    }
    double entropy = 0.0;
    double dlen = (double)len;
    for (int i = 0; i < 256; i++) {
        if (counts[i] > 0) {
            double p = (double)counts[i] / dlen;
            entropy -= p * (log(p) / log(2.0));
        }
    }
    return entropy;
}

static size_t read_entire_file(const char *path, unsigned char **out_buf) {
    *out_buf = NULL;
    FILE *fp = fopen(path, "rb");
    if (!fp) return 0;
    fseek(fp, 0, SEEK_END);
    long sz = ftell(fp);
    fseek(fp, 0, SEEK_SET);
    if (sz <= 0) {
        fclose(fp);
        return 0;
    }
    unsigned char *buf = (unsigned char *)malloc((size_t)sz + 1);
    if (!buf) {
        fclose(fp);
        return 0;
    }
    size_t n = fread(buf, 1, (size_t)sz, fp);
    buf[n] = '\0';
    fclose(fp);
    *out_buf = buf;
    return n;
}

static bool buffer_contains(const unsigned char *buf, size_t len, const char *needle) {
    if (!buf || !needle) return false;
    size_t nlen = strlen(needle);
    if (nlen == 0 || len < nlen) return false;
    for (size_t i = 0; i <= len - nlen; i++) {
        if (memcmp(buf + i, needle, nlen) == 0) {
            return true;
        }
    }
    return false;
}

static void trim_newline(char *s) {
    size_t n = strlen(s);
    while (n > 0 && (s[n - 1] == '\n' || s[n - 1] == '\r' || s[n - 1] == ' ')) {
        s[--n] = '\0';
    }
}

static void run_getprop(const char *prop, char *out, size_t out_sz) {
    out[0] = '\0';
    char cmd[256];
    snprintf(cmd, sizeof(cmd), "adb shell getprop %s", prop);
    FILE *p = popen(cmd, "r");
    if (p) {
        if (fgets(out, (int)out_sz, p) != NULL) {
            trim_newline(out);
        }
        pclose(p);
    }
    if (out[0] == '\0') {
        snprintf(out, out_sz, "UNKNOWN");
    }
}

static long get_app_pid(void) {
    char cmd[256];
    snprintf(cmd, sizeof(cmd), "adb shell pidof %s", PKG_NAME);
    FILE *p = popen(cmd, "r");
    long pid = 0;
    if (p) {
        char buf[128] = {0};
        if (fgets(buf, sizeof(buf), p) != NULL) {
            pid = atol(buf);
        }
        pclose(p);
    }
    return pid;
}

/* Pull a file from app private sandbox via binary-safe adb exec-out */
static size_t pull_sandbox_file(const char *rel_path, const char *local_tmp, unsigned char **out_buf) {
    remove(local_tmp);
    char cmd[512];
    snprintf(cmd, sizeof(cmd),
             "adb exec-out \"run-as %s cat %s 2>/dev/null\" > \"%s\"",
             PKG_NAME, rel_path, local_tmp);
    system(cmd);
    return read_entire_file(local_tmp, out_buf);
}

/* Pull external app file */
static size_t pull_external_file(const char *local_tmp, unsigned char **out_buf) {
    remove(local_tmp);
    char cmd[512];
    snprintf(cmd, sizeof(cmd),
             "adb exec-out \"cat /sdcard/Android/data/%s/files/backup_token.dat 2>/dev/null\" > \"%s\"",
             PKG_NAME, local_tmp);
    system(cmd);
    return read_entire_file(local_tmp, out_buf);
}

/* Check SQLite SELECT query on pulled database */
static int check_sqlite_sql(const char *db_path, const char *canary) {
    sqlite3 *db = NULL;
    if (sqlite3_open_v2(db_path, &db, SQLITE_OPEN_READONLY, NULL) != SQLITE_OK) {
        if (db) sqlite3_close(db);
        return 0;
    }
    sqlite3_stmt *stmt = NULL;
    int found = 0;
    if (sqlite3_prepare_v2(db, "SELECT secret_token FROM secrets WHERE id=1;", -1, &stmt, NULL) == SQLITE_OK) {
        if (sqlite3_step(stmt) == SQLITE_ROW) {
            const unsigned char *txt = sqlite3_column_text(stmt, 0);
            if (txt && strcmp((const char *)txt, canary) == 0) {
                found = 1;
            }
        }
        sqlite3_finalize(stmt);
    }
    sqlite3_close(db);
    return found;
}

/* Parse telemetry lines from adb logcat -d -s CANARY_TELEMETRY:I */
static void parse_telemetry_logcat(long *out_pid, double *out_setup_ms, int *out_init,
                                   int *out_on_stop, int *out_on_destroy, double *out_cleanup_ms) {
    *out_pid = 0;
    *out_setup_ms = 0.0;
    *out_init = 0;
    *out_on_stop = 0;
    *out_on_destroy = 0;
    *out_cleanup_ms = 0.0;

    FILE *p = popen("adb logcat -d -s CANARY_TELEMETRY:I", "r");
    if (!p) return;

    char line[1024];
    while (fgets(line, sizeof(line), p) != NULL) {
        char *setup = strstr(line, "SETUP_DONE ");
        if (setup) {
            char *pid_p = strstr(setup, "pid=");
            char *ms_p = strstr(setup, "setup_ms=");
            char *init_p = strstr(setup, "init=");
            if (pid_p) *out_pid = atol(pid_p + 4);
            if (ms_p) *out_setup_ms = atof(ms_p + 9);
            if (init_p) *out_init = atoi(init_p + 5);
        }
        if (strstr(line, "ON_STOP ") != NULL) {
            *out_on_stop = 1;
        }
        char *dest = strstr(line, "ON_DESTROY ");
        if (dest) {
            *out_on_destroy = 1;
            char *cms = strstr(dest, "cleanup_ms=");
            if (cms) *out_cleanup_ms = atof(cms + 11);
        }
    }
    pclose(p);
}

/* Check if CANARY_HARNESS logcat contains the canary token */
static int check_logcat_canary(const char *canary) {
    FILE *p = popen("adb logcat -d -s CANARY_HARNESS:D", "r");
    if (!p) return 0;
    char line[1024];
    int found = 0;
    while (fgets(line, sizeof(line), p) != NULL) {
        if (strstr(line, canary) != NULL) {
            found = 1;
            break;
        }
    }
    pclose(p);
    return found;
}

int main(int argc, char *argv[]) {
    int repeats = 5;
    char device_tag[128] = "PHYSICAL_ANDROID";
    char operator_name[128] = "AYUB";
    char out_csv[256] = "output\\apk_experiment_runs.csv";

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--repeats") == 0 && i + 1 < argc) {
            repeats = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--device-tag") == 0 && i + 1 < argc) {
            strncpy(device_tag, argv[++i], sizeof(device_tag) - 1);
        } else if (strcmp(argv[i], "--operator") == 0 && i + 1 < argc) {
            strncpy(operator_name, argv[++i], sizeof(operator_name) - 1);
        } else if (strcmp(argv[i], "--output") == 0 && i + 1 < argc) {
            strncpy(out_csv, argv[++i], sizeof(out_csv) - 1);
        }
    }

    srand((unsigned int)time(NULL));
    create_dir_if_missing("output");
    create_dir_if_missing("output\\pulled_tmp");

    /* Query real device properties over ADB */
    char model[64], android_ver[32], api_level[32];
    run_getprop("ro.product.model", model, sizeof(model));
    run_getprop("ro.build.version.release", android_ver, sizeof(android_ver));
    run_getprop("ro.build.version.sdk", api_level, sizeof(api_level));

    printf("====================================================================\n");
    printf("   REAL-APK ON-DEVICE PERSISTENCE & FORENSIC EXPERIMENT RUNNER (C)  \n");
    printf("   Package: %s\n", PKG_NAME);
    printf("   Device:  %s (%s | Android %s | API %s)\n", device_tag, model, android_ver, api_level);
    printf("   Matrix:  4 Configs x 5 Exits x %d Repeats = %d Trials\n", repeats, 4 * 5 * repeats);
    printf("   Output:  %s\n", out_csv);
    printf("====================================================================\n\n");

    FILE *fcsv = fopen(out_csv, "w");
    if (!fcsv) {
        fprintf(stderr, "[ERROR] Cannot open output CSV: %s\n", out_csv);
        return 1;
    }

    fprintf(fcsv,
            "run_id,operator,device_tag,device_model,android_version,api_level,"
            "config_id,config_name,exit_mode_id,exit_mode_name,repeat_index,"
            "canary_token,pid,process_alive,on_stop_ran,on_destroy_ran,"
            "t_launch_ms,t_setup_ms,t_cleanup_ms,positive_control_passed,"
            "file_persisted,db_sql_persisted,db_carved_persisted,prefs_persisted,"
            "cache_persisted,external_persisted,logcat_persisted,"
            "entropy_db_bits,entropy_file_bits,status\n");
    fflush(fcsv);

    int total_runs = 4 * 5 * repeats;
    int run_id = 0;

    for (int c = 0; c < 4; c++) {
        ProtectionConfig cfg = (ProtectionConfig)c;
        for (int e = 1; e <= 5; e++) {
            ExitMode em = (ExitMode)e;
            for (int r = 1; r <= repeats; r++) {
                run_id++;
                char canary[128];
                generate_unique_canary(canary, sizeof(canary), run_id);

                printf("[%3d/%3d] %-13s | %-12s | Rep %d/%d ... ",
                       run_id, total_runs, config_to_string(cfg), exit_mode_to_string(em), r, repeats);
                fflush(stdout);

                /* 1. Clean reset of app sandbox and logcat */
                char cmd[512];
                snprintf(cmd, sizeof(cmd), "adb shell pm clear %s > %s 2>&1", PKG_NAME, DEVNULL);
                system(cmd);
                snprintf(cmd, sizeof(cmd), "adb logcat -c > %s 2>&1", DEVNULL);
                system(cmd);

                /* Wake screen */
                snprintf(cmd, sizeof(cmd), "adb shell input keyevent 224 > %s 2>&1", DEVNULL);
                system(cmd);
                snprintf(cmd, sizeof(cmd), "adb shell input keyevent 82 > %s 2>&1", DEVNULL);
                system(cmd);

                /* 2. Launch Activity and measure launch latency */
                double t0 = get_time_ms();
                snprintf(cmd, sizeof(cmd),
                         "adb shell \"am start -W -n %s --ei config %d --es canary '%s'\" > %s 2>&1",
                         ACT_NAME, (int)cfg, canary, DEVNULL);
                system(cmd);
                double t_launch_ms = get_time_ms() - t0;

                /* Allow Activity onCreate & storage writes to settle */
                SLEEP_MS(450);

                long active_pid = get_app_pid();

                /* 3. Trigger real OS exit mode */
                switch (em) {
                    case EXIT_HOME:
                        snprintf(cmd, sizeof(cmd), "adb shell input keyevent 3 > %s 2>&1", DEVNULL);
                        system(cmd);
                        SLEEP_MS(800);
                        break;
                    case EXIT_BACK:
                        snprintf(cmd, sizeof(cmd), "adb shell input keyevent 4 > %s 2>&1", DEVNULL);
                        system(cmd);
                        SLEEP_MS(900);
                        break;
                    case EXIT_FORCE_STOP:
                        snprintf(cmd, sizeof(cmd), "adb shell am force-stop %s > %s 2>&1", PKG_NAME, DEVNULL);
                        system(cmd);
                        SLEEP_MS(500);
                        break;
                    case EXIT_LOW_MEMORY_KILL:
                        /* Background via HOME first, then kill cached process via SIGKILL (LMKD semantics) */
                        snprintf(cmd, sizeof(cmd), "adb shell input keyevent 3 > %s 2>&1", DEVNULL);
                        system(cmd);
                        SLEEP_MS(450);
                        if (active_pid > 0) {
                            snprintf(cmd, sizeof(cmd), "adb shell \"run-as %s kill -9 %ld 2>/dev/null || am kill %s\" > %s 2>&1",
                                     PKG_NAME, active_pid, PKG_NAME, DEVNULL);
                            system(cmd);
                        } else {
                            snprintf(cmd, sizeof(cmd), "adb shell am kill %s > %s 2>&1", PKG_NAME, DEVNULL);
                            system(cmd);
                        }
                        SLEEP_MS(500);
                        break;
                    case EXIT_CRASH:
                        snprintf(cmd, sizeof(cmd), "adb shell am broadcast -a com.osproject.canaryapp.TRIGGER_CRASH > %s 2>&1", DEVNULL);
                        system(cmd);
                        SLEEP_MS(800);
                        break;
                }

                /* 4. Check real process survival via pidof */
                long post_pid = get_app_pid();
                int process_alive = (post_pid > 0) ? 1 : 0;

                /* 5. Parse telemetry from logcat */
                long log_pid = 0;
                double t_setup_ms = 0.0, t_cleanup_ms = 0.0;
                int pos_ctrl = 0, on_stop_ran = 0, on_destroy_ran = 0;
                parse_telemetry_logcat(&log_pid, &t_setup_ms, &pos_ctrl, &on_stop_ran, &on_destroy_ran, &t_cleanup_ms);
                long recorded_pid = (active_pid > 0) ? active_pid : log_pid;

                /* 6. Check per-location on-device persistence + carving + real Shannon entropy */
                unsigned char *buf = NULL;
                size_t len = 0;

                /* 6a. Internal file */
                len = pull_sandbox_file("files/sensitive_vault.txt", "output\\pulled_tmp\\vault.txt", &buf);
                int file_persisted = buffer_contains(buf, len, canary) ? 1 : 0;
                double entropy_file = compute_shannon_entropy(buf, len);
                free(buf);

                /* 6b. SQLite DB (both SQL SELECT and raw binary carving!) */
                len = pull_sandbox_file("databases/canary_store.db", "output\\pulled_tmp\\canary_store.db", &buf);
                int db_sql_persisted = (len > 0) ? check_sqlite_sql("output\\pulled_tmp\\canary_store.db", canary) : 0;
                int db_carved_persisted = buffer_contains(buf, len, canary) ? 1 : 0;
                double entropy_db = compute_shannon_entropy(buf, len);
                free(buf);

                /* 6c. SharedPreferences */
                len = pull_sandbox_file("shared_prefs/canary_prefs.xml", "output\\pulled_tmp\\prefs.xml", &buf);
                int prefs_persisted = buffer_contains(buf, len, canary) ? 1 : 0;
                free(buf);

                /* 6d. Cache */
                len = pull_sandbox_file("cache/session_cache.tmp", "output\\pulled_tmp\\cache.tmp", &buf);
                int cache_persisted = buffer_contains(buf, len, canary) ? 1 : 0;
                free(buf);

                /* 6e. External app storage */
                len = pull_external_file("output\\pulled_tmp\\ext.dat", &buf);
                int external_persisted = buffer_contains(buf, len, canary) ? 1 : 0;
                free(buf);

                /* 6f. Logcat */
                int logcat_persisted = check_logcat_canary(canary);

                printf("alive=%d onDestroy=%d clean=%.2fms | F=%d SQL=%d Carve=%d P=%d C=%d E=%d L=%d\n",
                       process_alive, on_destroy_ran, t_cleanup_ms,
                       file_persisted, db_sql_persisted, db_carved_persisted,
                       prefs_persisted, cache_persisted, external_persisted, logcat_persisted);

                fprintf(fcsv,
                        "%d,%s,%s,%s,%s,%s,%d,%s,%d,%s,%d,%s,%ld,%d,%d,%d,%.3f,%.3f,%.3f,%d,"
                        "%d,%d,%d,%d,%d,%d,%d,%.4f,%.4f,COMPLETED\n",
                        run_id, operator_name, device_tag, model, android_ver, api_level,
                        (int)cfg, config_to_string(cfg), (int)em, exit_mode_to_string(em), r,
                        canary, recorded_pid, process_alive, on_stop_ran, on_destroy_ran,
                        t_launch_ms, t_setup_ms, t_cleanup_ms, pos_ctrl,
                        file_persisted, db_sql_persisted, db_carved_persisted, prefs_persisted,
                        cache_persisted, external_persisted, logcat_persisted,
                        entropy_db, entropy_file);
                fflush(fcsv);
            }
        }
    }

    fclose(fcsv);
    printf("\n====================================================================\n");
    printf("[COMPLETED] %d real-APK trials saved to %s\n", total_runs, out_csv);
    printf("====================================================================\n");
    return 0;
}
