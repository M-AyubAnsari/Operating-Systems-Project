#include <jni.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <stdlib.h>
#include <string.h>

/*
 * Real native SIGSEGV crash trigger inside the Android app process.
 * Dereferencing a null pointer forces an immediate kernel SIGSEGV,
 * testing whether Android's onDestroy() lifecycle callback runs on crash.
 */
JNIEXPORT void JNICALL
Java_com_osproject_canaryapp_MainActivity_nativeTriggerCrash(JNIEnv *env, jobject thiz) {
    (void)env;
    (void)thiz;
    volatile int *bad_ptr = (volatile int *)0;
    *bad_ptr = 0xDEADBEEF;
}

/*
 * POSIX-level secure file wipe:
 * Overwrites file contents with 0x00 bytes, forces fsync() to flash, then unlinks.
 */
JNIEXPORT jboolean JNICALL
Java_com_osproject_canaryapp_MainActivity_nativeSecureWipeFile(JNIEnv *env, jobject thiz, jstring jpath) {
    (void)thiz;
    if (!jpath) return JNI_FALSE;

    const char *path = (*env)->GetStringUTFChars(env, jpath, NULL);
    if (!path) return JNI_FALSE;

    int fd = open(path, O_RDWR);
    if (fd >= 0) {
        struct stat st;
        if (fstat(fd, &st) == 0 && st.st_size > 0) {
            unsigned char *zeros = (unsigned char *)calloc(1, (size_t)st.st_size);
            if (zeros) {
                lseek(fd, 0, SEEK_SET);
                ssize_t written = 0;
                while (written < st.st_size) {
                    ssize_t w = write(fd, zeros + written, (size_t)(st.st_size - written));
                    if (w <= 0) break;
                    written += w;
                }
                fsync(fd);
                free(zeros);
            }
        }
        close(fd);
    }

    int rc = unlink(path);
    (*env)->ReleaseStringUTFChars(env, jpath, path);
    return (rc == 0) ? JNI_TRUE : JNI_FALSE;
}
