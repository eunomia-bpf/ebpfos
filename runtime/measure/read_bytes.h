/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_MEASURE_READ_BYTES_H
#define RT_MEASURE_READ_BYTES_H
#include <string.h>
#include <unistd.h>
/* Shared byte-checked pread primitive for reference and scoped workloads. */
static inline int measure_pread_matches(int fd, void *actual, const void *expected,
                                      size_t bytes, off_t offset)
{
 return pread(fd, actual, bytes, offset) == (ssize_t)bytes &&
        !memcmp(actual, expected, bytes);
}
#endif
