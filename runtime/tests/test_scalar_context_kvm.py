"""Native scalar context assumptions keep one checked object and its bounds."""
import csv
import gzip
import io
from pathlib import Path
import pytest
from tests.toolchain import libbpf
from tools.kvm_guest import guest
from tools.common import run_logged

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_scalar_context(request,tmp_path, *, supplied=None, scalar_context_baseline=None):
    if not supplied:pytest.skip('set EBPFOS_SCALAR_CONTEXT_INPUTS to the source-built module')
    inputs=Path(supplied);output=request.config.getoption('--guest-results')/'scalar-context'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    loader=tmp_path/'check'
    run_logged(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/scalar_context_check.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True)
    files={'check':loader}
    for case in range(22):
        obj=tmp_path/f'case-{case}.o'
        run_logged(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks', f'-DCASE={case}', *includes, '-c', ROOT / 'runtime/tests/scalar_context_entry.bpf.c', '-o', obj], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True)
        files[obj.name]=obj
    arms=[]
    if baseline:=scalar_context_baseline:
        arms.append(('baseline',Path(baseline),inputs/'before-module/scalar_context_fixture.ko',False))
    arms.append(('candidate',request.config.getoption('--kernel-image'),inputs/'module/scalar_context_fixture.ko',True))
    observed=[]
    for label,image,module,accepted in arms:
        guest(tmp_path/label,output,image,{**files,'fixture.ko':module},
              '/bin/busybox insmod /fixture.ko\n/check '+
              ' '.join(f'/case-{case}.o' for case in range(22))+
              ' > /output/results.csv 2> /output/loader.log\n',
              label,memory_mib=2048,timeout_seconds=240,retire_staging=True)
        rows=list(csv.DictReader(io.StringIO(gzip.decompress((output/label/'results.csv.gz').read_bytes()).decode())))
        observed.append((label,accepted,rows))
    for label,accepted,rows in observed:
        assert len(rows)==22,rows
        for row in rows:
            case=int(row['case']);positive=case<4 or case in (16,19)
            assert (row['loaded']=='1')==(accepted and positive),(label,row)
            if row['loaded']=='1':
                assert row['tier']=='0' and int(row['verified_insns'])>0,row
                assert row['observed']==('0' if case==19 else '18'),row
                log=gzip.decompress((output/label/f'case-{case}.verifier.gz').read_bytes()).decode()
                assert 'relies on verifier option B' in log


@pytest.mark.guest
def test_trampoline_publication(request, tmp_path):
    """Observe replacement, result tuples and sleeping retirement through C callers."""
    import os
    import subprocess
    from runtime.native.native_build import additional_symbols

    tree = Path(os.environ['EBPFOS_RUNTIME_TREE'])
    module = tree/'runtime-observer'
    module.mkdir(exist_ok=True)
    source = ROOT/'runtime/tests/scalar_context_fixture.c'
    if not (module/source.name).exists():
        (module/source.name).symlink_to(source)
    recipe = 'include '+str(ROOT/'runtime/tests/scalar_context.mk')+chr(10)
    makefile = module/'Makefile'
    if not makefile.is_file() or makefile.read_text() != recipe:
        makefile.write_text(recipe)
    build = tree/'build'
    additional = additional_symbols(build/'vmlinux.symvers', build/'Module.symvers', module/'sdk.symvers')
    release = (build/'include/generated/utsrelease.h').read_text().split('"')[1]
    make = ['make', '-C', str(tree/'kernel'), 'O='+str(build), 'LLVM=-18',
            'KERNELRELEASE='+release, 'PAHOLE='+str(ROOT/'scripts/pahole-globals.sh')]
    subprocess.run([*make, 'modules_prepare'], check=True)
    subprocess.run([*make, 'M='+str(module), 'KBUILD_EXTRA_SYMBOLS='+str(additional), 'modules'], check=True)
    # The caller holds TREE/.lock, so the library and SDK match this Native image.
    loader, obj = module/'trampoline-check', module/'trampoline.o'
    subprocess.run(['make', '-C', str(module), '-f', str(ROOT/'runtime/tests/scalar_context.mk'),
                    'ROOT='+str(ROOT), 'SDK='+str(tree/'toolchain/llvm-bpf'),
                    'trampoline-tools'], check=True)
    output = request.config.getoption('--guest-results')
    launch = chr(10).join(['set -e', '/bin/busybox insmod /fixture.ko',
                           '/check --trampoline > /output/controller.stdout 2> /output/controller.stderr',
                           '''waited=0
while ! /bin/busybox rmmod scalar_context_fixture 2>/output/module-unload.stderr; do
 /bin/busybox cat /sys/module/scalar_context_fixture/refcnt >> /output/module-reference-drain.log
 test "$waited" -lt 30
 /bin/busybox sleep 1
 waited=$((waited+1))
done''', ''])
    guest(tmp_path, output, tree/'inputs/native.bzImage',
          {'check': loader, 'trampoline.o': obj, 'fixture.ko': module/'scalar_context_fixture.ko'},
          launch, 'trampoline', memory_mib=2048, cpus=4, timeout_seconds=180, retire_staging=True)
    def read(name):
        return gzip.decompress((output/'trampoline'/(name+'.gz')).read_bytes()).decode()
    assert read('launch.rc').strip() == '0', read('controller.stderr')
    rows = list(csv.DictReader(io.StringIO(read('trampoline.csv'))))
    assert rows and all(row['passed']=='1' for row in rows), rows[-10:]
    assert {'exit_second_word', 'sleeping_body_leased', 'body_reclaimed_after_return'} <= {row['check'] for row in rows}
