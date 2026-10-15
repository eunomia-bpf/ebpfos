#!/usr/bin/env python3
"""Exercise the actual L1 cold ABI comparator with synthetic BTF records."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def main():
    source = (ROOT / 'kernel/kernel/ebpfos/function_entries.c').read_text()
    start = source.index('static bool cell_layout(')
    end = source.index('/* Scalar-input globals', start)
    comparator = source[start:end]
    harness = r'''
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
typedef __u32 u32;
#define btf_type_by_id btf__type_by_id
#define btf_name_by_offset btf__name_by_offset
#define btf_type_vlen btf_vlen
#define btf_type_kflag btf_kflag
'''
    harness += comparator
    harness += r'''
struct description { struct btf *btf; unsigned root; };
static struct description make(unsigned variant)
{
 struct btf *b = btf__new_empty();
 int i32 = btf__add_int(b, "int", 4, BTF_INT_SIGNED);
 int i64 = btf__add_int(b, "long", 8, BTF_INT_SIGNED);
 int uint = btf__add_int(b, "unsigned int", 4, 0);
 int ptr = btf__add_ptr(b, 0);
 int argument = variant == 3 ? i64 : ptr;
 if (variant == 4) argument = btf__add_ptr(b, btf__add_const(b, 0));
 if (variant == 8) argument = btf__add_ptr(b, btf__add_volatile(b, 0));
 if (variant == 9) argument = btf__add_ptr(b, btf__add_type_tag(b, "rcu", 0));
 int proto = btf__add_func_proto(b, variant == 1 ? i64 : variant == 7 ? uint : i32);
 btf__add_func_param(b, variant == 10 ? "renamed" : "object", argument);
 if (variant == 2) btf__add_func_param(b, "extra", i32);
 if (variant == 11) btf__add_func_param(b, "", 0);
 ptr = btf__add_ptr(b, proto);
 int root = btf__add_struct(b, "callback_holder", variant == 5 ? 16 : 8);
 btf__add_field(b, "callback", ptr, variant == 6 ? 8 : 0, 0);
 return (struct description){b, root};
}
int main(void)
{
 const char *names[] = {"equal", "return", "arity", "argument", "const",
  "record_size", "field_offset", "signedness", "volatile", "type_tag",
  "parameter_name", "varargs"};
 struct description native = make(0);
 for (unsigned i = 0; i < sizeof(names) / sizeof(names[0]); ++i) {
  struct description other = make(i);
  bool accepted = cell_layout(native.btf, native.root, other.btf, other.root, 0, false);
  bool expected = i == 0 || i == 10;
  printf("%s,%u,%u\n", names[i], accepted, expected);
  if (accepted != expected) return 1;
  btf__free(other.btf);
 }
 btf__free(native.btf);
 return 0;
}
'''
    with tempfile.TemporaryDirectory(prefix='entry-callback-layout-') as tmp:
        tmp = Path(tmp)
        (tmp / 'test.c').write_text(harness)
        subprocess.run(['clang-18', '-O2', '-std=gnu11',
                        '-I', str(ROOT / 'kernel/tools/lib'),
                        '-I', str(ROOT / 'kernel/tools/include/uapi'),
                        str(tmp / 'test.c'), '-l:libbpf.so.1', '-lelf', '-lz',
                        '-o', str(tmp / 'test')], check=True)
        subprocess.run([str(tmp / 'test')], check=True)


if __name__ == '__main__':
    main()
