#!/usr/bin/env python3
"""Exercise the emitted record's native C ABI and ELF retention (host only)."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='r-native-registry-') as directory:
        root = Path(directory)
        suffix = hashlib.sha256(b'root').hexdigest()[:12]
        source = root / 'fixture.ll'
        source.write_text(f'''
target triple = "x86_64-unknown-linux-gnu"
@ebpfos_slot_{suffix} = global ptr null
@ebpfos_compiled_{suffix} = global i64 37
@ebpfos_fallback_{suffix} = global i64 19
@ebpfos_native_btf_id_{suffix} = global i32 5
define i64 @root(ptr %argument, i64 %value) !ebpfos.route.native_binding !0 {{
  ret i64 %value
}}
!0 = !{{i64 1, !"export", !"root", i64 123}}
''')
        ir, obj = root / 'registry.bc', root / 'registry.o'
        subprocess.run(['opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                        '-passes=ebpfos-route-native-registry,verify', source, '-o', ir], check=True)
        subprocess.run(['llc', '-filetype=obj', ir, '-o', obj], check=True)
        weak_source = root / 'weak.ll'
        weak_source.write_text(source.read_text().replace('= global', '= weak global')
                               .replace('define i64', 'define weak i64').replace('i64 37', 'i64 137'))
        weak_ir, weak_obj = root / 'weak.bc', root / 'weak.o'
        subprocess.run(['opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                        '-passes=ebpfos-route-native-registry,verify', weak_source, '-o', weak_ir], check=True)
        subprocess.run(['llc', '-filetype=obj', weak_ir, '-o', weak_obj], check=True)
        owner = root / 'owner.c'
        owner.write_text('''
#include <stdint.h>
#include <string.h>
struct binding {
  const char *name; void **slot; uint64_t *compiled, *fallback;
  uint32_t *native_id; uint64_t role;
};
extern const struct binding __start_ebpfos_native_bindings[], __stop_ebpfos_native_bindings[];
extern uint64_t root(void *, uint64_t);
int main(void) {
  const struct binding *p = __start_ebpfos_native_bindings;
  if (__stop_ebpfos_native_bindings - p != 1 || sizeof(*p) != 48) return 1;
  if (strcmp(p->name, "root") || *p->slot || *p->compiled != 37 ||
      *p->fallback != 19 || *p->native_id != 5 || p->role != 123) return 2;
  return root((void *)1, UINT64_C(0xfedcba9876543210)) != UINT64_C(0xfedcba9876543210);
}
''')
        executable = root / 'owner'
        subprocess.run(['clang', '-no-pie', owner, weak_obj, obj, '-o', executable], check=True)
        subprocess.run([executable], check=True)
        print('PASS native record layout, ELF retention, weak override, 64-bit/pointer ABI unchanged')


if __name__ == '__main__':
    main()
