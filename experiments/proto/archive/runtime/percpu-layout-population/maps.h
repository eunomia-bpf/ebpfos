/* SPDX-License-Identifier: GPL-2.0-only */
struct state_map { int (*type)[BPF_MAP_TYPE_PERCPU_ARRAY]; int (*max_entries)[1]; __u32 *key; struct shared_state *value; };
struct report_map { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; __u32 *key; struct observations *value; };
struct state_map state __attribute__((section(".maps")));
struct report_map report __attribute__((section(".maps")));
static void *(*lookup)(void *, const void *) = (void *(*)(void *, const void *))BPF_FUNC_map_lookup_elem;

static void *(*lookup_cpu)(void *, const void *, __u32) = (void *(*)(void *, const void *, __u32))BPF_FUNC_map_lookup_percpu_elem;
