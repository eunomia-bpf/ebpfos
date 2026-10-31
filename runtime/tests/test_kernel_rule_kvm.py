"""Focused L6 rule decisions and real NET_RX callbacks; no image-wide claim."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest
from tools.kvm_guest import guest


@pytest.mark.guest
def test_kernel_rule_decisions(request, tmp_path):
    supplied = os.environ.get('EBPFOS_KERNEL_RULE_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_KERNEL_RULE_INPUTS to prepared L6 inputs')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    files = {name: inputs / name for name in ('controller', 'bpftool', 'fixture.ko', 'rule.o')}
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/bpf /sys/fs/cgroup
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod kernel_rule_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 rc=$?
 if [ "$rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1))
 /bin/busybox sleep 0.1
done
echo "$rc" > /output/rmmod.rc
exit "$rc"
'''
    (output / 'config.json').write_text(json.dumps(dict(
        image=str(image), files={k: str(v) for k, v in files.items()},
        scope='verified pure rules; staged native versions; explicit owner boundary',
        launch=launch.splitlines()), indent=2) + '\n')
    guest(tmp_path, output, image, files, launch, 'run', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'run' / (name + '.gz')).read_bytes()).decode()

    for phase in ('insmod', 'controller', 'rmmod'):
        assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
    checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert checks and all(row['passed'] == '1' for row in checks)
    names = {row['check'] for row in checks}
    assert {'cgroup_canary', 'queued_work_survives_removal', 'rollback_existing_object',
            'sample_async_inherits', 'orphan_softirq_resolves_own_context',
            'atomic_rule_update', 'busy_object_boundary_refused',
            'inner_inherits_removed_rule_decision',
            'external_rule_create_refused', 'external_rule_update_refused',
            'rule_kfunc_refused', 'same_table_rule_refused',
            'disjoint_table_rule', 'joined_first_table', 'joined_second_table',
            'context_from_first_use',
            'task_cgroup_canary', 'task_child_inherits_rule', 'task_rule_rollback',
            'task_last_close_rollback',
            'task_async_keeps_operation', 'task_move_native', 'task_move_canary',
            'task_sleeping_operation_keeps_version',
            'context_subtree_grandchild', 'context_subtree_reparent',
            'context_subtree_async', 'context_cgroup_descendant',
            'context_cgroup_async', 'context_cgroup_orphan_native',
            'context_fake_pointer_refused',
            'callback_work_after_remove', 'callback_timer_after_remove',
            'callback_work_rollback', 'callback_timer_rollback',
            'callback_sample_work', 'callback_sample_timer',
            'legacy_removed', 'legacy_replacement_syscall',
            'legacy_replacement_rollback',
            'shared_slot_canary', 'shared_slot_retains_old', 'shared_slot_rollback',
            'cgroup_operations_current', 'cgroup_operations_reserve',
            'peer_operations_current', 'peer_operations_reserve',
            'client_rule_info', 'client_rule_stale', 'client_rule_update',
            'client_rule_epoch', 'client_rule_removed',
            'cascade_cgroup_inherits', 'cascade_sample_inherits',
            'cascade_cgroup_orphan', 'cascade_sample_orphan',
            'cascade_cgroup_rollback', 'cascade_sample_rollback',
            'task_existing_operations_api', 'task_reserved_operations_api',
            'task_existing_operations_updated', 'task_reserved_operations_updated',
            'context_write_refused', 'context_overread_refused'} <= names
    links = json.loads(read('links.json'))
    rules = [link for link in links if link['type'] == 'kernel_rule']
    assert len(rules) == 1 and rules[0]['versions'] == 1 and rules[0]['epoch']
    assert not rules[0]['detached']
    cost = list(csv.DictReader(io.StringIO(read('cost.csv'))))
    assert len(cost) == 32 and all(int(row['iterations']) == 100_000 for row in cost)
    assert all(int(row['bound_fields']) == 2 for row in cost)
    assert {row['order'] for row in cost} == {'0', '1'}
    for name in ('checks.csv', 'sampling.csv', 'cost.csv', 'links.json'):
        (output / name).write_text(read(name))


@pytest.mark.guest
def test_shared_pointer_operation_consistency(request, tmp_path):
    """A shared object must honor both independently selected task decisions."""
    supplied = os.environ.get('EBPFOS_KERNEL_RULE_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_KERNEL_RULE_INPUTS to prepared L6 inputs')
    inputs = Path(supplied)
    output = request.config.getoption('--guest-results')
    image = request.config.getoption('--kernel-image')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    files = {name: inputs / name for name in ('controller', 'bpftool', 'fixture.ko', 'rule.o')}
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/bpf /sys/fs/cgroup
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
L6_SHARED_POINTER_COUNTEREXAMPLE=1 /controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
exit "$rc"
'''
    guest(tmp_path, output, image, files, launch, 'shared-pointer', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'shared-pointer' / (name + '.gz')).read_bytes()).decode()

    (output / 'shared-pointer-checks.csv').write_text(read('checks.csv'))
    assert read('insmod.rc').strip() == '0', read('insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    checks = list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert all(row['passed'] == '1' for row in checks)
    assert {'shared_pointer_within_outer_inherits',
            'shared_pointer_parent_restored', 'shared_pointer_parallel_versions',
            'shared_pointer_same_epoch'} <= {row['check'] for row in checks}


def test_cgroup_scopes_preserve_binding_conflicts_and_bound_constant_rules(tmp_path):
    root=Path(__file__).resolve().parents[2]
    source=(root/'kernel/kernel/ebpfos/kernel_rule.c').read_text()
    overlap=source[source.index('static bool rule_targets_overlap('):source.index('\nint bpf_kernel_rule_link_create(')]
    start=source.index('struct ebpfos_rule_decision *ebpfos_rule_resolve(')
    resolve=source[start:source.index('\nEXPORT_SYMBOL_GPL(ebpfos_rule_resolve)',start)]
    harness=r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#define CONFIG_CGROUPS 1
#define CONFIG_EBPFOS_AUTOBIND 1
#define ENOMEM 12
#define ERR_PTR(n) ((void *)(long)(n))
#define struct_size(p,m,n) (sizeof(*(p))+sizeof((p)->m[0])*(n))
#define kzalloc(n,gfp) calloc(1,n)
#define kfree(p) free(p)
#define READ_ONCE(x) (x)
#define lockdep_assert_held(x) ((void)0)
#define read_lock_irqsave(lock,flags) ((void)(lock),(flags)=0)
#define read_unlock_irqrestore(lock,flags) ((void)(lock),(void)(flags))
#define refcount_set(p,n) (*(p)=(n))
#define refcount_inc(p) (++*(p))
#define list_for_each_entry(p,h,n) for(p=rule_links;p;p=p->next)
typedef unsigned u32;typedef uint64_t u64;typedef unsigned gfp_t;
struct cgroup {u64 id;struct cgroup *parent;};
struct bpf_kernel_rule_ctx {u64 cgroup,epoch;};
struct bpf_prog {unsigned selection,calls;};
struct rule_generation {unsigned refs;struct bpf_prog *program;struct cgroup *scope;
 unsigned count;int views[2],versions[2],tasks[2];};
struct kernel_rule_link {struct kernel_rule_link *next;struct rule_generation *generation;};
struct rule_choice {struct rule_generation *generation;u32 selection;};
struct ebpfos_rule_decision {unsigned refs;u64 epoch;u32 count;struct rule_choice choices[];};
static struct kernel_rule_link *rule_links;
static unsigned rule_count,rule_lock,rule_mutex;
static struct cgroup root={1,0},left={2,&root},right={3,&root},child={4,&left};
static struct cgroup *groups[]={&root,&left,&right,&child};
static bool cgroup_is_descendant(struct cgroup *a,struct cgroup *b)
{for(;a;a=a->parent)if(a==b)return true;return false;}
static u64 cgroup_id(struct cgroup *a) {return a->id;}
static u64 bpf_kernel_rule_cgroup_under(const struct bpf_kernel_rule_ctx *ctx,u64 id)
{for(unsigned i=0;i<4;++i)for(unsigned j=0;j<4;++j)
 if(groups[i]->id==ctx->cgroup&&groups[j]->id==id)return cgroup_is_descendant(groups[i],groups[j]);return 0;}
static u64 ebpfos_rule_epoch(void) {return 5;}
static unsigned bpf_prog_run_pin_on_cpu(struct bpf_prog *program,void *ctx)
{program->calls++;return program->selection;}
static bool ebpfos_ptview_overlap(int a,int b) {return a&&a==b;}
static bool bpf_operations_overlap(int a,int b) {return a&&a==b;}
static bool ebpfos_rule_task_overlap(int a,int b) {return a&&a==b;}
static int ebpfos_rule_task_operations_check(int a,int b) {return a&&a==b;}
'''+overlap+'\n'+resolve+r'''
static void decision(unsigned id,unsigned a,unsigned b,struct bpf_prog *p,struct bpf_prog *q)
{
 struct bpf_kernel_rule_ctx ctx={.cgroup=id};p->calls=q->calls=0;
 struct ebpfos_rule_decision *d=ebpfos_rule_resolve(&ctx,0);
 assert(d->count==2&&d->epoch==5);
 assert(d->choices[0].selection==a&&d->choices[1].selection==b);
 assert(p->calls==!!a&&q->calls==!!b);free(d);
}
int main(void)
{
 struct bpf_prog p={1},q={2};
 struct rule_generation a={.program=&p,.scope=&left,.count=1,.tasks={7}},
  b={.program=&q,.scope=&right,.count=1,.tasks={7}};
 struct kernel_rule_link owner={.generation=&a};rule_links=&owner;
 assert(!rule_targets_overlap(&b));
 b.scope=&child;assert(rule_targets_overlap(&b));
 b.scope=&left;assert(rule_targets_overlap(&b));
 b.scope=&root;assert(rule_targets_overlap(&b));
 b.scope=0;assert(rule_targets_overlap(&b));
 b.scope=&left;b.tasks[0]=8;assert(!rule_targets_overlap(&b));
 b.tasks[0]=7;b.scope=&right;
 a.views[0]=b.views[0]=11;assert(!rule_targets_overlap(&b));
 b.scope=&child;assert(rule_targets_overlap(&b));
 b.scope=&right;a.versions[0]=b.versions[0]=13;assert(!rule_targets_overlap(&b));
 b.scope=&child;assert(rule_targets_overlap(&b));
 b.scope=&right;struct kernel_rule_link peer={.generation=&b};owner.next=&peer;rule_count=2;
 decision(2,1,0,&p,&q);decision(4,1,0,&p,&q);decision(3,0,2,&p,&q);
 decision(1,0,0,&p,&q);decision(0,0,0,&p,&q);
 a.scope=0;decision(3,1,2,&p,&q);
}
'''
    control=tmp_path/'scopes.c';control.write_text(harness)
    subprocess.run(['clang-18','-std=gnu11','-O2',control,'-o',tmp_path/'scopes'],check=True)
    subprocess.run([tmp_path/'scopes'],check=True)
