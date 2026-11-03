"""Exercise private operations selection preparation before publication."""
from pathlib import Path
import subprocess


def test_operations_preparation_keeps_running_selection(tmp_path):
    root = Path(__file__).resolve().parents[1]
    text = (root / 'kernel/kernel/ebpfos/operations.c').read_text()
    start = text.index('int bpf_operations_global_prepare(')
    body = text[start:text.index('static struct ebpfos_operations *operations_find(', start)]
    source = tmp_path / 'prepare.c'
    source.write_text(r'''#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <errno.h>
struct bpf_operations_set {int refs;};
struct bpf_operations_global_update {struct bpf_operations_set *before,*after;};
static struct bpf_operations_set *global_operations;
static bool fail;
#define rcu_dereference_protected(p,c) ((void)(c),(p))
#define rcu_assign_pointer(p,v) ((p)=(v))
#define IS_ERR(p) ((uintptr_t)(p)>(uintptr_t)-4096)
#define PTR_ERR(p) ((int)(intptr_t)(p))
static struct bpf_operations_set *bpf_operations_set_get(struct bpf_operations_set *set)
{ if(set){assert(set->refs>0);++set->refs;} return set; }
static void bpf_operations_set_put(struct bpf_operations_set *set)
{ if(set){assert(set->refs>0);--set->refs;} }
static struct bpf_operations_set *bpf_operations_compose(struct bpf_operations_set *active,
 struct bpf_operations_set *next,struct bpf_operations_set *old)
{ assert(active==old);return fail?(void *)(intptr_t)-EINVAL:bpf_operations_set_get(next); }
''' + body + r'''
int main(void)
{
 struct bpf_operations_set old={1},next={1};
 struct bpf_operations_global_update update;
 global_operations=&old;
 assert(!bpf_operations_global_prepare(&update,&next,&old));
 assert(global_operations==&old && update.before==&old && update.after==&next);
 assert(old.refs==2 && next.refs==2);
 /* Abandoning an unpublished candidate leaves the running selection intact. */
 bpf_operations_global_release(&update);
 assert(global_operations==&old && old.refs==1 && next.refs==1);
 fail=true;
 assert(bpf_operations_global_prepare(&update,&next,&old)==-EINVAL);
 assert(!update.before && !update.after && global_operations==&old);
 assert(old.refs==1 && next.refs==1);
 fail=false;
 assert(!bpf_operations_global_prepare(&update,&next,&old));
 assert(global_operations==&old);
 bpf_operations_global_publish(&update);
 assert(global_operations==&next && old.refs==1 && next.refs==3);
 bpf_operations_global_release(&update);
 assert(global_operations==&next && old.refs==0 && next.refs==2);
 return 0;
}
''')
    binary = tmp_path / 'prepare'
    subprocess.run(['clang-18', '-std=gnu11', '-O2', '-Wall', '-Wextra', '-Werror',
                    source, '-o', binary], check=True)
    subprocess.run([binary], check=True)
