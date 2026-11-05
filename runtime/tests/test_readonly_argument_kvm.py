"""Fixed read-only global contracts retain bounds and caller provenance."""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.common import run_logged
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest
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
    def run(argv,env=None,expected=0):
        argv=list(map(str,argv));result=subprocess.run(argv,env=env,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=result.returncode,stdout=result.stdout,stderr=result.stderr))
        (output/'commands.json').write_text(json.dumps(commands,indent=2))
        assert result.returncode==expected,(argv,result.stdout,result.stderr)
        return result.stdout
    run = partial(run_logged, commands=commands, record_output=True, text=True, check=__debug__, failure=lambda result, label, expected: AssertionError((result.args, result.stdout, result.stderr)))
    source=output/'source.c';source.write_bytes((ROOT/'runtime/measure/readonly_argument.bpf.c').read_bytes())
    loader=tmp_path/'loader'
    run(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], record=output / 'commands.json', env=None, expected=0).stdout
    plugin=build('btf_type_pass.cpp',plugin=True);files={'loader':loader}
    # A stored pointer's nominal target is enough for address observation;
    # accessing that target still requires its complete source/native layout.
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
        ('changed-access','struct child { word extra,value; };','',True,False),
        ('changed-owner','struct child;','word prefix;',False,False),
        ('indirect','struct child;','',False,True),
        ('call-target','struct child;','',False,False),
        ('phi','struct child;','',False,True),
        ('select','struct child;','',False,True),
        ('joined-target','struct child;','',False,False),
        ('joined-changed-access','struct child { word extra,value; };','',False,False)):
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
            assert '"ebpfos.typed.object"' not in next(line for line in incomplete.splitlines() if line.startswith('define ') and '@profile(' in line)
        run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-btf-native-object-arguments,verify', original, '-o', typed], record=output / 'commands.json', env=dict(os.environ, EBPFOS_TYPE_BTF=str(tmp_path / 'pointee-native.o')), expected=0).stdout
        run(['llvm-diff-18', original, typed], record=output / 'commands.json', env=None, expected=0).stdout
        ir=run(['llvm-dis-18', typed, '-o', '-'], record=output / 'commands.json', env=None, expected=0).stdout
        definition=next(line for line in ir.splitlines() if line.startswith('define ') and '@profile(' in line)
        assert ('"ebpfos.typed.object"' in definition)==nominal,(label,definition)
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
        definition=next(line for line in ir.splitlines() if line.startswith('define ') and '@profile(' in line)
        assert ('"ebpfos.typed.object"' in definition)==nominal,(label,definition)
        if label=='bitfield':
            description=next(line for line in ir.splitlines() if 'name: "flags"' in line and 'DW_TAG_member' in line)
            assert 'offset: 96' in description and 'extraData: i64 64' in description,description
    for case in (0,1,2,3,4,5,6,7,9,10,11,12,13,14,15,16):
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
        if case in (0,2,9,14):
            native=tmp_path/f'native-{case}'
            run(['clang-18', '-O2', f'-DCASE={case}', '-DNATIVE_ORACLE', *includes, source, '-o', native], record=output / 'commands.json', env=None, expected=0).stdout
            run([native], record=output / 'commands.json', env=None, expected={0: 7, 2: 9, 9: 7, 14: 12}[case]).stdout
        if case in (0,14) and baseline:
            before=tmp_path/f'before-{case}.bc';before_obj=tmp_path/f'before-{case}.o'
            run(['opt-18', '-load-pass-plugin=' + baseline, passes, original, '-o', before], record=output / 'commands.json', env=env, expected=0).stdout
            run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', before, '-o', before_obj], record=output / 'commands.json', env=None, expected=0).stdout;files[before_obj.name]=before_obj
    launch=''
    if baseline:launch+='/loader /before-0.o /before-14.o > /output/before.csv 2> /output/before.log\nmv /output/control-0.verifier /output/before-0.verifier\nmv /output/control-1.verifier /output/before-14.verifier\n'
    launch+='/loader --execute /case-0.o /case-2.o /case-14.o /case-9.o > /output/positive.csv 2> /output/positive.log\nmv /output/control-0.verifier /output/object.verifier\nmv /output/control-1.verifier /output/nullable.verifier\nmv /output/control-2.verifier /output/record.verifier\n'
    negatives=(1,3,4,5,6,7,10,11,12,13,15,16)
    launch+='/loader '+ ' '.join('/case-'+str(case)+'.o' for case in negatives)+' > /output/negative.csv 2> /output/negative.log\n'
    guest(tmp_path/'guest',output,image.resolve(),files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def rows(name):return list(csv.DictReader(io.StringIO(gzip.decompress((output/'candidate'/name).read_bytes()).decode())))
    positive=rows('positive.csv.gz');assert len(positive)==4
    for row,value in zip(positive,('7','9','12','7')):assert row['loaded']=='1' and row['run_error']=='0' and row['return_value']==value,row
    negative=rows('negative.csv.gz');assert len(negative)==len(negatives) and all(row['loaded']=='0' for row in negative),negative
    def refusal(case):
        index=negatives.index(case)
        return gzip.decompress((output/'candidate'/f'control-{index}.verifier.gz').read_bytes()).decode()
    assert 'invalid access to memory' in refusal(16) and 'mem_size=8' in refusal(16),refusal(16)[-3000:]
    assert 'cannot write' in refusal(4),refusal(4)[-3000:]
    assert 'Caller passes invalid args' in refusal(5),refusal(5)[-3000:]
    assert 'fixed memory cannot erase untrusted provenance' in refusal(7),refusal(7)[-3000:]
    assert 'fixed memory object exceeds signed access size' in refusal(13),refusal(13)[-3000:]
    assert 'size cannot be determined' in refusal(15),refusal(15)[-3000:]
    if baseline:
        # The old scalar-record probe profile already admits case 14. Its
        # unchanged admission is a production-emission regression, not gain.
        before=rows('before.csv.gz');assert len(before)==2 and [row['loaded'] for row in before]==['0','1'],before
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
