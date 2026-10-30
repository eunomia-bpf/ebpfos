"""Generated BPF table objects bind one method and retain existing objects."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import shlex

import pytest
from tools.kvm_guest import guest


@pytest.mark.guest
@pytest.mark.parametrize('mode', ['objects', 'table', 'mapping', 'writable_mapping', 'image', 'dynamic', 'deferred', 'initializers', 'initializer_views', 'syscall_table_views', 'caller_views', 'module_rules', 'bindings', 'callbacks', 'contexts', 'prototypes', 'unions', 'nulls', 'preparation'])
def test_generated_operations(request,tmp_path,mode):
    variable = {'objects':'RT_GENERATED_OPERATIONS_INPUTS', 'image':'RT_IMAGE_OPERATIONS_INPUTS', 'dynamic':'RT_DYNAMIC_OPERATIONS_INPUTS', 'deferred':'RT_DEFERRED_OPERATIONS_INPUTS', 'initializers':'RT_INITIALIZER_OPERATIONS_INPUTS', 'initializer_views':'RT_INITIALIZER_VIEW_INPUTS', 'syscall_table_views':'RT_INITIALIZER_VIEW_INPUTS', 'caller_views':'RT_CALLER_VIEW_INPUTS', 'writable_mapping':'RT_WRITABLE_OPERATIONS_INPUTS', 'module_rules':'RT_MODULE_RULE_INPUTS', 'bindings':'RT_BINDING_OPERATIONS_INPUTS', 'callbacks':'RT_CALLBACK_OPERATIONS_INPUTS', 'contexts':'RT_CONTEXT_OPERATIONS_INPUTS', 'prototypes':'RT_PROTOTYPE_OPERATIONS_INPUTS', 'unions':'RT_UNION_OPERATIONS_INPUTS', 'nulls':'RT_NULL_OPERATIONS_INPUTS', 'preparation':'RT_PREPARATION_OPERATIONS_INPUTS'}.get(mode, 'RT_TABLE_ONLY_OPERATIONS_INPUTS')
    supplied=os.environ.get(variable)
    if not supplied:pytest.skip('set '+variable)
    inputs=Path(supplied);image=request.config.getoption('--kernel-image');raw=request.config.getoption('--guest-results')
    assert image and raw
    if mode!='objects':raw=raw/mode
    raw.mkdir(parents=True,exist_ok=True)
    writable=mode=='writable_mapping'
    if writable:mode='mapping'
    caller_view=mode=='caller_views'
    syscall_table=mode=='syscall_table_views'
    initializer_view=mode in ('initializer_views','syscall_table_views','caller_views')
    data_mapping=mode=='mapping' or initializer_view
    initializer=mode in ('initializers','initializer_views','syscall_table_views','caller_views')
    deferred=mode in ('deferred','initializers','initializer_views','syscall_table_views','caller_views')
    if deferred:
        catalog=json.loads((inputs/'catalog.json').read_text())
        holder=next(c for c in catalog['components'] if c['id']==('operations:v_ops_initializers' if initializer else 'function:v_ops_initialize'))
        assert {'v_ops_work','v_ops_timer'} <= set(holder['private_members'])
        assert holder['entry_points']==['v_ops_initialize']
        if caller_view:
            assert catalog['binding_scope']=='per-view'
            assert 'v_ops_assign' in holder['private_members']
        if initializer:
            assert holder['entry_bindings']==[]
            assert [{k:b[k] for k in ('table','slot','function')} for b in holder['bindings']]==[
                dict(table='v_ops_initializers',slot='initialize',function='v_ops_initialize')]
        else:assert not holder['bindings']
        mode='dynamic'
    preparation=mode=='preparation'
    if preparation:mode='nulls'
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    files={name:inputs/source for name,source in dict(controller='controller',
        **{'fixture.ko':'fixture.ko','first.o':'v_ops_step-330.o','next.o':'v_ops_step-3330.o','other.o':'v_ops_other-330.o'}).items()}
    if mode=='objects':files['bpftool']=inputs/'bpftool'
    if mode=='module_rules':files['peer-fixture.ko']=inputs/'peer-fixture.ko'
    if mode in ('image','dynamic','bindings','callbacks','contexts','prototypes','unions','nulls'):
        files={'controller':inputs/'controller','fixture.ko':inputs/'fixture.ko','image-link':inputs/'image-link'}
        for directory in (['image','bad-image','conflict-image'] if mode in ('image','callbacks','contexts','prototypes','unions','nulls') else ['image','missing-target-image','bad-target-image'] if mode=='bindings' else ['image']):
            for path in (inputs/directory).iterdir():
                if path.is_file():files[directory+'/'+path.name]=path

    if initializer_view:files['syscall.o']=inputs/('syscall-table.o' if syscall_table else 'syscall.o')
    if syscall_table:
        files['function-syscall.o']=inputs/'syscall.o'
        files['control-syscall.o']=inputs/'control-syscall.o'
    if mode=='nulls':
        for directory in ('unmarked-image','wrong-source-image'):
            for path in (inputs/directory).iterdir():
                if path.is_file():files[directory+'/'+path.name]=path
    command = '''/controller @MODE@ > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc'''
    if mode in ('image','callbacks','contexts','prototypes','unions','nulls'):
        command = '''/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/image-table
/controller --observe 37 49 native-checks.csv > /output/native.stdout 2> /output/native.stderr
native_rc=$?
/image-link --module operations_entry_fixture --cgroup /sys/fs/cgroup/image-table /image/image.tsv -- /controller --observe 337 449 selected-checks.csv > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
/controller --observe 37 49 restored-checks.csv > /output/restored.stdout 2> /output/restored.stderr
restored_rc=$?
for attempt in bad-image conflict-image; do
 /image-link --module operations_entry_fixture --cgroup /sys/fs/cgroup/image-table /$attempt/image.tsv -- /bin/busybox touch /output/$attempt-workload > /output/$attempt.stdout 2> /output/$attempt.stderr
 echo "$?" > /output/$attempt.rc
 /controller --observe 37 49 $attempt-checks.csv > /output/$attempt-observed.stdout 2> /output/$attempt-observed.stderr
 echo "$?" > /output/$attempt-observed.rc
done
echo "$native_rc" > /output/native.rc
echo "$restored_rc" > /output/restored.rc'''
    if mode in ('callbacks','contexts','prototypes','unions','nulls'):
        catalog=json.loads((inputs/'catalog.json').read_text())
        table=next(c for c in catalog['components'] if c['kind']=='operations')
        bindings=[next(b for b in reversed(table['bindings']) if b['function']==name
                       and (mode not in ('unions','nulls') or '.methods[' in b['slot']))
                  for name in ('v_ops_step','v_ops_other')]
        invocation=['/controller','--component-image','/image/object-0.o',bindings[0]['table']]
        for b in bindings:invocation.extend([b['slot'],b['function']])
        if mode in ('prototypes','unions','nulls'):
            for c in table['callable_bindings']:c['target']='field:'+c['target']
        invocation.extend(next(c['target'] for c in table['callable_bindings'] if c['function']==b['function'])
                          for b in bindings)
        if mode in ('unions','nulls'):
            manifest=tmp_path/'component-fields.tsv'
            manifest.write_text(''.join(b['function']+'\t'+b['slot']+'\n' for b in table['bindings']))
            files['component-fields.tsv']=manifest
            invocation.append('/component-fields.tsv')
        command += '\n'+shlex.join(invocation)+' > /output/component.stdout 2> /output/component.stderr\n'
        command += 'echo "$?" > /output/component.rc\n'
    if mode in ('contexts','prototypes','unions','nulls'):
        for directory in ('name-image','id-image'):
            for path in (inputs/directory).iterdir():
                if path.is_file():files[directory+'/'+path.name]=path
        command=command.replace('/image-link --module','/image-link --result /output/image-context.json --module',1)
        command += '''
for attempt in name-image id-image; do
 /image-link --result /output/$attempt-context.json --module operations_entry_fixture --cgroup /sys/fs/cgroup/image-table /$attempt/image.tsv -- /controller --observe 337 449 $attempt-checks.csv > /output/$attempt.stdout 2> /output/$attempt.stderr
 echo "$?" > /output/$attempt.rc
 /controller --observe 37 49 $attempt-restored-checks.csv > /output/$attempt-restored.stdout 2> /output/$attempt-restored.stderr
 echo "$?" > /output/$attempt-restored.rc
done
'''
    if mode in ('dynamic','bindings'):
        command = '''/controller @DYNAMIC@ > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc'''
    if mode=='bindings':
        command += '''
for attempt in missing-target-image bad-target-image; do
 /image-link --module operations_entry_fixture /$attempt/image.tsv -- /bin/busybox touch /output/$attempt-workload > /output/$attempt.stdout 2> /output/$attempt.stderr
 echo "$?" > /output/$attempt.rc
 /controller --observe 37 49 $attempt-checks.csv > /output/$attempt-observed.stdout 2> /output/$attempt-observed.stderr
 echo "$?" > /output/$attempt-observed.rc
done
'''
    if mode=='nulls':
        command=command.replace('for attempt in bad-image conflict-image;', 'for attempt in bad-image conflict-image unmarked-image wrong-source-image;')
        command='export RT_NULL_METHODS=1\n'+command
    if preparation:command='export RT_PREPARE_ACTIVE_VIEW=1\n'+command
    if deferred:command='export RT_DEFERRED_HOLDER=1\n'+command
    if initializer:command='export RT_INITIALIZER_TABLE=1\n'+command
    if initializer_view:command='export RT_INITIALIZER_VIEW=1\n'+command
    if syscall_table:command='export RT_SYSCALL_TABLE_ROOT=1\n'+command
    if caller_view:command='export RT_CALLER_CHAIN=1\n'+command
    if writable:command='export RT_WRITABLE_BINDING=1\n'+command
    if mode=='module_rules':command='''/bin/busybox insmod /peer-fixture.ko > /output/insmod-peer.stdout 2> /output/insmod-peer.stderr
echo "$?" > /output/insmod-peer.rc
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/first-module /sys/fs/cgroup/peer-module
'''+command
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/bpf /sys/fs/cgroup
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?
echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
@COMMAND@
for module in @MODULES@; do
attempt=0
while :; do
 /bin/busybox rmmod "$module" >> /output/rmmod.stdout 2>> /output/rmmod.stderr
 module_rc=$?
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1))
 /bin/busybox sleep 0.1
done
if [ "$module_rc" != 0 ]; then break; fi
done
echo "$module_rc" > /output/rmmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
exit "$module_rc"
'''.replace('@COMMAND@', command).replace('@MODULES@','operations_entry_fixture operations_peer_fixture' if mode=='module_rules' else 'operations_entry_fixture').replace('@MODE@', {'objects':'','table':'--table-entry','mapping':'--mapping-entry','image':'','dynamic':'','module_rules':'--module-rules','bindings':'','callbacks':'','contexts':'','prototypes':'','unions':'','nulls':''}[mode]).replace('@DYNAMIC@', '--dynamic-bindings' if mode=='bindings' else '--dynamic-lifetime')
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),files={k:str(v)for k,v in files.items()},launch=launch),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True,
          extra_qemu_args=('-cpu','host,pcid=off,la57=off') if data_mapping else (),
          kernel_args='pti=off mitigations=off' if data_mapping else '')
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
    for name in ['insmod','controller','rmmod']:assert read(name+'.rc').strip()=='0',read(name+'.stderr')
    if mode=='module_rules':
        assert read('insmod-peer.rc').strip()=='0',read('insmod-peer.stderr')
        checks=list(csv.DictReader(io.StringIO(read('checks.csv'))))
        assert checks and all(c['passed']=='1' for c in checks)
        assert {'first_module_rule','independent_module_rule','colliding_module_btf_ordinals',
                'same_native_address_conflicts','source_module_retained','module_rule_detach',
                'same_programs_reused','module_wrong_export_rejected','mixed_scopes_in_one_set','mixed_rule_detach',
                'legacy_does_not_guess_module','legacy_vmlinux_root','legacy_root_detach',
                'unselected_native'} <= {c['check'] for c in checks}
        return
    if mode in ('contexts','prototypes','unions','nulls'):
        expected=json.loads((inputs/'contexts.json').read_text())
        for phase in ('image','name-image','id-image'):
            if phase!='image':
                assert read(phase+'.rc').strip()=='0',read(phase+'.stderr')
                assert read(phase+'-restored.rc').strip()=='0'
                for suffix in ('','-restored'):
                    checks=list(csv.DictReader(io.StringIO(read(phase+suffix+'-checks.csv'))))
                    assert checks and all(c['passed']=='1' for c in checks)
            receipt=json.loads(read(phase+'-context.json'))
            loads=[c['load'] for f in receipt['functions'] for c in f['copies']]
            assert loads
            for load in loads:
                assert load['tier']=='verified'
                assert load['context']['attach_btf_id']==expected[load['program']], (phase,load,expected)
    if mode in ('dynamic','bindings'):
        checks=list(csv.DictReader(io.StringIO(read('checks.csv'))))
        assert checks and all(c['passed']=='1' for c in checks)
        assert {'selected_dynamic','retained_after_detach','restored_dynamic','holder_has_original_entry'} <= {c['check'] for c in checks}
        if caller_view:assert 'patchable_helper_stays_shared' in {c['check'] for c in checks}
        if syscall_table:
            assert {'syscall_table_fields','syscall_data_only','data_function_alias_refused',
                    'mixed_syscall_alias_refused','native_control_slot_retained',
                    'active_syscall_data_preparation','function_data_alias_refused'} <= {c['check'] for c in checks}
        if initializer_view:
            assert {'independent_group_native','independent_group_exit','native_text_mapping_shared',
                    'initializer_data_mapping_private','restored_text_mapping_shared','restored_data_mapping_shared',
                    'syscall_and_data_selected','syscall_survives_data_rollback',
                    'initializer_syscall_restored','independent_group_syscall_native','initializer_syscall_verified'} <= {c['check'] for c in checks}
        if deferred:
            assert {'queued_before_detach','work_after_detach','timer_after_detach',
                    'native_work_after_detach','native_timer_after_detach',
                    'queued_native_work_after_detach','queued_native_timer_after_detach',
                    'selected_deferred_addresses','native_deferred_addresses',
                    'restored_deferred_addresses','retained_native_while_selected'} <= {c['check'] for c in checks}
        log=read('controller.stdout')
        target='v_ops_native_initialize' if mode=='bindings' else 'v_ops_initialize'
        assert 'loaded\t'+target+'\ttrusted\t' in log
        bound='0' if initializer else '2' if mode=='bindings' else '1'
        assert 'linked\t'+bound+'\n' in log and 'restored\t'+bound+'\n' in log
        if mode=='bindings':
            assert {'selected_peer','retained_peer_after_detach','restored_peer','peer_has_original_entry'} <= {c['check'] for c in checks}
            assert len([line for line in log.splitlines() if line.startswith('loaded\t')])==1
            assert 'retained_peer_after_detach,337,449\n' in log
            assert 'restored_peer,37,49\n' in log
            for attempt in ('missing-target-image','bad-target-image'):
                assert read(attempt+'.rc').strip()!='0'
                assert 'linked\t' not in read(attempt+'.stdout')
                assert not (raw/'run'/(attempt+'-workload.gz')).exists()
                assert read(attempt+'-observed.rc').strip()=='0'
                rows=list(csv.DictReader(io.StringIO(read(attempt+'-checks.csv'))))
                assert rows and all(c['passed']=='1' for c in rows)
            assert 'loaded\t' in read('bad-target-image.stdout')
        assert 'retained_after_detach,337,449\n' in log
        assert 'restored_dynamic,37,49\n' in log
        assert 'verified rejection\t'+target+'\t' in read('controller.stderr')
        return
    if mode in ('image','callbacks','contexts','prototypes','unions','nulls'):
        if mode in ('callbacks','contexts','prototypes','unions','nulls'):
            assert read('component.rc').strip()=='0',read('component.stderr')
            checks=list(csv.DictReader(io.StringIO(read('checks.csv'))))
            assert checks and all(c['passed']=='1' for c in checks)
            assert {'component_verified','component_selected','component_restored','component_original_address','component_no_patch_entry','component_load_prototype'} <= {c['check'] for c in checks}
        for phase in ['native','selected','restored','bad-image','conflict-image']:
            checks=list(csv.DictReader(io.StringIO(read(phase+'-checks.csv'))))
            assert checks and all(c['passed']=='1' for c in checks)
        for phase in ['native','restored']:assert read(phase+'.rc').strip()=='0'
        for attempt in (['bad-image','conflict-image','unmarked-image','wrong-source-image'] if mode=='nulls' else ['bad-image','conflict-image']):
            assert read(attempt+'.rc').strip()!='0'
            assert read(attempt+'-observed.rc').strip()=='0'
            assert 'loaded\t' in read(attempt+'.stdout') and 'linked\t' not in read(attempt+'.stdout')
            assert not (raw/'run'/(attempt+'-workload.gz')).exists()
        log=read('controller.stdout')
        assert 'loaded\tv_ops_step\tverified\t' in log
        assert 'loaded\tv_ops_other\tverified\t' in log
        assert 'linked\t0\n' in log and 'restored\t0\n' in log
        assert 'observed,337,449\n' in log
        return
    checks=list(csv.DictReader(io.StringIO(read('checks.csv'))));assert checks and all(c['passed']=='1'for c in checks)
    if writable:
        assert {'load_version','writable_binding_refused','writable_binding_stays_native'} <= {c['check'] for c in checks}
        return
    if mode!='objects':
        names={c['check'] for c in checks}
        assert {'original_has_no_entry','selected_table_only','restored_table_only'}<=names
        assert ('no_text_targets' if mode=='table' else 'original_table_address') in names
        return
    maps=[m for m in json.loads(read('map.json'))if m['type']=='operations']
    assert len(maps)==3 and all(m['operations_type_id']and m['original_variable_btf_id']for m in maps)
    links=[l for l in json.loads(read('link.json'))if l['type']=='entry']
    assert len(links)==1 and len(links[0]['operations_ids'])==1


def test_automatic_pointer_changes_only_copy_immutable_data(tmp_path):
    source=(Path(__file__).resolve().parents[2]/'kernel/kernel/ebpfos/ptview.c').read_text()
    start=source.index('int ebpfos_ptview_pointer_change(')
    implementation=source[start:source.index('\n}\n',start)+3]
    harness=r'''
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
#define PAGE_SIZE 4096UL
#define _PAGE_NX (1ULL << 63)
#define PRESENT 1ULL
#define WRITE 2ULL
#define offset_in_page(at) ((at) & (PAGE_SIZE-1))
#define min_t(type,a,b) ((type)(a)<(type)(b)?(type)(a):(type)(b))
typedef uint64_t pte_t;
typedef int (*ebpfos_ptview_visit)(unsigned long,const void *,size_t,void *);
static pte_t pages[3];
static pte_t *lookup_address(unsigned long address,unsigned int *level)
{ *level=1;return address/PAGE_SIZE<3?pages+address/PAGE_SIZE:NULL; }
#define pte_present(pte) ((pte)&PRESENT)
#define pte_write(pte) ((pte)&WRITE)
#define pte_val(pte) (pte)
static unsigned calls;
static unsigned long expected;
static uint64_t replacement;
static int visit(unsigned long address,const void *bytes,size_t size,void *owner)
{
 assert(address==expected && bytes==&replacement && size==sizeof(void *));
 assert(owner==&calls);++calls;return -EAGAIN;
}
'''+implementation+r'''
int main(void)
{
 pages[1]=pages[2]=PRESENT|_PAGE_NX;expected=PAGE_SIZE+16;
 assert(ebpfos_ptview_pointer_change(expected,&replacement,visit,&calls)==-EAGAIN);
 assert(calls==1);
 pages[1]|=WRITE;
 assert(ebpfos_ptview_pointer_change(expected,&replacement,visit,&calls)==-EOPNOTSUPP);
 pages[1]=PRESENT;
 assert(ebpfos_ptview_pointer_change(expected,&replacement,visit,&calls)==-EOPNOTSUPP);
 pages[1]=_PAGE_NX;
 assert(ebpfos_ptview_pointer_change(expected,&replacement,visit,&calls)==-EOPNOTSUPP);
 expected=3*PAGE_SIZE;
 assert(ebpfos_ptview_pointer_change(expected,&replacement,visit,&calls)==-EOPNOTSUPP);
 expected=2*PAGE_SIZE-4;pages[1]=PRESENT|_PAGE_NX;
 assert(ebpfos_ptview_pointer_change(expected,&replacement,visit,&calls)==-EAGAIN);
 assert(calls==2);pages[2]|=WRITE;
 assert(ebpfos_ptview_pointer_change(expected,&replacement,visit,&calls)==-EOPNOTSUPP);
 assert(calls==2);
 assert(ebpfos_ptview_pointer_change(~0UL-2,&replacement,visit,&calls)==-EINVAL);
 return 0;
}
'''
    path=tmp_path/'pointer-data.c';path.write_text(harness);binary=tmp_path/'pointer-data'
    subprocess.run(['cc','-O2','-Wall','-Wextra','-Werror',path,'-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_syscall_data_and_function_roots_share_slot_rules(tmp_path):
    source=(Path(__file__).resolve().parents[2]/'kernel/kernel/ebpfos/views.c').read_text()
    bodies=[]
    for signature in ('static inline int task_view_slot(', 'static int task_view_data_change('):
        start=source.index(signature);bodies.append(source[start:source.index('\n}\n',start)+3])
    harness=r'''
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <errno.h>
typedef unsigned u32;
typedef long (*sys_call_ptr_t)(const void *);
#define NR_syscalls 8
#define __NR_bpf 3
struct task_view {unsigned long selected[1];};
static const sys_call_ptr_t sys_call_table[NR_syscalls]={0};
static bool test_bit(unsigned bit,const unsigned long *mask) {return (*mask>>bit)&1;}
static bool test_and_set_bit(unsigned bit,unsigned long *mask)
{bool old=test_bit(bit,mask);*mask|=1UL<<bit;return old;}
'''+''.join(bodies)+r'''
int main(void)
{
 struct task_view view={0};unsigned long first=(unsigned long)sys_call_table;
 size_t word=sizeof(*sys_call_table);
 assert(task_view_data_change(0,NULL,word,&view)==0);
 assert(task_view_data_change(first+word,NULL,word,&view)==0);
 view.selected[0]=1UL<<1;
 assert(task_view_data_change(first+word,NULL,word,&view)==-EBUSY);
 assert(task_view_data_change(first+word,NULL,word,NULL)==0);
 assert(task_view_data_change(first+3*word,NULL,word,NULL)==-EBUSY);
 assert(task_view_data_change(first+3*word-1,NULL,2,NULL)==-EBUSY);
 assert(task_view_data_change(first+2*word,NULL,word,NULL)==0);
 assert(task_view_data_change(~0UL-1,NULL,8,NULL)==-EINVAL);
 sys_call_ptr_t original[NR_syscalls];unsigned long used=0;
 for(unsigned i=0;i<NR_syscalls;++i)original[i]=(sys_call_ptr_t)(uintptr_t)(i+1);
 /* The live data table is different. Cold preparation uses the supplied
  * original snapshot and detects repeats before any entries are changed. */
 assert(task_view_slot(2,&used,original)==1);
 assert(task_view_slot(2,&used,original)==-ENOTUNIQ);
 assert(task_view_slot(4,&used,original)==-EBUSY);
 assert(task_view_slot(100,&used,original)==-ENOENT);
 original[6]=original[5];assert(task_view_slot(6,&used,original)==-ENOTUNIQ);
 return 0;
}
'''
    path=tmp_path/'syscall-slots.c';path.write_text(harness);binary=tmp_path/'syscall-slots'
    subprocess.run(['cc','-O2','-Wall','-Wextra','-Werror',path,'-o',binary],check=True)
    subprocess.run([binary],check=True)
