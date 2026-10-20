#!/usr/bin/env python3
"""Selected Linux component differential; Python only builds and reports."""
import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CANONICAL = Path('/workspaces/canonical/20261006-2d3e88d9f')
MEMBERS = ('minmax_running_min', 'minmax_running_max', 'minmax_subwin_update')


def packed(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data))


def command(out, args, name, **kwargs):
    args = list(map(str, args))
    process = subprocess.run(args, capture_output=True, **kwargs)
    packed(out / (name + '.log.gz'), json.dumps(dict(argv=args, rc=process.returncode)).encode()
           + b'\n' + process.stdout + process.stderr)
    if process.returncode:
        raise RuntimeError(name + ': ' + process.stderr.decode(errors='replace')[-3000:])
    return process.stdout


def retained_blob(run, name):
    """Read a small run artifact in place after its outer directory is packed."""
    run=Path(run);path=run/name
    if path.is_file():return path.read_bytes()
    archive=run if str(run).endswith('.tar.gz') else Path(str(run)+'.tar.gz')
    base=archive.name.removesuffix('.tar.gz')
    with tarfile.open(archive,'r|gz') as stream:
        for member in stream:
            path=Path(member.name)
            if member.isfile() and path.parent.name==base and path.name==name:
                return stream.extractfile(member).read()
    raise FileNotFoundError('missing retained artifact '+name+' in '+str(archive))


def retained_work_members(run, names):
    """Stream only selected build members from a direct or nested work archive."""
    run=Path(run);names=set(names)
    def selected(stream):
        result={}
        for member in stream:
            path=Path(member.name)
            # Diagnostic subdirectories and guest files can repeat a build
            # basename. Restore the requested root member, never whichever
            # matching basename happens to occur last in the archive.
            for name in names:
                if member.isfile() and path==Path('work')/name:
                    result[name]=stream.extractfile(member).read()
        if result.keys()!=names:raise FileNotFoundError('missing selected work members: '+str(names-result.keys()))
        return result
    if (run/'work.tar.gz').is_file():
        with tarfile.open(run/'work.tar.gz','r|gz') as stream:return selected(stream)
    archive=run if str(run).endswith('.tar.gz') else Path(str(run)+'.tar.gz')
    base=archive.name.removesuffix('.tar.gz')
    with tarfile.open(archive,'r|gz') as outer:
        for member in outer:
            path=Path(member.name)
            if member.isfile() and path.parent.name==base and path.name=='work.tar.gz':
                with tarfile.open(fileobj=outer.extractfile(member),mode='r|gz') as inner:return selected(inner)
    raise FileNotFoundError('missing retained work archive in '+str(archive))


def restore_work_compiler(stream, compiler, names, namespace="compiler"):
    compiler.mkdir();restored=set()
    for member in stream:
        path=Path(member.name)
        if member.isfile() and path==Path('work')/namespace/path.name and path.name in names:
            target=compiler/path.name
            target.write_bytes(stream.extractfile(member).read());target.chmod(0o755)
            restored.add(path.name)
    if restored!=names:raise FileNotFoundError('missing retained compiler tools: '+str(names-restored))


