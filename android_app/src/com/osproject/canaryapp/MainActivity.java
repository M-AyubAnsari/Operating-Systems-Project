package com.osproject.canaryapp;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.os.Build;
import android.os.Bundle;
import android.os.Process;
import android.system.Os;
import android.system.OsConstants;
import android.util.Log;
import android.widget.TextView;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.RandomAccessFile;
import java.nio.charset.StandardCharsets;

public class MainActivity extends Activity {

    private static final String TAG_HARNESS = "CANARY_HARNESS";
    private static final String TAG_TELEMETRY = "CANARY_TELEMETRY";
    private static final String ACTION_CRASH = "com.osproject.canaryapp.TRIGGER_CRASH";

    public static final int CONFIG_BASELINE = 0;
    public static final int CONFIG_NO_LOGGING = 1;
    public static final int CONFIG_PLAIN_CLEANUP = 2;
    public static final int CONFIG_SECURE_WIPE = 3;

    private int currentConfig = CONFIG_BASELINE;
    private String currentCanary = "CANARY_DEFAULT_TEST_TOKEN";
    private TextView statusView;
    private boolean receiverRegistered = false;

    private final BroadcastReceiver crashReceiver = new BroadcastReceiver() {
        @Override
        public void onReceive(Context context, Intent intent) {
            Log.i(TAG_TELEMETRY, "CRASH_SIGNAL_RECEIVED pid=" + Process.myPid());
            try {
                Os.kill(Process.myPid(), OsConstants.SIGSEGV);
            } catch (Exception e) {
                Process.killProcess(Process.myPid());
            }
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        statusView = new TextView(this);
        statusView.setPadding(40, 80, 40, 40);
        statusView.setTextSize(16f);
        setContentView(statusView);

        IntentFilter filter = new IntentFilter(ACTION_CRASH);
        if (Build.VERSION.SDK_INT >= 33) {
            registerReceiver(crashReceiver, filter, Context.RECEIVER_EXPORTED);
        } else {
            registerReceiver(crashReceiver, filter);
        }
        receiverRegistered = true;

        handleIntent(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleIntent(intent);
    }

    private void handleIntent(Intent intent) {
        if (intent != null) {
            currentConfig = intent.getIntExtra("config", CONFIG_BASELINE);
            String c = intent.getStringExtra("canary");
            if (c != null && !c.isEmpty()) {
                currentCanary = c;
            }
        }

        long t0 = System.nanoTime();
        boolean ok = populateCanaryAcrossLayers(currentConfig, currentCanary);
        long t1 = System.nanoTime();
        double setupMs = (t1 - t0) / 1_000_000.0;

        int pid = Process.myPid();
        Log.i(TAG_TELEMETRY, String.format(
                "SETUP_DONE pid=%d config=%d setup_ms=%.3f init=%d",
                pid, currentConfig, setupMs, ok ? 1 : 0));

        statusView.setText("CanaryHarness Active\nPID: " + pid
                + "\nConfig: " + currentConfig
                + "\nSetup: " + String.format("%.3f ms", setupMs)
                + "\nPositive Control: " + (ok ? "PASSED" : "FAILED"));
    }

    private boolean populateCanaryAcrossLayers(int cfg, String canary) {
        boolean s1 = writeInternalFile(canary);
        boolean s2 = writeSqliteDb(canary);
        boolean s3 = writeSharedPrefs(canary);
        boolean s4 = writeCacheFile(canary);
        boolean s5 = writeExternalFile(canary);

        if (cfg == CONFIG_BASELINE) {
            Log.d(TAG_HARNESS, "DEBUG: Stored active session canary token: " + canary);
        }

        /* Positive control: verify all 5 storage artifacts actually contain the canary */
        boolean v1 = fileContains(new File(getFilesDir(), "sensitive_vault.txt"), canary);
        boolean v2 = dbContains(canary);
        boolean v3 = fileContains(getSharedPrefsFile(), canary);
        boolean v4 = fileContains(new File(getCacheDir(), "session_cache.tmp"), canary);
        File extDir = getExternalFilesDir(null);
        boolean v5 = extDir != null && fileContains(new File(extDir, "backup_token.dat"), canary);

        return s1 && s2 && s3 && s4 && s5 && v1 && v2 && v3 && v4 && v5;
    }

    private boolean writeInternalFile(String canary) {
        try {
            File f = new File(getFilesDir(), "sensitive_vault.txt");
            try (FileOutputStream fos = new FileOutputStream(f)) {
                String content = "AUTH_TOKEN=" + canary + "\nISSUED_AT=" + (System.currentTimeMillis() / 1000L) + "\nEXPIRY=3600\n";
                fos.write(content.getBytes(StandardCharsets.UTF_8));
                fos.getFD().sync();
            }
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private boolean writeSqliteDb(String canary) {
        SQLiteDatabase db = null;
        try {
            db = openOrCreateDatabase("canary_store.db", MODE_PRIVATE, null);
            db.rawQuery("PRAGMA journal_mode = DELETE;", null).close();
            db.execSQL("CREATE TABLE IF NOT EXISTS secrets (id INTEGER PRIMARY KEY, category TEXT, secret_token TEXT, created_at INTEGER);");
            db.execSQL("INSERT OR REPLACE INTO secrets (id, category, secret_token, created_at) VALUES (1, 'user_session_credential', ?, ?);",
                    new Object[]{canary, System.currentTimeMillis() / 1000L});
            return true;
        } catch (Exception e) {
            return false;
        } finally {
            if (db != null) db.close();
        }
    }

    private boolean writeSharedPrefs(String canary) {
        SharedPreferences prefs = getSharedPreferences("canary_prefs", MODE_PRIVATE);
        return prefs.edit()
                .putString("session_auth_canary", canary)
                .putBoolean("is_authenticated", true)
                .putInt("user_id", 4092)
                .commit();
    }

    private boolean writeCacheFile(String canary) {
        try {
            File f = new File(getCacheDir(), "session_cache.tmp");
            try (FileOutputStream fos = new FileOutputStream(f)) {
                String content = "CACHE_SNAPSHOT_KEY=" + canary + ";VALID=1;CHECKSUM=849204\n";
                fos.write(content.getBytes(StandardCharsets.UTF_8));
                fos.getFD().sync();
            }
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private boolean writeExternalFile(String canary) {
        try {
            File extDir = getExternalFilesDir(null);
            if (extDir == null) return false;
            File f = new File(extDir, "backup_token.dat");
            try (FileOutputStream fos = new FileOutputStream(f)) {
                String content = "EXTERNAL_OFFLINE_BACKUP_CANARY: " + canary + "\n";
                fos.write(content.getBytes(StandardCharsets.UTF_8));
                fos.getFD().sync();
            }
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private File getSharedPrefsFile() {
        return new File(getApplicationInfo().dataDir + "/shared_prefs/canary_prefs.xml");
    }

    private boolean fileContains(File f, String needle) {
        if (f == null || !f.exists()) return false;
        try (FileInputStream fis = new FileInputStream(f)) {
            byte[] data = new byte[(int) f.length()];
            int read = fis.read(data);
            if (read <= 0) return false;
            return new String(data, 0, read, StandardCharsets.UTF_8).contains(needle);
        } catch (Exception e) {
            return false;
        }
    }

    private boolean dbContains(String needle) {
        SQLiteDatabase db = null;
        Cursor c = null;
        try {
            File dbFile = getDatabasePath("canary_store.db");
            if (!dbFile.exists()) return false;
            db = SQLiteDatabase.openDatabase(dbFile.getAbsolutePath(), null, SQLiteDatabase.OPEN_READONLY);
            c = db.rawQuery("SELECT secret_token FROM secrets WHERE id=1;", null);
            if (c.moveToFirst()) {
                return needle.equals(c.getString(0));
            }
            return false;
        } catch (Exception e) {
            return false;
        } finally {
            if (c != null) c.close();
            if (db != null) db.close();
        }
    }

    private void performPlainCleanup() {
        SQLiteDatabase db = null;
        try {
            File dbFile = getDatabasePath("canary_store.db");
            if (dbFile.exists()) {
                db = SQLiteDatabase.openDatabase(dbFile.getAbsolutePath(), null, SQLiteDatabase.OPEN_READWRITE);
                db.rawQuery("PRAGMA secure_delete = OFF;", null).close();
                db.execSQL("DELETE FROM secrets WHERE id=1;");
            }
        } catch (Exception ignored) {
        } finally {
            if (db != null) db.close();
        }

        new File(getFilesDir(), "sensitive_vault.txt").delete();
        getSharedPrefsFile().delete();
        new File(getCacheDir(), "session_cache.tmp").delete();
        File extDir = getExternalFilesDir(null);
        if (extDir != null) {
            new File(extDir, "backup_token.dat").delete();
        }
    }

    private boolean secureWipeFile(File f) {
        if (f == null || !f.exists()) return false;
        try {
            long len = f.length();
            if (len > 0) {
                try (RandomAccessFile raf = new RandomAccessFile(f, "rw")) {
                    raf.seek(0);
                    byte[] zeros = new byte[(int) Math.min(len, 4096)];
                    long remaining = len;
                    while (remaining > 0) {
                        int chunk = (int) Math.min(remaining, zeros.length);
                        raf.write(zeros, 0, chunk);
                        remaining -= chunk;
                    }
                    raf.getFD().sync();
                }
            }
            return f.delete();
        } catch (Exception e) {
            return f.delete();
        }
    }

    private void performSecureWipe() {
        SQLiteDatabase db = null;
        try {
            File dbFile = getDatabasePath("canary_store.db");
            if (dbFile.exists()) {
                db = SQLiteDatabase.openDatabase(dbFile.getAbsolutePath(), null, SQLiteDatabase.OPEN_READWRITE);
                db.rawQuery("PRAGMA secure_delete = ON;", null).close();
                db.execSQL("DELETE FROM secrets;");
                db.execSQL("VACUUM;");
            }
        } catch (Exception ignored) {
        } finally {
            if (db != null) db.close();
        }
        /* Keep the vacuumed canary_store.db on disk so forensic_carver can verify 0 recoverable bytes */
        secureWipeFile(new File(getFilesDir(), "sensitive_vault.txt"));
        secureWipeFile(getSharedPrefsFile());
        secureWipeFile(new File(getCacheDir(), "session_cache.tmp"));
        File extDir = getExternalFilesDir(null);
        if (extDir != null) {
            secureWipeFile(new File(extDir, "backup_token.dat"));
        }
    }

    @Override
    protected void onStop() {
        super.onStop();
        Log.i(TAG_TELEMETRY, "ON_STOP pid=" + Process.myPid());
    }

    @Override
    protected void onDestroy() {
        if (receiverRegistered) {
            try {
                unregisterReceiver(crashReceiver);
            } catch (Exception ignored) {}
            receiverRegistered = false;
        }

        double cleanupMs = 0.0;
        if (currentConfig == CONFIG_PLAIN_CLEANUP) {
            long tc0 = System.nanoTime();
            performPlainCleanup();
            cleanupMs = (System.nanoTime() - tc0) / 1_000_000.0;
        } else if (currentConfig == CONFIG_SECURE_WIPE) {
            long tc0 = System.nanoTime();
            performSecureWipe();
            cleanupMs = (System.nanoTime() - tc0) / 1_000_000.0;
        }

        Log.i(TAG_TELEMETRY, String.format(
                "ON_DESTROY pid=%d config=%d cleanup_ms=%.3f",
                Process.myPid(), currentConfig, cleanupMs));

        super.onDestroy();
    }
}
