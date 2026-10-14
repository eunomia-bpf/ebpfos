#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the actual registry allocation function with host allocation stubs.

Kernel boot remains the registration acceptance check. These controls isolate
overflow, allocation failure, filters, relocation, and unchanged KOperation caps.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile


PREFIX = r'''
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
typedef uint32_t u32;
#define U32_MAX UINT32_MAX
#define GFP_KERNEL 0
#define __GFP_NOWARN 0
#define BTF_KFUNC_HOOK_MAX 2
#define BTF_KFUNC_FILTER_MAX_CNT 16
#define BTF_KFUNC_SET_MAX_CNT 256
#define WARN_ON_ONCE(x) (x)
enum btf_kfunc_hook { COMMON, SYSCALL };
struct bpf_kop { void *owner; };
struct btf_id_set8 { u32 cnt, flags; struct pair { u32 id, flags; } pairs[]; };
struct btf_kfunc_kop_desc { u32 id, flags; const struct bpf_kop *kop; };
struct btf_kfunc_kop_set { u32 cnt; struct btf_kfunc_kop_desc descs[]; };
typedef int (*filter_t)(const void *, u32);
struct btf_kfunc_hook_filter { filter_t filters[16]; u32 nr_filters; };
struct btf_kfunc_set_tab {
 struct btf_id_set8 *sets[2]; struct btf_kfunc_kop_set *kop_sets[2];
 struct btf_kfunc_hook_filter hook_filters[2];
};
struct btf { struct btf_kfunc_set_tab *kfunc_set_tab; bool module; u32 relocate; };
struct btf_kfunc_id_set { struct btf_id_set8 *set; filter_t filter; const struct bpf_kop *const *kop_descs; };
static bool fail_alloc;
static void *kmalloc(size_t n, int flags) { return fail_alloc || n > 1000000 ? NULL : malloc(n); }
#define kzalloc_obj(x, flags) (fail_alloc ? NULL : calloc(1, sizeof(x)))
#define kfree free
#define struct_size(p, field, n) ((size_t)(n) > (SIZE_MAX - sizeof(*(p))) / sizeof((p)->field[0]) ? SIZE_MAX : sizeof(*(p)) + (size_t)(n) * sizeof((p)->field[0]))
static bool btf_is_module(struct btf *b) { return b->module; }
static u32 btf_relocate_id(struct btf *b, u32 id) { return id + b->relocate; }
static int btf_id_cmp_func(const void *a, const void *b) { u32 x=*(u32 *)a,y=*(u32 *)b; return (x>y)-(x<y); }
static int btf_kfunc_kop_desc_cmp(const void *a, const void *b) { return btf_id_cmp_func(a,b); }
#define sort(a,n,size,cmp,swap) qsort(a,n,size,cmp)
'''

SUFFIX = r'''
static int scoped_filter(const void *p, u32 id) { return 0; }
static struct btf_id_set8 *input(u32 count, u32 start) {
 struct btf_id_set8 *s = calloc(1, struct_size(s, pairs, count)); s->cnt=count;
 for (u32 i=0;i<count;i++) { s->pairs[i].id=start+count-i; s->pairs[i].flags=i+100; }
 return s;
}
int main(void) {
 struct btf b = { .relocate=1000 }; struct btf_kfunc_id_set k = { .set=input(4096,0) };
 assert(btf_populate_kfunc_set(&b,SYSCALL,&k)==0);
 assert(b.kfunc_set_tab->sets[SYSCALL]->cnt==4096);
 for (u32 i=0;i<4096;i++) {
  assert(b.kfunc_set_tab->sets[SYSCALL]->pairs[i].id==i+1001);
  assert(b.kfunc_set_tab->sets[SYSCALL]->pairs[i].flags==4195-i);
 }
 free(k.set); k.set=input(32768,10000); k.filter=scoped_filter;
 assert(btf_populate_kfunc_set(&b,SYSCALL,&k)==0);
 struct btf_id_set8 *old=b.kfunc_set_tab->sets[SYSCALL]; assert(old->cnt==36864);
 assert(b.kfunc_set_tab->hook_filters[SYSCALL].nr_filters==1);
 fail_alloc=true; assert(btf_populate_kfunc_set(&b,SYSCALL,&k)==-ENOMEM);
 assert(b.kfunc_set_tab->sets[SYSCALL]==old); fail_alloc=false;
 old->cnt=UINT32_MAX; assert(btf_populate_kfunc_set(&b,SYSCALL,&k)==-EOVERFLOW);
 assert(b.kfunc_set_tab->sets[SYSCALL]==old); old->cnt=36864;
 b.module=true; assert(btf_populate_kfunc_set(&b,SYSCALL,&k)==-EINVAL); b.module=false;
 assert(btf_populate_kfunc_set(&b,BTF_KFUNC_HOOK_MAX,&k)==-EINVAL);
 k.set->cnt=0; assert(btf_populate_kfunc_set(&b,SYSCALL,&k)==0); k.set->cnt=32768;
 k.filter=NULL; const struct bpf_kop *descs[257]={}; k.kop_descs=descs; k.set->cnt=257;
 assert(btf_populate_kfunc_set(&b,SYSCALL,&k)==-E2BIG);
 k.kop_descs=NULL; k.filter=scoped_filter; b.kfunc_set_tab->hook_filters[COMMON].nr_filters=16;
 assert(btf_populate_kfunc_set(&b,COMMON,&k)==-E2BIG);
 free(k.set); free(old); free(b.kfunc_set_tab);
 puts("actual registry: 4096 + 32768 IDs, sorted IDs/flags/relocation, allocation atomicity, overflow, module/hook/filter/KOperation exclusions PASS");
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[3] / 'kernel/kernel/bpf/btf.c')
    args = parser.parse_args()
    source = args.source.read_text()
    start = source.index('static int btf_populate_kfunc_set(')
    end = source.index('\nstatic struct btf_kfunc_kop_desc *', start)
    with tempfile.TemporaryDirectory() as directory:
        w = Path(directory); (w / 'control.c').write_text(PREFIX + source[start:end] + SUFFIX)
        subprocess.run(['gcc', '-O1', '-fsanitize=address,undefined', w / 'control.c', '-o', w / 'control'], check=True)
        subprocess.run([w / 'control'], check=True)


if __name__ == '__main__':
    main()
