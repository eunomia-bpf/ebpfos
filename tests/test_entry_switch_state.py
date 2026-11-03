"""Exercise the actual cold generation-state helper with a patch backend stub."""
from pathlib import Path
import subprocess


def test_entry_switch_stale_and_failed_publication(tmp_path):
    root = Path(__file__).resolve().parents[1]
    implementation = (root / 'kernel/kernel/ebpfos/function_entries.c').read_text()
    start = implementation.index('static int entry_switch(')
    body = implementation[start:implementation.index('\nstatic void entry_free(', start)]
    source = tmp_path / 'switch.c'
    source.write_text(r'''#include <assert.h>
#include <stdbool.h>
#include <errno.h>
struct entry_set {bool poisoned; unsigned active;};
static unsigned applied;
static int patch_error;
static struct entry_set *entry_generation(struct entry_set *set, unsigned id)
{ return id == 1 || id == 2 ? set : 0; }
static int entry_apply(struct entry_set *set, unsigned from, unsigned to)
{ (void)set; (void)from; (void)to; ++applied; return patch_error; }
''' + body + r'''
int main(void)
{
    struct entry_set set = {.active=1};
    assert(!entry_switch(&set, 1, 2) && set.active == 2 && applied == 1);
    assert(entry_switch(&set, 1, 2) == -ESTALE && applied == 1);
    assert(!entry_switch(&set, 2, 2) && applied == 1);
    patch_error = -EBUSY;
    assert(entry_switch(&set, 2, 1) == -EBUSY);
    assert(set.active == 2 && applied == 2);
    assert(entry_switch(&set, 2, 3) == -ESTALE && applied == 2);
    set.poisoned = true;
    assert(entry_switch(&set, 2, 1) == -EUCLEAN && applied == 2);
    return 0;
}
''')
    program = tmp_path / 'switch'
    subprocess.run(['clang-18', '-std=gnu11', '-O2', '-Wall', '-Wextra', '-Werror',
                    str(source), '-o', str(program)], check=True)
    subprocess.run([program], check=True)
