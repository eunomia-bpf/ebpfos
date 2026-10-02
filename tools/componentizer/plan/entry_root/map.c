/* Diagnostic, initialized compat-state root for one pointer parameter. */
#define SEC(name) __attribute__((section(name), used))
#define __uint(name, value) int (*name)[value]
#define __type(name, value) typeof(value) *name

#ifndef P_ROOT_BYTES
#error P_ROOT_BYTES must cover the source argument's accessed byte extent
#endif

struct p_root_value {
  unsigned char bytes[P_ROOT_BYTES];
};

struct {
  __uint(type, 2); /* BPF_MAP_TYPE_ARRAY */
  __uint(max_entries, 1);
  __type(key, int);
  __type(value, struct p_root_value);
} p_entry_root SEC(".maps");
