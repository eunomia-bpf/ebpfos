/* SPDX-License-Identifier: GPL-2.0-only */
/* A configured source shape absent from the discovery guest's native BTF. */
struct l9_source_only {
 void (*callback)(struct l9_source_only *);
 void (*callbacks[2][3])(struct l9_source_only *);
};
struct l9_source_only l9_source_object;
struct l9_source_only l9_source_objects[2];
static volatile long source_value;
static __attribute__((always_inline)) inline long l9_source_private(long value)
{ return value + source_value; }
long l9_source_entry(long value) { return l9_source_private(value) + 3; }
long l9_source_other(long value) { return l9_source_private(value); }
