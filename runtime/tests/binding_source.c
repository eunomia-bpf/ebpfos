/* SPDX-License-Identifier: GPL-2.0-only */
/* A configured source shape absent from the discovery guest's native BTF. */
struct l9_source_only { void (*callback)(struct l9_source_only *); };
struct l9_source_only l9_source_object;
long l9_source_entry(long value) { return value + 3; }
