"""Real BPF entry-link transactions; consumes source-built inputs in place."""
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
def test_entry_link_transactions(request, tmp_path):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    supplied = os.environ.get('EBPFOS_ENTRY_LINK_INPUTS')
    if not supplied:
        pytest.skip('set EBPFOS_ENTRY_LINK_INPUTS to the prepared entry-link module and tools')
    inputs = Path(supplied)
    assert image and image.is_file() and output
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs / source for name, source in {
        'controller': 'controller', 'bpftool': 'bpftool', 'versions.o': 'versions.o',
        'fixture.ko': 'module/entry_link_fixture.ko'}.items()}
    # Record the actual memory check immediately before the shared launcher.
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output / 'memory-kvm.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    trusted = os.environ.get('EBPFOS_ENTRY_LINK_TRUSTED') == '1'
    if trusted:
        files['pointer.o'] = inputs / 'pointer.o'
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
module_rc=$?
echo "$module_rc" > /output/insmod.rc
if [ "$module_rc" != 0 ]; then exit "$module_rc"; fi
/controller @OPTION@ > /output/controller.stdout 2> /output/controller.stderr
controller_rc=$?
echo "$controller_rc" > /output/controller.rc
if [ "$controller_rc" != 0 ]; then exit "$controller_rc"; fi
/bin/busybox rmmod entry_link_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
'''.replace('@OPTION@', '--trusted' if trusted else '')
    config = dict(image=str(image), files={k: str(v) for k, v in files.items()},
                  launch=launch.splitlines(), memory_mib=2048, cpus=4,
                  scope='native staged module fixtures; no Linux-source BPF admission')
    (output / 'config.json').write_text(json.dumps(config, indent=2) + '\n')
    guest(tmp_path, output, image, files, launch, 'entry', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(name):
        return gzip.decompress((output / 'entry' / (name + '.gz')).read_bytes()).decode()

    assert read('insmod.rc').strip() == '0', read('insmod.stderr')
    assert read('controller.rc').strip() == '0', read('controller.stderr')
    assert read('launch.rc').strip() == '0', read('rmmod.stderr')
    rows = list(csv.DictReader(io.StringIO(read('entry-link.csv'))))
    assert rows and all(row['passed'] == '1' for row in rows)
    if trusted:
        assert {'trusted_load_and_jit', 'trusted_has_no_proof', 'pointer_link', 'pointer_identity'} <= {row['check'] for row in rows}
    for name in ('bad_final_create', 'bad_final_update', 'partial_update',
                 'stale_update', 'owner_conflict', 'old_frame_ready',
                 'old_program_retained', 'old_program_retired', 'mixed_update', 'bpf_update',
                 'native_info', 'empty_name_info'):
        assert any(row['check'] == name for row in rows), name
    frame = next(csv.DictReader(io.StringIO(read('old-frame.csv'))))
    assert frame['old_a'] == frame['expected_old_a'] == '108'
    assert frame['original_b'] == frame['expected_original_b'] == '11'
    programs = json.loads(read('bpftool-prog.json'))
    native = [p for p in programs if p['type'] == 'native']
    assert len(native) == 5 and all(p['staged'] for p in native)
    assert all(p['native_btf_id'] and p['native_btf_obj_id'] for p in native)
    links = json.loads(read('bpftool-link.json'))
    entries = [link for link in links if link['type'] == 'entry']
    assert len(entries) == 1
    assert entries[0]['count'] == len(entries[0]['members']) == 2
    assert all(m['prog_id'] and m['target_btf_id'] for m in entries[0]['members'])
    assert len({m['prog_id'] for m in entries[0]['members']}) == 2
    assert 'target_btf_id' in read('bpftool-link.txt')
    assert not read('rmmod.stderr').strip()
    (output / 'readback.json').write_text(json.dumps(dict(
        assertions=len(rows), staged_native_programs=len(native), links=len(entries),
        targets=2, kvm_runs=1, trusted=trusted, complete=True), indent=2) + '\n')


def test_shared_cold_text_ownership(tmp_path):
    """Shared views retain original text; patch owners remain exclusive."""
    root=Path(__file__).resolve().parents[2]
    probes=(root/'kernel/kernel/kprobes.c').read_text()
    tracing=(root/'kernel/kernel/trace/ftrace.c').read_text()
    def body(source, signature):
        start=source.index(signature)
        return source[start:source.index('\n}',start)+3]
    probe_start=probes.index('struct kprobe_text_reservation {')
    probe_end=probes.index('\n}',probes.index('void kprobe_text_release('))+3
    trace_start=tracing.index('struct ftrace_text_reservation {')
    trace_end=tracing.index('static bool ftrace_reserved_filter(',trace_start)
    harness=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <errno.h>
#include <linux/list.h>
#define DEFINE_MUTEX(name) int name
#define mutex_lock(lock) ((void)(lock))
#define mutex_unlock(lock) ((void)(lock))
#define lockdep_assert_held(lock) ((void)(lock))
#define GFP_KERNEL 0
#define kvzalloc(size,flags) calloc(1,size)
#define kzalloc(size,flags) calloc(1,size)
#define kvcalloc(n,size,flags) calloc(n,size)
#define kvfree free
#define kfree free
#define struct_size(p,member,n) (sizeof(*(p))+(n)*sizeof((p)->member[0]))
#define ERR_PTR(error) ((void *)(intptr_t)(error))
#define PTR_ERR(pointer) ((intptr_t)(pointer))
#define IS_ERR(pointer) ((uintptr_t)(pointer) >= (uintptr_t)-4095)
#define KPROBE_TABLE_SIZE 1
#define MCOUNT_INSN_SIZE 5
#define FTRACE_REF_MAX 255
#define FTRACE_FL_ENABLED 256
#define FTRACE_FL_DISABLED 512
struct kprobe {void *addr;struct hlist_node hlist;};
static struct hlist_head kprobe_table[KPROBE_TABLE_SIZE];
static DEFINE_MUTEX(kprobe_mutex);
static DEFINE_MUTEX(ftrace_lock);
struct dyn_ftrace {unsigned long ip,flags;};
static struct dyn_ftrace records[]={{0x1004,0},{0x2004,0}};
static struct dyn_ftrace *lookup_rec(unsigned long first,unsigned long last)
{
 (void)last;
 for(unsigned i=0;i<2;++i)if(records[i].ip==first)return records+i;
 return NULL;
}
static bool kallsyms_lookup_size_offset(unsigned long ip,unsigned long *size,unsigned long *offset)
{
 if(ip<0x1000||ip>=0x2100)return false;
 *size=256;*offset=ip&255;return true;
}
'''+probes[probe_start:probe_end]+tracing[trace_start:trace_end]+body(tracing,'struct ftrace_text_reservation *ftrace_text_reserve(')+body(tracing,'void ftrace_text_release(')+r'''
int main(void)
{
 unsigned long ips[]={0x1004,0x2004};
 struct ftrace_text_reservation *a,*b,*c,*writer;
 a=ftrace_text_reserve(ips,2,true);assert(a&&!IS_ERR(a));
 b=ftrace_text_reserve(ips+1,1,true);assert(b&&!IS_ERR(b));
 c=ftrace_text_reserve(ips,1,true);assert(c&&!IS_ERR(c));
 assert(PTR_ERR(ftrace_text_reserve(ips,2,false))==-EBUSY);
 assert(kprobe_text_owned(0x1006)&&kprobe_text_owned(0x2006));
 ftrace_text_release(a);
 assert(records[0].flags==FTRACE_FL_DISABLED&&records[1].flags==FTRACE_FL_DISABLED);
 assert(PTR_ERR(ftrace_text_reserve(ips,2,false))==-EBUSY);
 ftrace_text_release(c);
 assert(!records[0].flags&&records[1].flags==FTRACE_FL_DISABLED);
 assert(!kprobe_text_owned(0x1006)&&kprobe_text_owned(0x2006));
 writer=ftrace_text_reserve(ips,1,false);assert(writer&&!IS_ERR(writer));
 assert(PTR_ERR(ftrace_text_reserve(ips,1,true))==-EBUSY);
 assert(PTR_ERR(ftrace_text_reserve(ips,1,false))==-EBUSY);
 ftrace_text_release(b);
 assert(!records[1].flags&&records[0].flags==FTRACE_FL_DISABLED);
 ftrace_text_release(writer);assert(!records[0].flags);
 a=ftrace_text_reserve(ips,1,true);assert(a&&!IS_ERR(a));
 records[1].flags=FTRACE_FL_ENABLED;
 assert(PTR_ERR(ftrace_text_reserve(ips,2,true))==-EBUSY);
 assert(records[0].flags==FTRACE_FL_DISABLED&&kprobe_text_owned(0x1006));
 assert(!kprobe_text_owned(0x2006));
 records[1].flags=0;ftrace_text_release(a);
 records[0].flags=FTRACE_FL_DISABLED;
 assert(PTR_ERR(ftrace_text_reserve(ips,1,true))==-EBUSY);
 assert(records[0].flags==FTRACE_FL_DISABLED&&!kprobe_text_owned(0x1006));
 records[0].flags=0;
 struct kprobe probe={.addr=(void *)0x1006};hlist_add_head(&probe.hlist,kprobe_table);
 assert(PTR_ERR(ftrace_text_reserve(ips,1,true))==-EBUSY);
 assert(!records[0].flags&&!kprobe_text_owned(0x1006));
 hlist_del(&probe.hlist);
 assert(!ftrace_text_reserve(NULL,0,true));ftrace_text_release(NULL);
 return 0;
}
'''
    source=tmp_path/'text-ownership.c';source.write_text(harness)
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',
                    '-I'+str(root/'kernel/tools/include'),source,'-o',tmp_path/'text-ownership'],check=True)
    subprocess.run([tmp_path/'text-ownership'],check=True)
