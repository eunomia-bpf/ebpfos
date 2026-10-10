#!/usr/bin/env python3
"""Generate private per-owner timing collectors for LLVM call instrumentation."""


def collectors(members, target, capacity=4096):
    code = ["#define LK_UINT(n,v) int (*n)[v]", "#define LK_TYPE(n,v) v *n",
            "struct lk_sample { unsigned long long elapsed, control; };",
            "static void *(*lk_lookup)(void *, const void *) = (void *)1;"]
    records = []
    for index, owner in enumerate(members):
        count, samples, sink = f"lk_tc{index}", f"lk_ts{index}", f"lk_collect_{owner}"
        for name, entries, value in ((count, 1, 'unsigned long long'),
                                     (samples, capacity, 'struct lk_sample')):
            code += [f"struct {{ LK_UINT(type, 6); LK_UINT(max_entries, {entries});",
                     f" LK_TYPE(key, unsigned int); LK_TYPE(value, {value}); }}",
                     f'{name} __attribute__((section(".maps"), used));']
        code += [f"__attribute__((noinline)) void {sink}(unsigned long long elapsed, unsigned long long control)",
                 "{", " unsigned int zero = 0;",
                 f" unsigned long long *count = lk_lookup(&{count}, &zero);",
                 " if (!count) return;", " unsigned long long index = *count;",
                 f" if (index < {capacity}) {{", "  unsigned int key = index;",
                 f"  struct lk_sample *sample = lk_lookup(&{samples}, &key);",
                 "  if (sample) { sample->elapsed = elapsed; sample->control = control; }", " }",
                 " __sync_fetch_and_add(count, 1);", "}"]
        records.append({'owner': owner, 'target': target, 'count_map': count,
                        'sample_map': samples, 'collector': sink, 'capacity': capacity})
    return '\n'.join(code), records
