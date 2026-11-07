"""Generated BPF table objects bind one method and retain existing objects."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
from runtime.native.native_build import additional_symbols
import subprocess
import shlex

import pytest
from tools.kvm_guest import guest
from tools import toolchain
from tools.common import run_logged
from tools.aot.elf import ELF


@pytest.mark.guest
def test_native_return_lifetime(request,tmp_path):
    supplied=os.environ.get('RT_NATIVE_RETURN_INPUTS')
    if not supplied:pytest.skip('set RT_NATIVE_RETURN_INPUTS to Native return-lifetime controls')
    inputs=Path(supplied);image=request.config.getoption('--kernel-image')
    output=request.config.getoption('--guest-results');assert image and output
    before=os.environ.get('RT_NATIVE_RETURN_EXPECT_RETIRED')=='1'
    launch='''/bin/busybox insmod /fixture.ko
/bin/busybox insmod /provider.ko
'''+('export RT_NATIVE_RETURN_EXPECT_RETIRED=1\n' if before else '')+'''/controller --native-returns > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
/bin/busybox rmmod operations_entry_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
echo "$?" > /output/rmmod.rc
exit "$rc"
'''
    memory=subprocess.check_output(['free','-g'],text=True)
    assert int(memory.splitlines()[1].split()[-1])>=6
    guest(tmp_path,output,image,{name:inputs/name for name in ['fixture.ko','provider.ko','controller']},
          launch,'native_returns',memory_mib=2048,timeout_seconds=120,retire_staging=True)
    def read(name):return gzip.decompress((output/'native_returns'/(name+'.gz')).read_bytes()).decode()
    assert read('controller.rc').strip()=='0',read('controller.stderr')
    assert read('rmmod.rc').strip()=='0',read('rmmod.stderr')
    rows=list(csv.DictReader(io.StringIO(read('checks.csv'))))
    assert rows and all(r['passed']=='1' for r in rows)
    assert {'return_selected_callback','return_scalar_retired','return_pointer_still_stored','return_new_native',
            'return_before_provider_unloaded' if before else 'return_provider_retained'} <= {r['check'] for r in rows}
    if not before:assert 'return_after_detach_callable' in {r['check'] for r in rows}


@pytest.mark.guest
@pytest.mark.parametrize('mode', ['objects', 'linux_work_view', 'linux_work', 'section_storage', 'ambiguous_holders', 'storage_identity', 'function_views', 'independent_functions', 'private_holders', 'private_callers', pytest.param('constant_results',marks=pytest.mark.function_check), 'table', 'mapping', 'writable_mapping', 'image', 'dynamic', 'deferred', 'initializers', 'initializer_views', 'syscall_table_views', 'inherited_table_views', 'inherited_function_views', 'caller_views', 'syscall_holders', 'module_rules', 'bindings', 'callbacks', 'contexts', 'prototypes', 'unions', 'nulls', 'preparation'])
def test_generated_operations(request,tmp_path,mode):
    variable = {'objects':'RT_GENERATED_OPERATIONS_INPUTS', 'linux_work':'RT_LINUX_WORK_INPUTS', 'linux_work_view':'RT_LINUX_WORK_VIEW_INPUTS', 'section_storage':'RT_SECTION_STORAGE_INPUTS', 'ambiguous_holders':'RT_AMBIGUOUS_HOLDER_INPUTS', 'storage_identity':'RT_STORAGE_IDENTITY_INPUTS', 'function_views':'RT_FUNCTION_VIEW_INPUTS', 'independent_functions':'RT_INDEPENDENT_FUNCTION_INPUTS', 'private_holders':'RT_PRIVATE_HOLDER_INPUTS', 'private_callers':'RT_PRIVATE_CALLER_INPUTS', 'constant_results':'RT_CONSTANT_RESULT_INPUTS', 'image':'RT_IMAGE_OPERATIONS_INPUTS', 'dynamic':'RT_DYNAMIC_OPERATIONS_INPUTS', 'deferred':'RT_DEFERRED_OPERATIONS_INPUTS', 'initializers':'RT_INITIALIZER_OPERATIONS_INPUTS', 'initializer_views':'RT_INITIALIZER_VIEW_INPUTS', 'syscall_table_views':'RT_INITIALIZER_VIEW_INPUTS', 'inherited_table_views':'RT_INITIALIZER_VIEW_INPUTS', 'inherited_function_views':'RT_INITIALIZER_VIEW_INPUTS', 'caller_views':'RT_CALLER_VIEW_INPUTS', 'syscall_holders':'RT_SYSCALL_HOLDER_INPUTS', 'writable_mapping':'RT_WRITABLE_OPERATIONS_INPUTS', 'module_rules':'RT_MODULE_RULE_INPUTS', 'bindings':'RT_BINDING_OPERATIONS_INPUTS', 'callbacks':'RT_CALLBACK_OPERATIONS_INPUTS', 'contexts':'RT_CONTEXT_OPERATIONS_INPUTS', 'prototypes':'RT_PROTOTYPE_OPERATIONS_INPUTS', 'unions':'RT_UNION_OPERATIONS_INPUTS', 'nulls':'RT_NULL_OPERATIONS_INPUTS', 'preparation':'RT_PREPARATION_OPERATIONS_INPUTS'}.get(mode, 'RT_TABLE_ONLY_OPERATIONS_INPUTS')
    supplied=os.environ.get(variable)
    if not supplied:pytest.skip('set '+variable)
    inputs=Path(supplied);image=request.config.getoption('--kernel-image');raw=request.config.getoption('--guest-results')
    ambiguous_holders=mode=='ambiguous_holders'
    if ambiguous_holders:
        catalog=json.loads((inputs/'catalog.json').read_text())
        entries=[e for e in catalog['entries'] if e['symbol']=='v_storage_method']
        assert len({e['address'] for e in entries})>1 and all(e['private_to_holders'] for e in entries)
        methods={f['function'] for f in catalog['functions'] if f['source_name']=='v_storage_method'}
        holders=[set(c['members'])&methods for c in catalog['components'] if set(c['members'])&methods]
        assert methods and all(len(h)==1 for h in holders) and set.union(*holders)==methods
        mode='section_storage'
    independent_functions=mode=='independent_functions'
    if independent_functions:mode='function_views'
    private_callers=mode=='private_callers'
    private_holders=mode=='private_holders' or private_callers
    if private_holders:
        catalog=json.loads((inputs/'catalog.json').read_text())
        member='v_ops_private' if private_callers else 'v_ops_step'
        entry=next(e for e in catalog['entries'] if e['symbol']==member)
        assert entry['entry_kind']=='ftrace' and entry['private_to_holders']
        holder=next(c for c in catalog['components'] if member in c['members'])
        if private_callers:
            assert holder['id']=='function:v_ops_step'
            assert set(holder['members'])=={'v_ops_step',member}
            assert holder['entry_bindings']==[dict(function='v_ops_step',target='v_ops_step')]
        else:
            assert holder['id']=='operations:v_ops_callbacks' and holder['entry_bindings']==[]
        mode='image'
    constant_results=mode=='constant_results'
    full_result_holders=False
    if constant_results:
        catalog=json.loads((inputs/'catalog.json').read_text())
        entry=next(e for e in catalog['entries'] if e['symbol']=='v_ops_constant_result')
        assert entry['entry_kind'] in ('ftrace', 'reserved_instruction', 'native_instruction')
        member=next(f for f in catalog['functions'] if f['function']=='v_ops_constant_result')
        assert 'v_ops_step' in member['native_copies']
        holders=[c for c in catalog['components'] if {'v_ops_constant_result','v_ops_step'} <= set(c['members'])]
        assert holders
        if not entry.get('private_to_holders',False):
            holder=next(c for c in holders if c['id']=='function:v_ops_step')
            assert holder['entry_bindings']==[dict(function='v_ops_step',target='v_ops_step')]
        prepared=json.loads((inputs/'image'/'catalog.json').read_text())['components']
        full_result_holders=any(c['id']!='function:v_ops_step' for c in prepared)
        if full_result_holders:
            expected={c['id'] for c in catalog['components'] if
                'v_ops_constant_result' in c['members']+c.get('source_functions',[])}
            assert expected <= {c['id'] for c in prepared}  # The version may also update other members.
        mode='image'
    selected_values=inputs/'selected-values.json'
    selected_step,selected_other=(map(int,json.loads(selected_values.read_text()))
                                  if selected_values.exists() else (337,449))
    assert image and raw
    if mode!='objects':raw=raw/('ambiguous_holders' if ambiguous_holders else 'independent_functions' if independent_functions else mode)
    raw.mkdir(parents=True,exist_ok=True)
    writable=mode=='writable_mapping'
    if writable:mode='mapping'
    syscall_holder=mode=='syscall_holders'
    caller_view=mode=='caller_views'
    inherited_function=mode=='inherited_function_views'
    inherited_provider=mode=='inherited_table_views'
    syscall_table=mode in ('syscall_table_views','inherited_table_views')
    initializer_view=mode in ('initializer_views','syscall_table_views','inherited_table_views','inherited_function_views','caller_views')
    # Image publication also uses the default per-view data mapping. Every
    # cgroup table case needs the same CPU and PTI setup as explicit mappings.
    scoped_image=mode in ('image','callbacks','contexts','prototypes','unions','nulls','preparation')
    data_mapping=mode in ('mapping','storage_identity','section_storage','linux_work_view','function_views') or initializer_view or syscall_holder or scoped_image
    initializer=mode in ('initializers','initializer_views','syscall_table_views','inherited_table_views','inherited_function_views','caller_views')
    deferred=mode in ('deferred','initializers','initializer_views','syscall_table_views','inherited_table_views','inherited_function_views','caller_views','syscall_holders')
    if deferred:
        catalog=json.loads((inputs/'catalog.json').read_text())
        holder=next(c for c in catalog['components'] if c['id']==('function:__x64_sys_getpgid' if syscall_holder else 'operations:v_ops_initializers' if initializer else 'function:v_ops_initialize'))
        assert {'v_ops_work','v_ops_timer'} <= set(holder['private_members'])
        assert holder['entry_points']==(['__x64_sys_getpgid'] if syscall_holder else ['v_ops_initialize'])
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
    if mode=='function_views':
        files={'controller':inputs/'controller','fixture.ko':inputs/'fixture.ko',
               'first.o':inputs/'v_ops_step-330.o','next.o':inputs/'v_ops_step-3330.o',
               'image-link':toolchain.path('image-link')}
        for path in (inputs/'image').iterdir():
            if path.is_file():files['image/'+path.name]=path
    if mode=='storage_identity':
        files={'controller':inputs/'controller','fixture.ko':inputs/'fixture.ko',
               'profile.o':inputs/'profile.o','lower.img':inputs/'lower.img','image-link':toolchain.path('image-link'),
               'profile-image/object-0.o':inputs/'profile.o','profile-image/object-1.o':inputs/'profile.o'}
    if mode in ('linux_work','linux_work_view'):
        files={'controller':inputs/'controller','fixture.ko':inputs/'fixture.ko','image-link':toolchain.path('image-link')}
        for path in (inputs/'image').iterdir():
            if path.is_file():files['image/'+path.name]=path
    if mode=='section_storage':
        files={'controller':inputs/'controller','fixture.ko':inputs/'fixture.ko',
               'first.o':inputs/'first.o','image-link':toolchain.path('image-link')}
        for path in (inputs/'image').iterdir():
            if path.is_file():files['image/'+path.name]=path
    if mode=='objects':files['bpftool']=inputs/'bpftool'
    if mode=='module_rules':
        files['peer-fixture.ko']=inputs/'peer-fixture.ko'
        files['scoped.o']=inputs/'scoped.o'
        files['renamed-scoped.o']=inputs/'renamed-scoped.o'
        files['renamed-step.o']=inputs/'renamed-step.o'
    if mode in ('image','dynamic','bindings','callbacks','contexts','prototypes','unions','nulls'):
        files={'controller':inputs/'controller','fixture.ko':inputs/'fixture.ko','image-link':toolchain.path('image-link')}
        for directory in (['image'] if constant_results else ['image','bad-image','conflict-image'] if mode in ('image','callbacks','contexts','prototypes','unions','nulls') else ['image','missing-target-image','bad-target-image'] if mode=='bindings' else ['image']):
            for path in (inputs/directory).iterdir():
                if path.is_file():files[directory+'/'+path.name]=path

    kernel_build = os.environ.get('RT_KERNEL_BUILD')
    if kernel_build:
        root = Path(__file__).resolve().parents[2]
        build = Path(kernel_build).resolve()
        module = tmp_path/'fixture'
        module.mkdir()
        # Retain the fixture recipe's case flags, but rebuild its C ABI
        # against the selected image SDK rather than reusing another .ko.
        (module/'Makefile').write_bytes((inputs/'Makefile').read_bytes())
        (module/'operations_entry_body.c').write_bytes(
            Path(__file__).with_name('operations_entry_fixture.c').read_bytes())
        additional = additional_symbols(build/'vmlinux.symvers',
                                        build/'Module.symvers', module/'sdk.symvers')
        command = ['make', '-C', root/'kernel', 'O='+str(build),
                   'LLVM=-18', 'M='+str(module),
                   'KBUILD_EXTRA_SYMBOLS='+str(additional),
                   'KCFLAGS=-I'+str(root/'kernel/kernel/ebpfos'), 'modules']
        if os.environ.get('RT_NATIVE_PAHOLE'):
            command.append('PAHOLE='+os.environ['RT_NATIVE_PAHOLE'])
        run_logged(command, raw/'module.log.gz', env=None)
        files['fixture.ko'] = module/'operations_entry_fixture.ko'

        # The retained plan names allocations in the old provider. Rebuilds
        # can reorder its local data even with the same source declarations.
        native = ELF(files['fixture.ko'], load_data=False)
        allocations = {native.symbol_name(symbol):
                       (native.sections[section].name,
                        symbol[4]-native.sections[section].header[3])
                       for symbol, section in zip(native.symbols, native.symbol_sections)
                       if symbol[1] & 15 == 1 and isinstance(section, int)
                       and 0 < section < len(native.sections)}
        for name, source in list(files.items()):
            if Path(name).name != 'operations.tsv':
                continue
            rows = [line.split(chr(9)) for line in source.read_text().splitlines()]
            for row in rows:
                if len(row) == 7:
                    section, offset = allocations[row[1]]
                    row[5], row[6] = section, str(offset)
            refreshed = tmp_path/'provider-bindings'/name
            refreshed.parent.mkdir(parents=True, exist_ok=True)
            refreshed.write_text(''.join(chr(9).join(row)+chr(10) for row in rows))
            files[name] = refreshed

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
    if mode in ('linux_work','linux_work_view'):
        command='''echo 1 > /proc/sys/net/core/bpf_jit_kallsyms
/controller --linux-work > /output/native.stdout 2> /output/native.stderr
native_rc=$?
RT_LINUX_WORK_COMPILED=1 /image-link --result /output/linux-work.json /image/image.tsv -- /controller --linux-work > /output/controller.stdout 2> /output/controller.stderr
rc=$?
echo "$rc" > /output/controller.rc
RT_LINUX_WORK_PHASE=restored /controller --linux-work > /output/restored.stdout 2> /output/restored.stderr
echo "$?" > /output/restored.rc
echo "$native_rc" > /output/native.rc'''
    if mode=='linux_work_view':
        command='''/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir /sys/fs/cgroup/linux-work /sys/fs/cgroup/linux-work-peer
'''+command.replace('RT_LINUX_WORK_COMPILED=1 /image-link',
                   'RT_LINUX_WORK_VIEW=1 RT_LINUX_WORK_COMPILED=1 /image-link').replace(
                   '/output/linux-work.json /image/image.tsv',
                   '/output/linux-work.json --module operations_entry_fixture --cgroup /sys/fs/cgroup/linux-work /image/image.tsv')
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
    if constant_results:
        command=command[:command.index('for attempt in bad-image conflict-image;')]+'''echo "$native_rc" > /output/native.rc
echo "$restored_rc" > /output/restored.rc
'''
    if private_callers:command='export RT_FUNCTION_VIEW_CONTROLS=1\n'+command
    elif private_holders:command='export RT_PRIVATE_HOLDER_CONTROLS=1\n'+command
    if preparation:command='export RT_PREPARE_ACTIVE_VIEW=1\n'+command
    if deferred:command='export RT_DEFERRED_HOLDER=1\n'+command
    if initializer:command='export RT_INITIALIZER_TABLE=1\n'+command
    if initializer_view:command='export RT_INITIALIZER_VIEW=1\n'+command
    if syscall_table:command='export RT_SYSCALL_TABLE_ROOT=1\n'+command
    if inherited_function:command='export RT_INHERITED_FUNCTION_PROVIDER=1\n'+command
    if inherited_provider:command='export RT_INHERITED_TABLE_PROVIDER=1\n'+command
    if syscall_holder:command='export RT_SYSCALL_HOLDER=1\n'+command
    if caller_view:command='export RT_CALLER_CHAIN=1\n'+command
    if writable:command='export RT_WRITABLE_BINDING=1\n'+command
    if mode=='storage_identity':command='''/bin/busybox mkdir -p /lower /sys/kernel/tracing
/bin/busybox losetup /dev/loop0 /lower.img
/bin/busybox mount -t ext4 /dev/loop0 /lower
'''+command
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
'''.replace('@COMMAND@', command).replace('@MODULES@','operations_entry_fixture operations_peer_fixture' if mode=='module_rules' else 'operations_entry_fixture').replace('@MODE@', {'objects':'','linux_work':'','linux_work_view':'','section_storage':'--section-storage','function_views':'--function-views','storage_identity':'--storage-identity','table':'--table-entry','mapping':'--mapping-entry','image':'','dynamic':'','module_rules':'--module-rules','bindings':'','callbacks':'','contexts':'','prototypes':'','unions':'','nulls':''}[mode]).replace('@DYNAMIC@', '--dynamic-bindings' if mode=='bindings' else '--dynamic-lifetime')
    if ambiguous_holders:launch=launch.replace('--section-storage','--section-image')
    if independent_functions:launch=launch.replace('--function-views','--independent-functions')
    launch=launch.replace('--observe 337 449 ',f'--observe {selected_step} {selected_other} ')
    if constant_results:
        launch='export RT_FUNCTION_VIEW_CONTROLS=1\nexport RT_TABLE_VIEW_CONTROLS=1\n'+launch
        launch=launch.replace('/image-link --module','/image-link --result /output/constant-result-image.json --module',1)
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),files={k:str(v)for k,v in files.items()},launch=launch),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True,
          extra_qemu_args=('-cpu','host,pcid=off,la57=off') if data_mapping else (),
          kernel_args='pti=off mitigations=off' if data_mapping else '')
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes()).decode()
    for name in ['insmod','controller','rmmod']:assert read(name+'.rc').strip()=='0',read(name+'.stderr')
    if constant_results:
        for phase in ['native','selected','restored']:
            checks=list(csv.DictReader(io.StringIO(read(phase+'-checks.csv'))))
            assert checks and all(c['passed']=='1' for c in checks)
            assert {'function_stock_entry','function_direct_call','function_observed_mapping',
                    'function_observed_native_bytes','original_table_address','table_observed_mapping'} <= {c['check'] for c in checks}
        for phase in ['native','restored']:assert read(phase+'.rc').strip()=='0'
        assert f'observed,{selected_step},{selected_other}\n' in read('controller.stdout')
        receipt=json.loads(read('constant-result-image.json'))
        expected={m for c in prepared for m in c['members']}
        assert expected=={r['function'] for r in receipt['functions']}
        copies={m:set() for m in expected}
        for entry in json.loads((inputs/'image'/'entries.json').read_text()):
            for member in entry['members']:
                copies[member].add((entry['target'],entry['program']))
        for row in receipt['functions']:
            assert copies[row['function']]=={(c['load']['target'],c['load']['program']) for c in row['copies']}
            assert row['tier'] in (('verified','trusted') if full_result_holders else ('verified',))
            for copy in row['copies']:
                load=copy['load']
                assert load['publication']['published'] and load['publication']['restored']
                if load['tier']=='trusted':
                    assert load['verified_error']<0 and load['rejection']
        return
    if mode in ('linux_work','linux_work_view'):
        for phase in (('native','selected','restored','peer') if mode=='linux_work_view' else ('native','selected','restored')):
            if phase not in ('selected','peer'):assert read(phase+'.rc').strip()=='0',read(phase+'.stderr')
            checks=list(csv.DictReader(io.StringIO(read('linux-work-'+phase+'.csv'))))
            assert checks and all(c['passed']=='1' for c in checks)
            assert {'linux_work_result','linux_work_callback_identity',
                    'linux_work_namespaces','linux_work_private_mounts','linux_work_hostname'} <= {c['check'] for c in checks}
        if mode=='linux_work_view':
            selected=list(csv.DictReader(io.StringIO(read('linux-work-selected.csv'))))
            assert {'linux_core_function_context','linux_work_peer_exit'} <= {c['check'] for c in selected}
        receipt=json.loads(read('linux-work.json'))
        assert all(f['tier'] in ('verified','trusted') for f in receipt['functions'])
        return
    if mode=='function_views':
        checks=list(csv.DictReader(io.StringIO(read('checks.csv'))))
        assert checks and all(c['passed']=='1' for c in checks)
        assert {'function_stock_entry','function_program_verified',
                'function_first_view','function_second_view',
                'function_updated_first','function_updated_second','function_original_bytes',
                'function_unchanged_holder','function_mapping_restored','function_image_publication',
                'function_image_rollback'} <= {c['check'] for c in checks}
        if independent_functions:
            assert {'function_independent_scope','function_scope_policy_verified',
                    'function_scope_policy_update','function_same_scope_conflict',
                    'function_ancestor_scope_conflict','function_global_scope_conflict',
                    'function_bad_scope_refused','function_scope_outside_native',
                    'function_descendant_selected','function_first_scope_native',
                    'function_remaining_scope','function_last_scope_detach'} <= {c['check'] for c in checks}
        else:
            assert {'function_publication','function_policy_update'} <= {c['check'] for c in checks}
        image_checks=list(csv.DictReader(io.StringIO(read('function-image-checks.csv'))))
        assert image_checks and all(c['passed']=='1' for c in image_checks)
        receipt=json.loads(read('function-image.json'))
        assert all(f['tier']=='verified' for f in receipt['functions'])
        return
    if mode=='section_storage':
        checks=list(csv.DictReader(io.StringIO(read('checks.csv'))))
        assert checks and all(c['passed']=='1' for c in checks)
        assert {'section_no_patchable_entry','section_image_publication','section_image_rollback'} <= {c['check'] for c in checks}
        if not ambiguous_holders:
            assert {'section_program_verified','section_without_symbol_anchor','section_independent_storage',
                    'section_distinct_variables','section_simultaneous_rules','section_other_rule_survives',
                    'section_independent_detach'} <= {c['check'] for c in checks}
        else:
            assert 'section_values,337,3337\n' in read('controller.stdout')
        image_checks=list(csv.DictReader(io.StringIO(read('section-image-checks.csv'))))
        assert image_checks and all(c['passed']=='1' for c in image_checks)
        receipt=json.loads(read('section-image.json'))
        loads=[c['load'] for f in receipt['functions'] for c in f['copies']]
        assert loads and all(c['tier']=='verified' for c in loads)
        return
    if mode=='storage_identity':
        checks=list(csv.DictReader(io.StringIO(read('checks.csv'))))
        assert checks and all(c['passed']=='1' for c in checks)
        assert {'profile_verified','one_profile_selected','peer_profiles_native','profile_rollback',
                'distinct_btf_variables_select_distinct_storage','ambiguous_profile_name',
                'profile_image_publication','profile_image_rollback'} <= {c['check'] for c in checks}
        image_checks=list(csv.DictReader(io.StringIO(read('profile-image-checks.csv'))))
        assert image_checks and all(c['passed']=='1' for c in image_checks)
        assert {'image_profiles_selected','image_peer_profiles_native'} <= {c['check'] for c in image_checks}
        receipt=json.loads(read('profile-image.json'))
        assert all(c['load']['tier']=='verified' for f in receipt['functions'] for c in f['copies'])
        return
    if mode=='module_rules':
        assert read('insmod-peer.rc').strip()=='0',read('insmod-peer.stderr')
        checks=list(csv.DictReader(io.StringIO(read('checks.csv'))))
        assert checks and all(c['passed']=='1' for c in checks)
        assert {'first_module_rule','independent_module_rule','colliding_module_btf_ordinals',
                'same_native_address_conflicts','source_module_retained','module_rule_detach',
                'same_programs_reused','module_wrong_export_rejected','mixed_scopes_in_one_set','mixed_rule_detach',
                'legacy_does_not_guess_module','legacy_vmlinux_root','legacy_root_detach',
                'unselected_native','scoped_component_verified','scoped_component_distinct_providers',
                'scoped_component_bind','scoped_reopened_bind','scoped_component_peer_native',
                'scoped_component_restored','scoped_component_unpin',
                'scoped_component_module_retained','scoped_renamed_complete',
                'renamed_global_link','renamed_global_reopened_link',
                'renamed_global_selected','renamed_global_restored',
                'renamed_global_other_provider_native','renamed_global_peer_restored'} <= {c['check'] for c in checks}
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
        if syscall_holder:assert {'syscall_holder_initialized','syscall_holder_restored','independent_group_syscall_native'} <= {c['check'] for c in checks}
        if caller_view:assert 'patchable_helper_stays_shared' in {c['check'] for c in checks}
        if inherited_function:assert {'inherited_function_id','inherited_function_publication',
                                     'explicit_core_function_selected','explicit_core_function_restored',
                                     'inherited_function_alias_refused'} <= {c['check'] for c in checks}
        if inherited_provider:
            assert {'module_storage_owner','module_uses_shared_record','inherited_actual_owner',
                    'inherited_table_populated'} <= {c['check'] for c in checks}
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
        observations=[line for line in log.splitlines() if ',' in line]
        assert len(observations)==len(set(observations)), 'fork duplicated buffered observations'
        target='__x64_sys_getpgid' if syscall_holder else 'v_ops_native_initialize' if mode=='bindings' else 'v_ops_initialize'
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
            if private_callers:
                assert {'function_stock_entry','function_direct_call',
                        'function_observed_mapping','function_observed_native_bytes'} <= {c['check'] for c in checks}
        for phase in ['native','restored']:assert read(phase+'.rc').strip()=='0'
        for attempt in (['bad-image','conflict-image','unmarked-image','wrong-source-image'] if mode=='nulls' else ['bad-image','conflict-image']):
            assert read(attempt+'.rc').strip()!='0'
            assert read(attempt+'-observed.rc').strip()=='0'
            assert 'loaded\t' in read(attempt+'.stdout') and 'linked\t' not in read(attempt+'.stdout')
            assert not (raw/'run'/(attempt+'-workload.gz')).exists()
        log=read('controller.stdout')
        for target in {line.split('\t')[2] for line in (inputs/'image/image.tsv').read_text().splitlines()}:
            assert f'loaded\t{target}\tverified\t' in log
        linked=1 if private_callers else 0
        assert f'linked\t{linked}\n' in log and f'restored\t{linked}\n' in log
        assert f'observed,{selected_step},{selected_other}\n' in log
        return
    checks=list(csv.DictReader(io.StringIO(read('checks.csv'))));assert checks and all(c['passed']=='1'for c in checks)
    if mode!='objects':
        names={c['check'] for c in checks}
        assert {'original_has_no_entry','selected_table_only','restored_table_only'}<=names
        assert ('no_text_targets' if mode=='table' else 'original_table_address') in names
        return
    maps=[m for m in json.loads(read('map.json'))if m['type']=='operations']
    assert len(maps)==3 and all(m['operations_type_id']and m['original_variable_btf_id']for m in maps)
    links=[l for l in json.loads(read('link.json'))if l['type']=='entry']
    assert len(links)==1 and len(links[0]['operations_ids'])==1
