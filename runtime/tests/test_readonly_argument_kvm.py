"""Fixed read-only global contracts retain bounds and caller provenance."""
import csv
import errno
import gzip
import io
import os
import struct
from pathlib import Path

import pytest
from functools import partial
from tools.aot.elf import btf_types
from tools.common import run_logged
from runtime.tests.fixtures.safety_policy import check_readonly_arguments
from tests.toolchain import build,libbpf
from tools.kvm_guest import guest

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_readonly_argument(request,tmp_path, *, baseline=None, previous=None):
    image=request.config.getoption('--kernel-image');output=request.config.getoption('--guest-results')
    if image is None or output is None:pytest.fail('provide --kernel-image and --guest-results')
    output=output/'readonly-argument';output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    run = partial(run_logged, commands=commands, record_output=True, text=True, check=__debug__, failure=lambda result, label, expected: AssertionError((result.args, result.stdout, result.stderr)))
    source=output/'source.c';source.write_bytes((ROOT/'runtime/measure/readonly_argument.bpf.c').read_bytes())
    plugin=build('btf_type_pass.cpp',plugin=True)
    files = {}
    # The enclosing record keeps its inferred read interface even if a
    # loaded pointer needs its own layout check. Never promote that input.
    def check_profile(ir, nominal, label):
        definition = next(line for line in ir.splitlines()
                          if line.startswith('define ') and '@profile(' in line)
        for attr in ('"ebpfos.typed.object"', '"ebpfos.inferred.read.object"'):
            assert (attr in definition) == nominal, (label, definition)
        tags = [line for line in ir.splitlines() if '!"btf_decl_tag"' in line]
        if nominal:
            assert len(tags) == 1 and '!"arg:untrusted"' in tags[0], (label, tags)
        else:
            assert not tags, (label, tags)

    fixture=tmp_path/'pointee.c'
    native='typedef unsigned long word; struct child { word value; }; struct middle { struct child *next; }; struct holder { struct middle *middle; word spare; }; word profile(const struct holder *p) { return p->middle->next ? p->middle->next->value : 0; }'
    fixture.write_text(native)
    native_flags=['clang-18','-target','bpf','-O2','-g','-fstandalone-debug','-fno-delete-null-pointer-checks','-c',fixture,'-o']
    run([*native_flags, tmp_path / 'pointee-incomplete.o'], record=output / 'commands.json', env=None, expected=0).stdout
    # Force complete BTF for the accessed intermediate and its opaque child.
    fixture.write_text(native+' struct middle native_middle; struct child native_child;')
    run([*native_flags, tmp_path / 'pointee-native.o'], record=output / 'commands.json', env=None, expected=0).stdout
    for label,child,prefix,access,nominal in (
        ('opaque','struct child;','',False,True),
        ('unused-layout','struct child { word extra,value; };','',False,True),
        ('matching-access','struct child { word value; };','',True,True),
        ('changed-access','struct child { word extra,value; };','',True,True),
        ('changed-owner','struct child;','word prefix;',False,False),
        ('indirect','struct child;','',False,True),
        ('call-target','struct child;','',False,False),
        ('phi','struct child;','',False,True),
        ('select','struct child;','',False,True),
        ('joined-target','struct child;','',False,True),
        ('joined-changed-access','struct child { word extra,value; };','',False,True)):
        expression=('consumer(p)' if label=='indirect' else '((word (*)(void))p)()' if label=='call-target' else 'p->middle->next ? p->middle->next->value : 0' if access else 'p->middle->next != 0')
        declarations='extern word (*consumer)(const struct holder *); extern word consume_child(const struct child *); extern void observe(const struct child *),touch(void); extern word choose; extern struct child *other;'
        prefix_body=''
        if label in ('phi','joined-target','joined-changed-access'):
            prefix_body='struct child *next=p->middle->next; observe(next); if(choose) {touch(); next=p->middle->next;} '
            expression='((word (*)(void))next)()' if label=='joined-target' else '*(const word *)next' if label=='joined-changed-access' else 'consume_child(next)'
        if label=='select':
            prefix_body='struct child *next=*(struct child *volatile *)&p->middle->next; '
            expression='consume_child(choose ? next : other)'
        fixture.write_text('typedef unsigned long word; '+child+' struct middle { struct child *next; }; struct holder { '+prefix+' struct middle *middle; word spare; }; '+declarations+' word profile(const struct holder *p) { '+prefix_body+'return '+expression+'; }')
        original=tmp_path/(label+'.bc');typed=tmp_path/(label+'-typed.bc')
        run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fstandalone-debug', '-fno-delete-null-pointer-checks', '-emit-llvm', '-c', fixture, '-o', original], record=output / 'commands.json', env=None, expected=0).stdout
        if label=='opaque':
            run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-btf-native-object-arguments,verify', original, '-o', typed], record=output / 'commands.json', env=dict(os.environ, EBPFOS_TYPE_BTF=str(tmp_path / 'pointee-incomplete.o')), expected=0).stdout
            incomplete=run(['llvm-dis-18', typed, '-o', '-'], record=output / 'commands.json', env=None, expected=0).stdout
            check_profile(incomplete, True, 'incomplete')
        run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-btf-native-object-arguments,verify', original, '-o', typed], record=output / 'commands.json', env=dict(os.environ, EBPFOS_TYPE_BTF=str(tmp_path / 'pointee-native.o')), expected=0).stdout
        run(['llvm-diff-18', original, typed], record=output / 'commands.json', env=None, expected=0).stdout
        ir=run(['llvm-dis-18', typed, '-o', '-'], record=output / 'commands.json', env=None, expected=0).stdout
        check_profile(ir, nominal, label)
        if label in ('phi','joined-target','joined-changed-access'):assert 'phi ptr' in ir,(label,ir)
        if label=='select':assert 'select i1' in ir and ', ptr ' in ir,(label,ir)
    # Adjacent scalar bitfields may be one LLVM load but several BTF members.
    records='typedef unsigned long word; struct child {word value;}; struct middle {struct child *next;}; '
    shape='struct bit_holder {struct middle *middle; unsigned low:32,flags:16,high:1;}; '
    expression='p->flags+(p->middle->next!=0)'
    fixture.write_text(records+shape+'word profile(struct bit_holder *p) {return '+expression+';} struct middle native_middle; struct child native_child; struct bit_holder native_holder;')
    run([*native_flags, tmp_path / 'bitfield-native.o'], record=output / 'commands.json', env=None, expected=0).stdout
    for label,fields,value,nominal in (
        ('bitfield',shape,expression,True),
        ('changed-bitfield',shape.replace('low:32,flags:16','low:31,flags:17'),expression,False),
        ('past-bitfield',shape,'*(word *)((char *)p+12)+(p->middle->next!=0)',False)):
        fixture.write_text(records+fields+'word profile(struct bit_holder *p) {return '+value+';}')
        original=tmp_path/(label+'.bc');typed=tmp_path/(label+'-typed.bc')
        run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fstandalone-debug', '-fno-delete-null-pointer-checks', '-emit-llvm', '-c', fixture, '-o', original], record=output / 'commands.json', env=None, expected=0).stdout
        run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-btf-native-object-arguments,verify', original, '-o', typed], record=output / 'commands.json', env=dict(os.environ, EBPFOS_TYPE_BTF=str(tmp_path / 'bitfield-native.o')), expected=0).stdout
        run(['llvm-diff-18', original, typed], record=output / 'commands.json', env=None, expected=0).stdout
        ir=run(['llvm-dis-18', typed, '-o', '-'], record=output / 'commands.json', env=None, expected=0).stdout
        check_profile(ir, nominal, label)
        if label=='bitfield':
            description=next(line for line in ir.splitlines() if 'name: "flags"' in line and 'DW_TAG_member' in line)
            assert 'offset: 96' in description and 'extraData: i64 64' in description,description
    positive = {0: 7, 2: 9, 14: 12, 9: 7}
    for case in (0,1,2,3,4,5,6,7,9,10,11,12,13,14,15,16,17):
        original=tmp_path/f'case-{case}.bc';plain=tmp_path/f'plain-{case}.o';typed=tmp_path/f'typed-{case}.bc';obj=tmp_path/f'case-{case}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks', f'-DCASE={case}', *includes, '-emit-llvm', '-c', source, '-o', original], record=output / 'commands.json', env=None, expected=0).stdout
        run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', original, '-o', plain], record=output / 'commands.json', env=None, expected=0).stdout
        env=dict(os.environ,EBPFOS_TYPE_BTF=str(plain))
        passes='-passes='+('ebpfos-closed-image-nonnull,' if case==14 else '')+'ebpfos-btf-call-types,verify'
        run(['opt-18', '-load-pass-plugin=' + str(plugin), passes, original, '-o', typed], record=output / 'commands.json', env=env, expected=0).stdout
        run(['llvm-diff-18', original, typed], record=output / 'commands.json', env=None, expected=0).stdout
        if case==16:
            ir=run(['llvm-dis-18', typed, '-o', '-'], record=output / 'commands.json', env=None, expected=0).stdout
            assert 'arg:nonnull' in ir,ir
            # The source prefix remains eight bytes; a non-NULL contract
            # grants no first tail element. Unit controls cover inference.
            assert 'name: "flexible_record"' in ir and 'size: 64' in ir,ir
        run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', typed, '-o', obj], record=output / 'commands.json', env=None, expected=0).stdout;files[obj.name]=obj
        if case in (11, 17):
            # Pin the address space to the pointee of leaf's first argument.
            types = btf_types(obj)
            leaf_type, = (t for t in types.values() if t['kind'] == 12 and t['name'] == 'leaf')
            proto = types[leaf_type['target']]
            _, ptr = struct.unpack_from('<II', proto['payload'])
            assert types[ptr]['kind'] == 2
            pointee = types[types[ptr]['target']]
            while pointee['kind'] in (8, 9, 10, 11):
                pointee = types[pointee['target']]
            qualifier = 'user' if case == 11 else 'percpu'
            assert (pointee['kind'], pointee['name']) == (18, qualifier), pointee
        if case in positive:
            native=tmp_path/f'native-{case}'
            run(['clang-18', '-O2', f'-DCASE={case}', '-DNATIVE_ORACLE', *includes, source, '-o', native], record=output / 'commands.json', env=None, expected=0).stdout
            run([native], record=output / 'commands.json', env=None, expected=positive[case]).stdout
        if case in (0,14) and baseline:
            before=tmp_path/f'before-{case}.bc';before_obj=tmp_path/f'before-{case}.o'
            run(['opt-18', '-load-pass-plugin=' + baseline, passes, original, '-o', before], record=output / 'commands.json', env=env, expected=0).stdout
            run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', before, '-o', before_obj], record=output / 'commands.json', env=None, expected=0).stdout;files[before_obj.name]=before_obj
    # Only livepatch falls back to the caller with conflicting tags.
    def check_caller(log):
        before, marker, body = log.partition("('leaf') in caller context: no matching argument summary")
        assert marker and 'arg#0 has invalid combination of tags' in before, log[-1600:]
        assert "('leaf') is global and assumed valid" not in log, log[-1600:]
        assert 'frame1: R1=rdonly_mem(sz=4)' in body, body[-1600:]
        assert 'returning from callee:' in body, body[-1600:]

    contract = 'safe policy: unsatisfied argument contract for '
    leaf = contract + 'leaf arg#0'
    outer = contract + 'outer arg#0'
    refusals = {
        1: (-errno.EACCES, 'value_size=4 off=4 size=4'),
        3: (-errno.EACCES, 'R1=0', outer),
        4: (-errno.EACCES, 'cannot write into rdonly_mem'),
        5: (-errno.EACCES, contract + 'sink arg#0'),
        6: (-errno.EACCES, 'value_size=2 off=0 size=4', outer),
        7: (-errno.EACCES, 'R1=rdonly_untrusted_mem(sz=0) R10=fp0', leaf),
        10: (-errno.EACCES, 'arg#0 has conflicting argument contracts'),
        11: (-errno.EACCES, 'R1=rdonly_mem(sz=4) R10=fp0', leaf),
        12: (-errno.EACCES, 'bpf_spin_lock cannot be accessed directly by load/store', leaf),
        13: (-errno.EACCES, contract + 'oversized arg#0'),
        15: (-errno.EACCES, 'safe policy: untrusted read requires a known memory extent'),
        16: (-errno.EACCES, 'mem_size=8 off=8 size=4'),
        17: (-errno.EACCES, 'R1=rdonly_mem(sz=4) R10=fp0', leaf),
    }
    check_readonly_arguments(tmp_path, output, image, files, positive, refusals,
                             livepatch=(1, 16), plain_only=(4,), livepatch_checks={10: check_caller})

    if baseline or previous:
        loader=tmp_path/'loader'
        run(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], record=output / 'commands.json', env=None, expected=0).stdout
    if baseline:
        files['loader'] = loader
        launch = ('/loader /before-0.o /before-14.o > /output/before.csv 2> /output/before.log\n'
                  'mv /output/control-0.verifier /output/before-0.verifier\n'
                  'mv /output/control-1.verifier /output/before-14.verifier\n')
        guest(tmp_path/'guest', output, image.resolve(), files, launch, 'candidate',
              memory_mib=2048, timeout_seconds=240, retire_staging=True)
        # The old scalar-record probe profile already admits case 14. Its
        # unchanged admission is a production-emission regression, not gain.
        with gzip.open(output/'candidate/before.csv.gz', 'rt') as stream:
            before = list(csv.DictReader(stream))
        assert [row['loaded'] for row in before] == ['0', '1'], before
        log=gzip.decompress((output/'candidate'/'before-0.verifier.gz').read_bytes()).decode()
        assert 'Caller passes invalid args' in log,log[-3000:]
    # Reuse precisely the same candidate object on the preceding kernel.
    if previous:
        guest(tmp_path/'before-guest',output,Path(previous).resolve(),
              {'loader':loader,'case-0.o':files['case-0.o']},
              '/loader /case-0.o > /output/before.csv 2> /output/before.log\n',
              'before-kernel',memory_mib=2048,timeout_seconds=240,retire_staging=True)
        previous_rows=list(csv.DictReader(io.StringIO(gzip.decompress((output/'before-kernel/before.csv.gz').read_bytes()).decode())))
        assert len(previous_rows)==1 and previous_rows[0]['loaded']=='0',previous_rows
        previous_log=gzip.decompress((output/'before-kernel/control-0.verifier.gz').read_bytes()).decode()
        assert 'readonly requires a byte-count pairing' in previous_log,previous_log[-3000:]
