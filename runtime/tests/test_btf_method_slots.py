"""Resolve real BTF storage paths without interface names or owner hooks."""
from pathlib import Path
import subprocess

from tests.toolchain import libbpf

ROOT = Path(__file__).resolve().parents[2]


def test_nested_method_paths(tmp_path):
    types = tmp_path / 'types.h'
    types.write_text('''
typedef long (*method)(long);
struct nested { method callbacks[2][3]; };
union alternatives { method first; void (*second)(void); };
struct root {
 unsigned flags;
 struct nested nested[2];
 union alternatives choice;
 const struct nested *table;
};
struct anonymous { union { method cb; long number; }; };
struct __attribute__((packed)) packed { char prefix; method cb; };
''')
    source = tmp_path / 'types.c'
    source.write_text('#include "types.h"\nstruct root root, roots[2];\n'
                      'method global_callback;struct anonymous anon;struct packed packed;\n')
    image = tmp_path / 'types.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', source,
                    '-o', image], check=True)
    check = tmp_path / 'check.c'
    check.write_text(r'''
#include <assert.h>
#include <stddef.h>
#include <bpf/libbpf.h>
#include "btf_slots.h"
#include "types.h"
static struct btf *types;
static unsigned variable(const char *name) {
 int id = btf__find_by_name_kind(types, name, BTF_KIND_VAR);assert(id > 0);
 return btf__type_by_id(types, id)->type;
}
static void slot(unsigned root, const char *path, unsigned expected) {
 unsigned at = ~0U;assert(!rt_btf_method_slot(types, root, path, &at));
 assert(at == expected);
}
int main(int argc, char **argv) {
 assert(argc == 2);types = btf__parse(argv[1], 0);assert(!libbpf_get_error(types));
 unsigned root = variable("root"), ignored;
 slot(root, "nested[1].callbacks[1][2]", offsetof(struct root, nested[1].callbacks[1][2]));
 slot(root, "nested.1.callbacks.1.2", offsetof(struct root, nested[1].callbacks[1][2]));
 slot(root, "1[1].0[1][2]", offsetof(struct root, nested[1].callbacks[1][2]));
 slot(root, "choice.first", offsetof(struct root, choice.first));
 slot(root, "choice.second", offsetof(struct root, choice.second));
 slot(variable("roots"), "[1].nested[0].callbacks[0][1]",
      sizeof(struct root) + offsetof(struct root, nested[0].callbacks[0][1]));
 slot(variable("global_callback"), "", 0);
 slot(variable("anon"), "@0.cb", offsetof(struct anonymous, cb));
 slot(variable("packed"), "cb", offsetof(struct packed, cb));
 assert(rt_btf_method_slot(types, root, "nested[2].callbacks[0][0]", &ignored) == -ERANGE);
 assert(rt_btf_method_slot(types, root, "nested[0].callbacks[2][0]", &ignored) == -ERANGE);
 assert(rt_btf_method_slot(types, root, "nested[4294967296].callbacks[0][0]", &ignored) == -EINVAL);
 const char *bad[] = {"flags", "table.callbacks[0][0]", "missing", "nested[]",
  "nested[-1]", "nested[1", "nested[1]callbacks[0][0]", "choice.", ".choice.first",
  "nested.1].callbacks[0][0]", "nested[1]].callbacks[0][0]"};
 for (unsigned i = 0; i < sizeof(bad)/sizeof(*bad); ++i)
  assert(rt_btf_method_slot(types, root, bad[i], &ignored) < 0);
 btf__free(types);return 0;
}
''')
    executable = tmp_path / 'check'
    library = libbpf()
    subprocess.run(['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', check,
                    '-I' + str(ROOT / 'runtime/link'),
                    '-I' + str(ROOT / 'kernel/tools/lib'),
                    '-I' + str(library.parent.parent / 'uapi'), library,
                    '-lelf', '-lz', '-lzstd', '-o', executable], check=True)
    subprocess.run([executable, image], check=True)
