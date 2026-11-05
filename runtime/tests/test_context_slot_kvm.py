"""Aligned native context loads retain pointer identity and native byte values."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import libbpf,build
from tools.kvm_guest import guest
from tools.common import run_recorded
ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
@pytest.mark.parametrize('section,widths,execute', [
    pytest.param('fentry/vfs_getattr', (0,1,2), False, id='entry'),
    pytest.param('fentry/__x64_sys_newfstatat', (0,), True, id='syscall-entry'),
    pytest.param('fmod_ret.s/__x64_sys_newfstatat', (0,), True, id='sleepable-modify'),
    pytest.param('fsession.s/__x64_sys_newfstatat', (0,), True, id='sleepable-session'),
])
def test_context_slot(request,tmp_path,section,widths,execute):
    image=request.config.getoption('--kernel-image');output=request.config.getoption('--guest-results')
    if image is None or output is None:pytest.fail('provide --kernel-image and --guest-results')
    output=output/('context-slot-'+section.replace('/','-'));output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (output/'commands.json').write_text(json.dumps(commands,indent=2));r.check_returncode()
    loader=tmp_path/'loader'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/context_slot_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'commands.json')
    source=output/'source.c';source.write_bytes((ROOT/'runtime/measure/context_slot.bpf.c').read_bytes())
    files={'loader':loader};generator=build('whole_kernel/bpf_codegen.cpp')
    for case,width in [(case,width) for case in (0,1) for width in widths]+[(case,0)for case in (2,3,4,5)]:
        obj=tmp_path/f'case-{case}-{width}.o'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', f'-DCASE={case}', f'-DSLOT={width}', '-DCONTEXT_SECTION="' + section + '"', *includes, '-emit-llvm', '-c', source, '-o', tmp_path / (obj.stem + '.bc')], commands, output / 'commands.json')
        run_recorded([generator, '-mcpu=v3', tmp_path / (obj.stem + '.bc'), '-o', obj], commands, output / 'commands.json');files[obj.name]=obj
        if case==1:
            before=tmp_path/f'before-{width}.o'
            run_recorded(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', tmp_path / (obj.stem + '.bc'), '-o', before], commands, output / 'commands.json');files[before.name]=before
    for slot in widths:
        native=tmp_path/f'native-{slot}'
        run_recorded(['cc', '-O2', '-static', '-DNATIVE_ORACLE', f'-DSLOT={slot}', source, '-o', native], commands, output / 'commands.json');files[native.name]=native
    launch=''.join(f'/native-{slot} >> /output/native.csv\n' for slot in widths)
    launch+=''.join(f'/loader {int(execute)} /case-0-{width}.o > /output/stock-{width}.csv 2> /output/stock-{width}.log\nmkdir /output/stock-{width}; mv /output/control-*.verifier /output/stock-{width}/\n' for width in widths)
    launch+=''.join(f'/loader 0 /before-{width}.o > /output/before-{width}.csv 2> /output/before-{width}.log\nmkdir /output/before-{width}; mv /output/control-*.verifier /output/before-{width}/\n' for width in widths)
    launch+=''.join(f'/loader {int(execute)} /case-1-{width}.o > /output/packed-{width}.csv 2> /output/packed-{width}.log\nmkdir /output/packed-{width}; mv /output/control-*.verifier /output/packed-{width}/\n' for width in widths)
    launch+='/loader 0 /case-2-0.o /case-3-0.o /case-4-0.o /case-5-0.o > /output/negative.csv 2> /output/negative.log\n'
    guest(tmp_path/'guest',output,image.resolve(),files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def rows(name):return list(csv.DictReader(io.StringIO(gzip.decompress((output/'candidate'/(name+'.csv.gz')).read_bytes()).decode())))
    for family in ('stock','packed'):
        actual=[row for width in widths for row in rows(family+'-'+str(width))]
        assert len(actual)==len(widths) and all(row['loaded']=='1'and (not execute or int(row['calls'])>0) and row['mismatches']=='0'for row in actual),actual
    before=[row for width in widths for row in rows('before-'+str(width))]
    assert len(before)==len(widths) and all(row['loaded']=='0'for row in before),before
    for width in widths:
        log=gzip.decompress((output/'candidate'/('before-'+str(width))/'control-0.verifier.gz').read_bytes()).decode()
        assert 'invalid bpf_context access' in log,log[-2500:]
    native=gzip.decompress((output/'candidate'/'native.csv.gz').read_bytes()).decode().splitlines()
    assert native==[f'{slot},1' for slot in widths],native
    for family in ('stock','packed','before'):
        for width in widths:
            row, = rows(family+'-'+str(width))
            assert row['type']=='26', row  # BPF_PROG_TYPE_TRACING
            assert row['attach']==('26' if section.startswith('fmod_ret.s/') else '58' if section.startswith('fsession.s/') else '24'), row
            assert bool(int(row['flags']) & (1 << 4)) == ('.s/' in section), row
    negative=rows('negative')
    assert len(negative)==4 and all(row['loaded']=='0' for row in negative),negative