def restore_compiler(run, compiler, include_linker=False, *, namespace="compiler", additional=()):
    """Read one retained compiler from its directory or compressed archive.

    WK may archive a completed run while another lane uses its small tools.
    Read selected members in one pass; never unpack its canonical inputs or
    its whole-image output. This is orchestration, not a product code cache.
    """
    run = Path(run)
    # A focused RT attempt can retain exactly the same compiler in its work
    # archive after WK's original run is removed. Restore only these tools;
    # leave selected IR and all other work members compressed in place.
    try:
        retained_record=retained_blob(run,namespace+'-record.json.gz')
    except FileNotFoundError:
        retained_record=None
    if retained_record is not None:
        record=json.loads(gzip.decompress(retained_record))
        names={p+'.so' for _,plugins,_ in record['lowering_stages'] for p in plugins}
        names.update(additional)
        if include_linker:names.add('linker')
        if (run/'work.tar.gz').is_file():
            with tarfile.open(run/'work.tar.gz','r|gz') as stream:
                restore_work_compiler(stream,compiler,names,namespace)
            record['retained_archive']=str(run/'work.tar.gz')
            return record
        archive=run if str(run).endswith('.tar.gz') else Path(str(run)+'.tar.gz')
        base=archive.name.removesuffix('.tar.gz')
        with tarfile.open(archive,'r|gz') as outer:
            for member in outer:
                path=Path(member.name)
                if member.isfile() and path.parent.name==base and path.name=='work.tar.gz':
                    with tarfile.open(fileobj=outer.extractfile(member),mode='r|gz') as inner:
                        restore_work_compiler(inner,compiler,names,namespace)
                    record['retained_archive']=str(archive)+'!'+member.name
                    return record
        raise FileNotFoundError('missing retained work archive in '+str(archive))

    try:
        record = json.loads(gzip.decompress((run / 'identity.json.gz').read_bytes()))
        names = {p+'.so' for _, plugins, _ in record['lowering_stages'] for p in plugins}
        names.update(additional)
        if include_linker: names.add('linker')
        blobs = {name: (run/'compiler'/(name+'.gz')).read_bytes() for name in names}
    except (FileNotFoundError,NotADirectoryError):
        archive = run if str(run).endswith('.tar.gz') else Path(str(run)+'.tar.gz')
        identity = None; retained = {}
        with tarfile.open(archive, 'r|gz') as stream:
            for member in stream:
                path = Path(member.name)
                if not member.isfile(): continue
                if path.name == 'identity.json.gz' and path.parent.name == archive.name.removesuffix('.tar.gz'):
                    identity = stream.extractfile(member).read()
                elif path.parent.name == 'compiler' and (path.name.endswith('.so.gz') or
                        path.name.removesuffix('.gz') in additional or
                        (include_linker and path.name == 'linker.gz')):
                    retained[path.name.removesuffix('.gz')] = stream.extractfile(member).read()
        if identity is None: raise FileNotFoundError('missing compiler identity in '+str(archive))
        record = json.loads(gzip.decompress(identity))
        names = {p+'.so' for _, plugins, _ in record['lowering_stages'] for p in plugins}
        names.update(additional)
        if include_linker: names.add('linker')
        blobs = {name: retained[name] for name in names}
        record['retained_archive'] = str(archive)
    compiler.mkdir()
    for name, blob in blobs.items():
        path = compiler / name
        path.write_bytes(gzip.decompress(blob)); path.chmod(0o755)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--compiler-run', type=Path, default=ROOT / 'results/wk-20261011T235356Z')
    parser.add_argument('--kernel-build', type=Path,
                        default=ROOT / '.build/u-cpu-image-172/fixture-free-image')
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir()
    work = out / 'work'; work.mkdir()
    try:
        compiler = work / 'compiler'
        record = restore_compiler(args.compiler_run, compiler, include_linker=True)
        stages = record['lowering_stages']
        (work / 'members.txt').write_text('\n'.join(MEMBERS) + '\n')
        command(out, [compiler / 'linker', '--input', CANONICAL / 'linked-ir.bc',
                      '--members', work / 'members.txt', '--entry', MEMBERS[0],
                      '--entry', MEMBERS[1], '--out', work / 'selected-module.bc',
                      '--graph', work / 'source-calls.tsv'], 'select-component')
        command(out, ['llvm-extract-18', '--recursive', *['--func='+n for n in MEMBERS],
                      work / 'selected-module.bc', '-o', work / 'source.bc'], 'extract-source')
        # The selected linker module still retains image assembly/metadata. Only
        # this disposable derived module is removed; canonical inputs stay in place.
        (work / 'selected-module.bc').unlink()
        packed(out / 'source.bc.gz', (work / 'source.bc').read_bytes())
        packed(out / 'source-calls.tsv.gz', (work / 'source-calls.tsv').read_bytes())
        for name in ('minmax_fixture.h', 'minmax_fixture.c', 'minmax_control.cpp', 'run_minmax.py'):
            packed(out / (name + '.gz'), (HERE / name).read_bytes())
        common = ['clang-18', '-O2', '-g', '-fshort-wchar', '-fno-vectorize', '-fno-slp-vectorize']
        command(out, [*common, '-emit-llvm', '-c', HERE / 'minmax_fixture.c',
                      '-o', work / 'fixture.bc'], 'fixture')
        command(out, ['llvm-link-18', work / 'source.bc', work / 'fixture.bc',
                      '-o', work / 'linked.bc'], 'link-fixture')
        command(out, ['opt-18', '-passes=internalize,globaldce,verify',
                      '-internalize-public-api-list=' + ','.join(MEMBERS[:2]) + ',rt_minmax_entry,rt_fixture_license',
                      work / 'linked.bc', '-o', work / 'component.bc'], 'keep-exports')
        env = dict(os.environ, EBPFOS_TYPE_BTF=str(args.kernel_build / 'vmlinux'),
                   EBPFOS_STATIC_CALL_BTF=str(CANONICAL / 'vmlinux.btf'),
                   EBPFOS_ASM_FILES_FEATURES=str(CANONICAL / 'feature-bits.tsv'),
                   P_X86_TABLE=str(CANONICAL / 'p-source-table.tsv'))
        current = work / 'component.bc'
        for stage, plugins, passes in stages:
            target = work / (stage + '.bc')
            command(out, ['opt-18', *['-load-pass-plugin='+str(compiler / (p+'.so')) for p in plugins],
                          '-passes='+passes, current, '-o', target], 'lower-'+stage, env=env)
            current = target
        command(out, ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', current,
                      '-o', work / 'component.o'], 'emit-component')
        packed(out / 'component.o.gz', (work / 'component.o').read_bytes())
        packed(out / 'final.ll.gz', command(out, ['llvm-dis-18', current, '-o', '-'], 'final-ir'))
        command(out, [*common, '-Drt_minmax_entry=native_minmax_entry',
                      '-Drt_observation=native_observation', '-c', HERE / 'minmax_fixture.c',
                      '-o', work / 'native-fixture.o'], 'native-fixture')
        command(out, ['clang-18', '-O2', '-c', work / 'source.bc',
                      '-o', work / 'native-source.o'], 'native-source')
        library = args.kernel_build.parent / 'source/tools/lib/bpf/libbpf.a'
        command(out, ['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
                      '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
                      HERE / 'minmax_control.cpp', work / 'native-fixture.o', work / 'native-source.o',
                      library, '-lelf', '-lz', '-lzstd', '-o', work / 'control'], 'control')
        command(out, ['clang-18', '--version'], 'compiler-version')
        image = args.kernel_build / 'arch/x86/boot/bzImage'
        path = ROOT / 'experiments/proto/archive/native-abi/percpu-gs-origin/run.py'
        packed(out / 'transport.py.gz', path.read_bytes())
        spec = importlib.util.spec_from_file_location('rt_transport', path)
        transport = importlib.util.module_from_spec(spec); spec.loader.exec_module(transport)
        packed(out / 'context.json.gz', json.dumps(dict(
            compiler_run=str(args.compiler_run), compiler=record['compiler'],
            stages=stages, image=str(image),
            image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
            source_ir=str(CANONICAL / 'linked-ir.bc'),
            source_ir_sha256=record['input']['linked-ir.bc'],
            kernel_revision=subprocess.check_output(['git', '-C', ROOT / 'kernel', 'rev-parse', 'HEAD'], text=True).strip()
        ), indent=2).encode())
        for mode in ('native', 'compiled'):
            files = {'control': work / 'control'}
            if mode == 'compiled': files['component.o'] = work / 'component.o'
            launch = '/control ' + mode + ' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc'
            transport.guest(out, work, image, files, launch, mode)
            if gzip.decompress((out / mode / 'control.rc.gz').read_bytes()).strip() != b'0':
                raise RuntimeError(mode + ' controller failed')
            print(mode + ' KVM complete', flush=True)
        rows = []
        for mode in ('native', 'compiled'):
            text = gzip.decompress((out / mode / 'cases.csv.gz').read_bytes()).decode()
            rows.append(list(csv.DictReader(io.StringIO(text))))
        if len(rows[0]) != 32768 or rows[0] != rows[1]:
            raise RuntimeError('missing or different returns/state snapshots')
        summary = dict(calls=len(rows[0]), histories=1024, differences=0,
                       scope='Private long-lived state; unchanged Linux exports; no runtime switch or Linux caller admission claim.')
        packed(out / 'summary.json.gz', json.dumps(summary, indent=2).encode())
        print(json.dumps(summary), flush=True)
        # Raw code and outputs above are compressed before disposable guest files go.
        shutil.rmtree(work)
    except Exception:
        packed(out / 'failure.log.gz', traceback.format_exc().encode())
        raise


if __name__ == '__main__': main()
