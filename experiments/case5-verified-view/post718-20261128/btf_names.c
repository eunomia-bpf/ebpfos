// SPDX-License-Identifier: GPL-2.0
/* Focused BTF_LOAD payloads from bed1986a1932 prog_tests/btf.c:
 * union ?foo (accepted), FWD __\7skb (Invalid name), plus a plain control.
 * This executes the upstream BTF-load assertions, not the full test_progs suite.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

static int check(const char *label, const char *strings, size_t length,
                 int with_int, int expected)
{
    unsigned char raw[256] = {0};
    struct btf_header *h = (void *)raw;
    uint32_t *types = (void *)(raw + sizeof(*h));
    char log[4096] = {0};
    union bpf_attr attr = {0};
    unsigned n = 0;
    h->magic = BTF_MAGIC;
    h->version = BTF_VERSION;
    h->hdr_len = sizeof(*h);
    if (with_int) {
        types[n++] = 0;
        types[n++] = BTF_KIND_INT << 24;
        types[n++] = 4;
        types[n++] = (BTF_INT_SIGNED << 24) | 32;
    }
    types[n++] = 1;
    types[n++] = (BTF_KIND_FWD << 24) | (with_int ? 0 : 1U << 31);
    types[n++] = 0;
    h->type_len = n * sizeof(*types);
    h->str_off = h->type_len;
    h->str_len = length;
    memcpy(raw + sizeof(*h) + h->str_off, strings, length);
    attr.btf = (uintptr_t)raw;
    attr.btf_size = sizeof(*h) + h->type_len + length;
    attr.btf_log_buf = (uintptr_t)log;
    attr.btf_log_size = sizeof(log);
    attr.btf_log_level = 1;
    int fd = syscall(__NR_bpf, BPF_BTF_LOAD, &attr, sizeof(attr));
    int saved_errno = fd < 0 ? errno : 0;
    int pass = expected ? fd >= 0 : fd < 0 && strstr(log, "Invalid name");
    printf("CASE %s load_rc=%d errno=%d expected_load=%d pass=%d\n",
           label, fd < 0 ? -1 : 0, saved_errno, expected, pass);
    if (!pass) printf("%s\n", log);
    if (fd >= 0) close(fd);
    return !pass;
}

int main(void)
{
    int failed = 0;
    failed += check("plain_control", "\0foo", sizeof("\0foo"), 0, 1);
    failed += check("upstream_question_foo", "\0?foo", sizeof("\0?foo"), 0, 1);
    failed += check("upstream_nonprintable_fwd", "\0__\7skb", sizeof("\0__\7skb"), 1, 0);
    printf("SUMMARY passed=%d failed=%d\n", 3 - failed, failed);
    return failed != 0;
}
