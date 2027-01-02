// Single-symbol C11 filesystem capacity shim for Clot `StorageInfo.Host` (ADR-010 / Issue #3).
// Wraps `statvfs` (POSIX) and `GetDiskFreeSpaceExW` (Windows).
// Guarantees: zero dynamic allocation, zero global mutable state, zero process/shell execution,
// strict NULL/length/embedded-NUL rejection, and overflow-checked byte multiplication.

#if defined(_WIN32)
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#include <windows.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
// Omit <wchar.h> (pulls in Clang <intrin.h> __asm__ on MSVC x86; see Blood PR #13413).
#else
#include <errno.h>
#include <limits.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <sys/statvfs.h>
#endif

#if !defined(_WIN32)
#if defined(PATH_MAX) && PATH_MAX >= 4096
#define CLOT_PATH_BUF_CAP PATH_MAX
#else
#define CLOT_PATH_BUF_CAP 4096u
#endif

static int32_t clot_mul_u64(uint64_t a, uint64_t b, uint64_t *out) {
    if (b != 0u && a > UINT64_MAX / b) {
        return EOVERFLOW;
    }
    *out = a * b;
    return 0;
}
#endif

// Query total, free, and caller-available byte counts for the filesystem containing `path_utf8`.
// Returns 0 on success (writing all three outputs) or a non-zero errno / Win32 error code on failure.
int32_t clot_disk_space(
    const uint8_t *path_utf8,
    size_t path_len,
    uint64_t *total_bytes,
    uint64_t *free_bytes,
    uint64_t *available_bytes
) {
    if (path_utf8 == NULL || total_bytes == NULL || free_bytes == NULL || available_bytes == NULL) {
#if defined(_WIN32)
        return (int32_t)ERROR_INVALID_PARAMETER;
#else
        return EINVAL;
#endif
    }

    *total_bytes = 0u;
    *free_bytes = 0u;
    *available_bytes = 0u;

    if (path_len == 0u) {
#if defined(_WIN32)
        return (int32_t)ERROR_INVALID_PARAMETER;
#else
        return EINVAL;
#endif
    }

    // Reject embedded NUL bytes strictly before passing to OS APIs.
    if (memchr(path_utf8, 0, path_len) != NULL) {
#if defined(_WIN32)
        return (int32_t)ERROR_INVALID_NAME;
#else
        return EINVAL;
#endif
    }

#if defined(_WIN32)
    // Bounded stack UTF-16 buffer (8 KiB) avoids heap allocation and supports long/UNC/`\\?\` paths.
    // Max 3 UTF-8 bytes per BMP UTF-16 code unit (4-byte supplementary planes emit 2 UTF-16 code
    // units = 2:1); MultiByteToWideChar enforces the exact CLOT_WPATH_BUF_CAP - 1 output bound.
    enum { CLOT_WPATH_BUF_CAP = 4096 };
    if (path_len > (size_t)(CLOT_WPATH_BUF_CAP - 1) * 3u) {
        return (int32_t)ERROR_FILENAME_EXCED_RANGE;
    }

    wchar_t wpath[CLOT_WPATH_BUF_CAP];
    int wlen = MultiByteToWideChar(
        CP_UTF8,
        MB_ERR_INVALID_CHARS,
        (const char *)path_utf8,
        (int)path_len,
        wpath,
        CLOT_WPATH_BUF_CAP - 1
    );
    if (wlen <= 0) {
        DWORD err = GetLastError();
        return (err != 0u && err <= 0x7FFFFFFFu) ? (int32_t)err : (int32_t)ERROR_NO_UNICODE_TRANSLATION;
    }
    wpath[wlen] = L'\0';

    ULARGE_INTEGER avail;
    ULARGE_INTEGER total;
    ULARGE_INTEGER free_space;
    memset(&avail, 0, sizeof(avail));
    memset(&total, 0, sizeof(total));
    memset(&free_space, 0, sizeof(free_space));
    if (!GetDiskFreeSpaceExW(wpath, &avail, &total, &free_space)) {
        DWORD err = GetLastError();
        return (err != 0u && err <= 0x7FFFFFFFu) ? (int32_t)err : (int32_t)ERROR_GEN_FAILURE;
    }

    *total_bytes = (uint64_t)total.QuadPart;
    *free_bytes = (uint64_t)free_space.QuadPart;
    *available_bytes = (uint64_t)avail.QuadPart;
    return 0;
#else
    if (path_len >= (size_t)CLOT_PATH_BUF_CAP) {
        return ENAMETOOLONG;
    }

    char path_buf[CLOT_PATH_BUF_CAP];
    memcpy(path_buf, path_utf8, path_len);
    path_buf[path_len] = '\0';

    struct statvfs st;
    int rc = 0;
    do {
        rc = statvfs(path_buf, &st);
    } while (rc != 0 && errno == EINTR);
    if (rc != 0) {
        int err = errno;
        return err != 0 ? err : EIO;
    }

    uint64_t unit = st.f_frsize != 0u ? (uint64_t)st.f_frsize : (uint64_t)st.f_bsize;
    if (unit == 0u) {
        return EIO;
    }

    uint64_t total = 0u;
    uint64_t free_space = 0u;
    uint64_t avail = 0u;
    int32_t mrc = clot_mul_u64((uint64_t)st.f_blocks, unit, &total);
    if (mrc != 0) {
        return mrc;
    }
    mrc = clot_mul_u64((uint64_t)st.f_bfree, unit, &free_space);
    if (mrc != 0) {
        return mrc;
    }
    mrc = clot_mul_u64((uint64_t)st.f_bavail, unit, &avail);
    if (mrc != 0) {
        return mrc;
    }

    *total_bytes = total;
    *free_bytes = free_space;
    *available_bytes = avail;
    return 0;
#endif
}
