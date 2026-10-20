/* SPDX-License-Identifier: GPL-2.0-only */
#include "layout_types.h"
#ifndef EBPFOS_LOAD_NATIVE_ORACLE
struct sha224_ctx rt_sha224_owned __attribute__((section(".data.sha.old")))={0};
struct sha224_ctx_v2 rt_sha_new_owned __attribute__((section(".data.sha.new")))={0};
struct sha256_ctx rt_sha256_owned __attribute__((section(".data.sha256")))={0};
struct rt_sha_counters rt_sha_counters __attribute__((section(".data.sha.counts")))={0};
#endif
