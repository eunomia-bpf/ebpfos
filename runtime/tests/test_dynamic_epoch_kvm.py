"""Dynamic live populations migrate through verified and native callbacks."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import struct
import subprocess

import pytest
from tools.kvm_guest import case_arguments, guest


def options(request):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path)
    parser.add_argument('--plan', action='store_true')
    parser.add_argument('--group', action='store_true')
    parser.add_argument('--lifetime', action='store_true')
    parser.add_argument('--shared-owner', action='store_true')
    parser.add_argument('--capture', action='store_true')
    parser.add_argument('--spans', action='store_true')
    parser.add_argument('--preserve', action='store_true')
    parser.add_argument('--grow', action='store_true')
    parser.add_argument('--nested', action='store_true')
    return parser.parse_args(case_arguments(request.config.getoption('--guest-config'),
                                            request.node.nodeid) or [])


@pytest.mark.guest
@pytest.mark.parametrize('mode',['native','verified'])
def test_dynamic_epoch(request,tmp_path,mode, *, dynamic_epoch_preserve=None, dynamic_epoch_grow=None, dynamic_epoch_nested=None):
    args=options(request)
    supplied=args.inputs
    if not supplied:pytest.skip('add dynamic epoch inputs to --guest-config for this test')
    inputs=Path(supplied);image=request.config.getoption('--kernel-image');raw=request.config.getoption('--guest-results')
    assert image and raw
    raw=raw/mode;raw.mkdir(parents=True,exist_ok=True)
    memory=subprocess.check_output(['free','-g'],text=True);(raw/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1])>=6
    files={name:inputs/name for name in ['controller','fixture.ko','forward.o','reverse.o']}
    if args.plan:
        files['targets.txt']=inputs/'targets.txt'
    preserved=bool(args.preserve if dynamic_epoch_preserve is None else dynamic_epoch_preserve)
    growing=bool(args.grow if dynamic_epoch_grow is None else dynamic_epoch_grow)
    layout=json.loads((inputs/'layout.json').read_text())if preserved or growing else{}
    record_bytes=max(layout['old_size'],layout['new_size'])if layout else 16
    grouped=args.group
    nested=bool(args.nested if dynamic_epoch_nested is None else dynamic_epoch_nested)
    command='/controller'+(' --native'if mode=='native'else'')+(' --group'if grouped else'')
    launch='''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
@COMMAND@ > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
attempt=0
while :; do
 /bin/busybox rmmod dynamic_epoch_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 module_rc=$?
 if [ "$module_rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt+1)); /bin/busybox sleep 0.1
done
echo "$module_rc" > /output/rmmod.rc
exit "$module_rc"
'''.replace('@COMMAND@',command)
    (raw/'config.json').write_text(json.dumps(dict(image=str(image),files={k:str(v)for k,v in files.items()},launch=launch,
        mode=mode,record_bytes=record_bytes,preserved_fields=layout.get('preserved_in_place',[]),scope='bounded source allocator and private live list; native enumeration and snapshot/commit/restore; general ownership discovery unfinished'),indent=2)+'\n')
    guest(tmp_path,raw,image,files,launch,'run',memory_mib=2048,timeout_seconds=180,retire_staging=True)
    def read(name):return gzip.decompress((raw/'run'/(name+'.gz')).read_bytes())
    for name in ['insmod','controller','rmmod']:assert read(name+'.rc').strip()==b'0',read(name+'.stderr').decode()
    checks=list(csv.DictReader(io.StringIO(read('checks.csv').decode())))
    assert checks and all(row['passed']=='1'for row in checks)
    names={row['check']for row in checks}
    assert {'count_bound','partial_failure','address_reused','old_frame_refused','reverse_range_refused',
            'reverse_current','detach_inverse','empty_forward'}<=names
    assert ('no_native_conversion'if mode=='verified'else'native_conversion_executed')in names
    if args.plan:
        assert 'planned_targets'in names and 'heap_address'in names
    if args.lifetime:
        assert {'lifetime_frame_refused','no_lifetime_frame_migration','lifetime_return'}<=names
    if args.shared_owner:
        assert {'peer_allocation','primary_allocation'}<=names
    states=list(csv.DictReader(io.StringIO(read('states.csv').decode())))
    phases=['initial','before','after-count-refusal','after-partial','forward',
        'new-objects','before-range-refusal','after-range-refusal','reverse-current','old-objects',
         'before-detach','after-detach','empty-old','empty-new','after-empty-create','after-last-close']
    if args.capture:
        phases[phases.index('after-count-refusal'):phases.index('after-count-refusal')]=['after-workspace-'+str(i)for i in range(1,7)]
        assert {'workspace_alias_refused','no_workspace_alias_commit'}<=names
        for i in range(1,7):
            assert read('after-workspace-'+str(i)+'.bin')==read('before.bin')
            assert read('after-workspace-'+str(i)+'.secondary.bin')==read('before.secondary.bin')
    spans=args.spans
    if spans:
        phases[phases.index('forward'):phases.index('forward')]=['after-duplicate','after-overlap']
        phases.insert(phases.index('before-range-refusal'),'after-reverse-overlap')
        assert {'duplicate_object_refused','overlapping_objects_refused','reverse_overlap_refused'}<=names
        for phase in ['after-duplicate','after-overlap']:assert read(phase+'.bin')==read('before.bin')
        assert read('after-reverse-overlap.bin')==read('new-objects.bin')
    if nested:
        phases[phases.index('reverse-current'):phases.index('reverse-current')]=['before-nested-range','after-nested-range']
        assert 'nested_reverse_range_refused'in names
        assert read('before-nested-range.bin')==read('after-nested-range.bin')
    if grouped:
        phases[phases.index('forward'):phases.index('forward')]=['after-second-count','after-second-partial']
        phases.insert(phases.index('forward')+1,'after-second-range')
        phases.insert(phases.index('old-objects'),'after-early-failure')
        if spans:
            phases[phases.index('forward'):phases.index('forward')]=['after-cross-duplicate','after-cross-overlap']
            phases.insert(phases.index('before-range-refusal'),'after-reverse-cross-duplicate')
            assert {'duplicate_population_refused','overlapping_populations_refused','reverse_cross_duplicate_refused'}<=names
            for phase in ['after-cross-duplicate','after-cross-overlap']:
                assert read(phase+'.bin')==read('before.bin')
                assert read(phase+'.secondary.bin')==read('before.secondary.bin')
            assert read('after-reverse-cross-duplicate.bin')==read('new-objects.bin')
            assert read('after-reverse-cross-duplicate.secondary.bin')==read('new-objects.secondary.bin')
        assert {'second_count_bound','prepare_all_before_commit','second_partial_failure',
                'second_conversion_refused','convert_all_before_commit','unvisited_not_restored'}<=names
        for phase in phases:assert len(read(phase+'.secondary.bin'))==48
        for phase in ['after-second-count','after-second-partial']:
            assert read('before.bin')==read(phase+'.bin')
            assert read('before.secondary.bin')==read(phase+'.secondary.bin')
    assert [row['phase']for row in states]==phases
    for row in states:
        data=read(row['phase']+'.bin');stride=16+record_bytes;assert len(data)==int(row['objects'])*stride
        total=0
        for at in range(0,len(data),stride):
            _,address=struct.unpack_from('<QQ',data,at);assert address
            if row['layout']=='1':
                a,=struct.unpack_from('<Q',data,at+16)
                b,=struct.unpack_from('<Q',data,at+16+(record_bytes-8 if preserved else 8))
            else:
                a,b=struct.unpack_from('<II',data,at+16)
                spare,=struct.unpack_from('<Q',data,at+16+record_bytes-8);assert spare==0
            total+=a+b
        assert total==int(row['sum'])
    if preserved:
        assert 'preserved_state'in names
        def retained(phase):
            data=read(phase+'.bin');stride=16+record_bytes;result={}
            for at in range(0,len(data),stride):
                identity,=struct.unpack_from('<Q',data,at)
                result[identity]=b''.join(data[at+16+field['offset']:at+16+field['offset']+field['bytes']]
                    for field in layout['preserved_in_place'])
            return result
        for before,after in [('before','forward'),('before','after-partial'),
                ('before-range-refusal','after-range-refusal'),('before-range-refusal','reverse-current'),
                ('before-detach','after-detach'),('after-empty-create','after-last-close')]:
            assert retained(before)==retained(after)
        assert any(any(values)for values in retained('before').values())
    if args.plan:
        heap_by_id={}
        for row in states:
            phase=row['phase'];data=read(phase+'.bin');heap=read(phase+'.heap.bin')
            assert len(heap)==int(row['objects'])*8
            for index in range(int(row['objects'])):
                identity,=struct.unpack_from('<Q',data,index*(16+record_bytes))
                address,=struct.unpack_from('<Q',heap,index*8);assert address
                assert heap_by_id.setdefault(identity,address)==address
    assert read('before.bin')==read('after-count-refusal.bin')==read('after-partial.bin')
    assert read('before-range-refusal.bin')==read('after-range-refusal.bin')
