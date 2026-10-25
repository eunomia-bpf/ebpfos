#!/usr/bin/env python3
"""Link separately compiled BPF components, then compare with Linux in KVM."""
import argparse
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import traceback
from run_minmax import command, packed, restore_compiler, CANONICAL, ROOT, HERE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--compiler-run', type=Path, default=ROOT/'results/wk-20261011T235356Z')
    parser.add_argument('--provider-run', type=Path, default=ROOT/'results/rt-loaded-exports-20261012-04')
    parser.add_argument('--kernel-build', type=Path, default=ROOT/'.build/u-cpu-image-172/fixture-free-image')
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir()
    work = out/'work'; work.mkdir()
    tools = ROOT/'tools/componentizer/component_link'
    try:
        runtime_source = ROOT/'runtime/link/compiled/link.c'
        for path in [Path(__file__), HERE/'direct_entries.c', HERE/'loaded_control.cpp',
                     HERE/'minmax_fixture.h', HERE/'link_fixture.c', HERE/'link_fixture.h',
                     runtime_source, runtime_source.with_suffix('.h'), tools/'elf_prepare.cpp',
                     tools/'elf_link.cpp', tools/'loaded_exports.cpp', tools/'loaded_exports.h',
                     tools/'runtime_contract.cpp', tools.parent/'debug_linkage.h']:
            packed(out/(path.name+'.gz'), path.read_bytes())
        compiler = work/'compiler'
        record = restore_compiler(args.compiler_run, compiler)
        packed(out/'compiler-record.json.gz', json.dumps(record, indent=2).encode())
        stages = record['lowering_stages']
        library = args.kernel_build.parent/'source/tools/lib/bpf/libbpf.a'
        includes = ['-I', ROOT/'kernel/tools/lib', '-I', ROOT/'kernel/tools/include']
        flags = shlex.split(subprocess.check_output(
            ['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'core', 'passes', 'support'], text=True))
        command(out, ['clang++-18', '-O2', *flags, '-std=c++17', '-fPIC', '-shared',
                      tools/'elf_prepare.cpp', '-o', work/'prepare.so'], 'build-prepare-plugin')
        command(out, ['clang++-18', '-O2', *flags, '-std=c++17', *includes, tools/'elf_link.cpp',
                      ROOT/'tools/ownership/btf_model.cpp',
                      library, '-lelf', '-lz', '-lzstd', '-o', work/'elf-link'], 'build-elf-link')
        command(out, ['clang++-18', '-O2', *flags, '-std=c++17', *includes,
                      tools/'runtime_contract.cpp', ROOT/'tools/ownership/btf_model.cpp',
                      library, '-lelf', '-lz', '-lzstd', '-o', work/'runtime-contract'], 'build-contract-tool')
        # Reuse only this small, previously verified selected component's final
        # LLVM module. Never duplicate the canonical whole-kernel IR or BTF.
        provider_ir = gzip.decompress((args.provider_run/'component.ll.gz').read_bytes())
        packed(out/'provider-input.ll.gz', provider_ir)
        (work/'provider.ll').write_bytes(provider_ir)
        command(out, ['llvm-as-18', work/'provider.ll', '-o', work/'provider-input.bc'], 'provider-input')
        common = ['clang-18', '-O2', '-g', '-fshort-wchar', '-fno-vectorize', '-fno-slp-vectorize']
        command(out, [*common, '-emit-llvm', '-c', HERE/'direct_entries.c',
                      '-o', work/'caller-source.bc'], 'caller-source')
        env = dict(os.environ, EBPFOS_TYPE_BTF=str(args.kernel_build/'vmlinux'),
                   EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),
                   EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),
                   P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
        current = work/'caller-source.bc'
        for stage, plugins, passes in stages:
            target = work/('caller-'+stage+'.bc')
            command(out, ['opt-18', *['-load-pass-plugin='+str(compiler/(p+'.so')) for p in plugins],
                          '-passes='+passes, current, '-o', target], 'caller-'+stage, env=env)
            current = target
        for unit, source in [('provider', work/'provider-input.bc'), ('caller', current)]:
            prepared = work/(unit+'-prepared.bc')
            command(out, ['opt-18', '-load-pass-plugin='+str(work/'prepare.so'),
                          '-passes=ebpfos-component-elf,verify', source, '-o', prepared], unit+'-prepare')
            packed(out/(unit+'.ll.gz'), command(out, ['llvm-dis-18', prepared, '-o', '-'], unit+'-ir'))
            command(out, ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', prepared,
                          '-o', work/(unit+'.o')], unit+'-emit')
            packed(out/(unit+'.o.gz'), (work/(unit+'.o')).read_bytes())
            command(out, ['llvm-objdump-18', '-dr', work/(unit+'.o')], unit+'-disassembly')
        command(out, [work/'elf-link', work/'linked.o', work/'provider.o', work/'caller.o'], 'elf-link')
        # Counterexamples exercise the publication policy, before any load.
        fixture = HERE/'layout_contract_fixture.c'
        packed(out/'layout_contract_fixture.c.gz', fixture.read_bytes())
        command(out, ['clang-18', '-target', 'bpf', '-O2', '-g', '-DREORDERED', '-c', fixture,
                      '-o', work/'drift.o'], 'layout-drift-source')
        packed(out/'drift.o.gz', (work/'drift.o').read_bytes())
        # Keep the caller entries and first import unchanged; only the second
        # import's return width differs. This repeats the recorded stale-caller
        # ABI bug rather than testing a manifest detached from emitted code.
        stale = (HERE/'direct_entries.c').read_text().replace(
            'extern unsigned int minmax_running_max', 'extern unsigned long minmax_running_max')
        (work/'stale.c').write_text(stale)
        packed(out/'stale.c.gz', stale.encode())
        command(out, ['clang-18', '-target', 'bpf', '-O2', '-g', '-I', HERE, '-c', work/'stale.c',
                      '-o', work/'stale.o'], 'stale-import-source')
        packed(out/'stale.o.gz', (work/'stale.o').read_bytes())
        for name, inputs, error in [
            ('layout-drift', ['drift.o','caller.o'], b'incompatible prototype or type version: minmax_running_min'),
            ('stale-second-import', ['provider.o','stale.o'], b'incompatible prototype or type version: minmax_running_max'),
            ('duplicate-export', ['provider.o','provider.o','caller.o'], b'missing or ambiguous compiled export: minmax_running_min')]:
            argv = [str(work/'elf-link'), str(work/(name+'.o')), *[str(work/i) for i in inputs]]
            result = subprocess.run(argv, capture_output=True)
            packed(out/(name+'.log.gz'), json.dumps(dict(argv=argv, rc=result.returncode)).encode()
                   + b'\n'+result.stdout+result.stderr)
            if result.returncode != 1 or error not in result.stderr:
                raise RuntimeError('publication refusal changed: '+name)
        packed(out/'linked.o.gz', (work/'linked.o').read_bytes())
        command(out, ['llvm-objdump-18', '-dr', work/'linked.o'], 'linked-disassembly')
        # The unchanged resolver remains its own compiled component.
        (work/'runtime.o').write_bytes(gzip.decompress((args.provider_run/'runtime.o.gz').read_bytes()))
        packed(out/'runtime.o.gz', (work/'runtime.o').read_bytes())
        symbols = ('minmax_running_min', 'minmax_running_max')
        for i, symbol in enumerate(symbols):
            for label, path in [('required', CANONICAL/'vmlinux.btf'), ('candidate', work/'linked.o')]:
                stem = label+'-'+str(i)
                command(out, [work/'runtime-contract', path, symbol, work/(stem+'.bin'),
                              work/(stem+'.json')], stem)
                for suffix in ('.bin', '.json'):
                    packed(out/(stem+suffix+'.gz'), (work/(stem+suffix)).read_bytes())
            if (work/f'required-{i}.bin').read_bytes() != (work/f'candidate-{i}.bin').read_bytes():
                raise RuntimeError('linked source interface differs: '+symbol)
        source = work/'source.bc'
        source.write_bytes(gzip.decompress((args.provider_run/'source.bc.gz').read_bytes()))
        packed(out/'source.bc.gz', source.read_bytes())
        command(out, ['clang-18', '-O2', '-c', source, '-o', work/'native-source.o'], 'native-source')
        command(out, [*common, '-c', runtime_source, '-o', work/'native-runtime.o'], 'native-runtime')
        command(out, [*common, '-Drt_link_entry=native_link_entry', '-Drt_link_data=native_link_data',
                      '-c', HERE/'link_fixture.c', '-o', work/'native-link-entry.o'], 'native-link-entry')
        command(out, ['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static', '-DRT_STATIC_LINK',
                      *includes, HERE/'loaded_control.cpp', tools/'loaded_exports.cpp',
                      *[work/(n+'.o') for n in ('native-source','native-runtime','native-link-entry')],
                      library, '-lelf', '-lz', '-lzstd', '-o', work/'control'], 'control')
        command(out, ['clang-18', '--version'], 'compiler-version')
        image = args.kernel_build/'arch/x86/boot/bzImage'
        packed(out/'context.json.gz', json.dumps(dict(
            compiler_run=str(args.compiler_run), compiler=record['compiler'], stages=stages,
            provider_run=str(args.provider_run), provider_ir_sha256=hashlib.sha256(provider_ir).hexdigest(),
            source_unit_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            image=str(image), image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
            source_btf=str(CANONICAL/'vmlinux.btf'), source_btf_sha256=record['input']['source_btf'],
            scope='Separate input ELF components statically linked into a verifier-visible publication image.'
        ), indent=2).encode())
        transport_path = ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py'
        packed(out/'transport.py.gz', transport_path.read_bytes())
        spec = importlib.util.spec_from_file_location('rt_direct_transport', transport_path)
        transport = importlib.util.module_from_spec(spec); spec.loader.exec_module(transport)
        for mode in ('native', 'compiled'):
            files = {'control': work/'control'}
            files.update({f'{label}-{i}.bin': work/f'{label}-{i}.bin' for label in ('required','candidate') for i in range(2)})
            if mode == 'compiled':
                files.update({unit+'.o': work/(unit+'.o') for unit in ('caller','linked','runtime')})
            launch = '/control '+mode+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc'
            transport.guest(out, work, image, files, launch, mode)
            if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip() != b'0':
                raise RuntimeError(mode+' controller failed')
            print(mode+' KVM complete', flush=True)
        native = gzip.decompress((out/'native/cases.csv.gz').read_bytes())
        compiled = gzip.decompress((out/'compiled/cases.csv.gz').read_bytes())
        if native != compiled or len(native.splitlines()) != 16385:
            raise RuntimeError('different or missing complete state/return observations')
        for label in ('bindings.csv', 'verdict.csv'):
            if gzip.decompress((out/'native'/(label+'.gz')).read_bytes()) != gzip.decompress((out/'compiled'/(label+'.gz')).read_bytes()):
                raise RuntimeError('different '+label)
        rejection = gzip.decompress((out/'compiled/unlinked-admission.csv.gz').read_bytes()).decode()
        if rejection.splitlines()[1].split(',')[0] != '-2':
            raise RuntimeError('unresolved caller did not refuse ENOENT')
        packed(out/'summary.json.gz', json.dumps(dict(calls=16384, differences=0,
            input_components=2, linked_entries=4, unresolved_caller_rejected=True,
            scope='Direct subprogram calls in a standard static publication link; no concurrent switch.')).encode())
        print('Linked direct calls match separate native Linux', flush=True)
        shutil.rmtree(work)
    except Exception:
        packed(out/'failure.log.gz', traceback.format_exc().encode()); raise


if __name__ == '__main__': main()
