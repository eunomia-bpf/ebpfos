#!/usr/bin/env python3
"""Run WK's full compiler/stock-verifier batch on an existing L1 image.

The source IR and assembled bytes remain canonical. Descriptor bindings and
stock admission use the selected image, so its counts are a separate baseline.
"""
import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import importlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = Path('/workspaces/canonical/20261006-2d3e88d9f')


def recover_stock(wk, build, run, rows):
    # An interrupted guest may have finished sending its results. Recover only
    # complete, checksum-valid streams with their real verifier/libbpf records.
    recovered = set()
    serials = sorted((run/'kvm').glob('*.serial.gz'))
    serials.extend(sorted(p for saved in run.glob('interrupted-kvm-*')
                          for p in saved.glob('*.serial.gz')))
    # Keep complete archives under kvm/: WK's report reparses these logs to
    # identify named global functions. In-memory verdicts alone are discarded.
    archives = {}
    for folder in build.glob('guest-*'):
        if (folder/'serial.log').exists():
            saved = run/'kvm'/(folder.name+'-interrupted.serial.gz')
            wk.packed(saved, (folder/'serial.log').read_bytes())
            serials.append(saved)
        shutil.rmtree(folder)
    for serial in serials:
        try:
            with gzip.open(serial, 'rt') as stream: text = stream.read()
            if 'WK_COMPLETE' not in text or 'WK_RESULTS_END' not in text: continue
            data = wk.decode_results(text)
            with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
                contents = {m.name.removeprefix('./'): archive.extractfile(m).read()
                            for m in archive if m.isfile()}
            indices = {int(n.removesuffix('.json')) for n in contents if n.endswith('.json')}
            # A killed loader can leave only stderr. Keep the other loads in
            # its guest; retry the incomplete loads rather than invent logs or
            # count the killed process as a verifier rejection. The original
            # serial stream remains intact in interrupted-kvm-*.
            indices = {i for i in indices if all(f'{i}.{kind}' in contents
                       for kind in ['verifier', 'libbpf'])} - recovered
        except (OSError, EOFError, ValueError, tarfile.TarError): continue
        if not indices: continue
        filtered = io.BytesIO()
        with tarfile.open(fileobj=filtered, mode='w:gz') as archive:
            for index in sorted(indices):
                for kind in ['json', 'verifier', 'libbpf']:
                    name = f'{index}.{kind}'
                    member = tarfile.TarInfo(name)
                    member.size = len(contents[name])
                    archive.addfile(member, io.BytesIO(contents[name]))
        for index in indices:
            wk.apply_verdict(rows[index], json.loads(contents[f'{index}.json']),
                contents[f'{index}.verifier'].decode(errors='replace'),
                contents[f'{index}.libbpf'].decode(errors='replace'))
        recovered.update(indices)
        archives[serial] = filtered.getvalue()
    if (run/'kvm').exists():
        # Keep prior streams intact when verify_all numbers new batches from 0.
        saved = run/('interrupted-kvm-'+datetime.now(timezone.utc).strftime('%H%M%S%f'))
        (run/'kvm').rename(saved)
    (run/'kvm').mkdir(exist_ok=True)
    for number, data in enumerate(archives.values()):
        (run/'kvm'/f'recovered-{number}.tar.gz').write_bytes(data)
    return recovered


def finish(args, wk, build, run, original, inventory, rows):
    prepared = build/'prepared/linked.bc'
    with gzip.open(run/'identity.json.gz', 'rt') as stream: identity = json.load(stream)
    wk.configure_image(args, identity)
    recovered = recover_stock(wk, build, run, rows)
    print(f'recovered {len(recovered)} complete stock KVM records', flush=True)
    wk.assemble_all(build, run, prepared, inventory, rows, min(args.jobs, args.load_jobs))
    indices = [i for i, row in rows.items() if row['verification'] == 'ready' and i not in recovered]
    print(f'compiled {sum(r["compiled"] for r in rows.values())}; '
          f'recovered {len(recovered)} stock records; remaining loads {len(indices)}', flush=True)
    wk.configure_image(args, identity)
    wk.verify_all(build, run, indices, rows, args.jobs, args.batch_size)
    originals = {r['function'] for r in original}
    final = [r for r in rows.values() if r['function'] in originals]
    auxiliary = [r for r in rows.values() if r['function'] not in originals]
    report = importlib.import_module('report')
    retention = importlib.import_module('retention')
    report.ROOT = ROOT; report.HERE = run
    # This baseline owns its report and retention, never WK's shared outputs.
    retention.prune = lambda _: []
    summary = report.publish(run, final, inventory, 0, auxiliary)
    wk.audit_results(run)
    for name in ['objects', 'units', 'load-objects']: shutil.rmtree(run/name, ignore_errors=True)
    for name in ['compile', 'rows', 'link']: retention.bundle_raw(run/name)
    shutil.rmtree(build)
    with tarfile.open(run.with_suffix('.tar.gz'), 'w:gz') as archive:
        archive.add(run, arcname=run.name)
    shutil.rmtree(run)
    print(json.dumps({k: summary[k] for k in ['compiled', 'admitted', 'closure_complete', 'auxiliary']}), flush=True)
    print(f'complete {run.with_suffix(".tar.gz")}', flush=True)
    subprocess.run(['python3', ROOT/'experiments/p-asm-files/publish-configured-image.py',
                    '--archive', run.with_suffix('.tar.gz')], check=True)


def resume(args):
    run = args.resume.resolve()
    build = ROOT/'.build/p-mc-configured'/run.name.removeprefix('p-mc-configured-')
    # Keep the compiled plugins and pass recipe frozen. The repaired batch
    # controller can resume compilation as well as load preparation.
    controller = build/'resume-controller'
    shutil.copytree(ROOT/'archive/experiments/wk-whole-kernel', controller,
                    ignore=shutil.ignore_patterns('__pycache__'), dirs_exist_ok=True)
    with tarfile.open(run/('resume-controller-'+datetime.now(timezone.utc).strftime('%H%M%S%f')+'.tar.gz'), 'w:gz') as archive:
        archive.add(controller, arcname='wk-whole-kernel')
        archive.add(__file__, arcname='run-configured-image.py')
    sys.path.insert(0, str(controller))
    wk = importlib.import_module('run')
    wk.ROOT = ROOT; wk.TOOLS = build/'source/tools/componentizer'
    with gzip.open(run/'identity.json.gz', 'rt') as stream: identity = json.load(stream)
    wk.configure_image(args, identity)
    from runtime.link.pipeline import recorded_stages
    wk.FROZEN_STAGES = recorded_stages(run, identity)
    original = list(csv.DictReader((build/'original/functions-0.tsv').open(), delimiter='\t'))
    with gzip.open(run/'functions.tsv.gz', 'rt') as stream:
        inventory = list(csv.DictReader(stream, delimiter='\t'))
    rows = {}
    for record in inventory:
        try:
            with gzip.open(run/'rows'/(record['id']+'.json.gz'), 'rt') as stream:
                row = json.load(stream)
            if row['function'] != record['function']: continue
            if row['compiled']:
                # A killed writer may have saved a row without both artifacts.
                for kind, suffix in [('objects', '.o.gz'), ('units', '.bc.gz')]:
                    with gzip.open(run/kind/(record['id']+suffix), 'rb') as stream:
                        while stream.read(1 << 20): pass
        except (OSError, EOFError, ValueError, KeyError): continue
        row.update(admitted=False, verification='pending')
        rows[int(record['id'])] = row
    if len(rows) != len(inventory):
        # Preserve interrupted diagnostics before retrying their source units.
        missing = [record['id'] for record in inventory if int(record['id']) not in rows]
        saved = run/('interrupted-compilation-'+datetime.now(timezone.utc).strftime('%H%M%S%f')+'.tar.gz')
        with tarfile.open(saved, 'w:gz') as archive:
            for index in missing:
                for relative in ['compile/'+index, 'rows/'+index+'.json.gz',
                                 'objects/'+index+'.o.gz', 'units/'+index+'.bc.gz']:
                    if (run/relative).exists(): archive.add(run/relative, arcname=relative)
        print(f'resume compilation: reuse {len(rows)}/{len(inventory)} completed rows', flush=True)
        rows = wk.compile_all(build, run, build/'prepared/linked.bc', inventory,
                              args.jobs, 0, completed=rows)
    reused = sum(wk.recover_preparation(run, row) for row in rows.values() if row['compiled'])
    print(f'resume {run}; {len(rows)} completed compiler rows; '
          f'{reused} completed load preparations', flush=True)
    finish(args, wk, build, run, original, inventory, rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel-build', type=Path)
    parser.add_argument('--resume', type=Path, help='resume completed compilation using its frozen compiler and saved load preparations')
    parser.add_argument('--jobs', type=int, default=8)
    parser.add_argument('--load-jobs', type=int, default=4)
    parser.add_argument('--batch-size', type=int, default=128)
    args = parser.parse_args()
    if min(args.jobs, args.load_jobs, args.batch_size) < 1:
        parser.error('jobs, load jobs and batch size must be positive')
    if args.resume: return resume(args)
    if args.kernel_build is None: parser.error('--kernel-build is required for a fresh run')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    run = ROOT/'results'/('p-mc-configured-'+stamp)
    build = ROOT/'.build/p-mc-configured'/stamp
    run.mkdir(parents=True); build.mkdir(parents=True)
    snapshot = build/'source'
    shutil.copytree(ROOT/'tools', snapshot/'tools')
    shutil.copytree(ROOT/'archive/experiments/wk-whole-kernel',
                    snapshot/'archive/experiments/wk-whole-kernel',
                    ignore=shutil.ignore_patterns('__pycache__'))
    (snapshot/'kernel').symlink_to(ROOT/'kernel', target_is_directory=True)
    sys.path.insert(0, str(snapshot/'tools/eval/whole_image'))
    wk = importlib.import_module('run')
    wk.ROOT = ROOT; wk.TOOLS = snapshot/'tools/componentizer'
    wk.configure_image(args)
    key = wk.source_key()
    print(f'run {run}; compiler source {key[:12]}', flush=True)
    # This also freezes the separately compiled ownership translation unit.
    wk.ROOT = snapshot
    try: wk.build_all(build, run, args.jobs)
    finally: wk.ROOT = ROOT
    with tarfile.open(run/'compiler-source.tar.gz', 'w:gz') as archive:
        for path in [snapshot/'tools', snapshot/'experiments']:
            archive.add(path, arcname=str(path.relative_to(snapshot)))
    compiler = {p.name: wk.digest(p) for p in build.iterdir() if p.is_file()}
    for path in build.iterdir():
        if path.is_file(): wk.packed(run/'compiler'/(path.name+'.gz'), path.read_bytes())
    identities = {name: wk.digest(CANONICAL/name) for name in
                  ['linked-ir.bc', 'vmlinux.btf', 'image.bzImage', 'p-source-table.tsv']}
    identities['source_btf'] = identities['vmlinux.btf']
    identities.update({'vmlinux.btf': wk.digest(wk.image_btf()),
                       'image.bzImage': wk.digest(wk.image_binary())})
    wk.packed(run/'identity.json.gz', json.dumps(dict(source_key=key, input=identities,
        compiler=compiler, kernel_build=str(wk.KERNEL_BUILD),
        git=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
        kernel_checkout_git=subprocess.check_output(['git', '-C', ROOT/'kernel', 'rev-parse', 'HEAD'], text=True).strip(),
        llvm=subprocess.check_output(['llc-18', '--version'], text=True),
        measurement_protocol=dict(verifier_log_level=2, section_layout='ordinary BPF sections'),
        lowering_stages=wk.stages(build, None, None))).encode())

    def invoke(argv, log, **kwargs):
        rc, text = wk.invoke(argv, run/log, **kwargs)
        if rc: raise RuntimeError(f'{log}: {text[-2000:]}')
        return text

    names = invoke([build/'driver', '--input', CANONICAL/'linked-ir.bc', '--out',
                    '/dev/null', '--source-names'], 'source-names.gz', image_parse=True)
    wk.packed(run/'function-debug-names.tsv.gz', names.encode())
    invoke([build/'units', '--input', CANONICAL/'linked-ir.bc', '--out',
            build/'original', '--inventory'], 'inventory.gz', image_parse=True)
    original = list(csv.DictReader((build/'original/functions-0.tsv').open(), delimiter='\t'))
    if len(original) != wk.TOTAL: raise RuntimeError(f'canonical body count {len(original)}')
    invoke(['python3', ROOT/'experiments/p-asm-files/prepare-batch.py', '--out',
            build/'assembly-catalog.json'], 'assembly-catalog.gz')
    with tarfile.open(ROOT/'results/p-asm-files-20261007.tar.gz') as archive:
        elf = archive.extractfile('p-asm-files-20261007/image.elf').read()
    env = dict(wk.environment(), EBPFOS_ASM_FILES_CATALOG=str(build/'assembly-catalog.json'),
               EBPFOS_ASM_FILES_IMAGE='-', EBPFOS_ASM_FILES_REPORT=str(build/'assembly-report.json'))
    invoke(['opt-18', '-load-pass-plugin='+str(build/'kop-bindings.so'),
            '-load-pass-plugin='+str(build/'asm-files.so'),
            '-passes=ebpfos-koperation-bindings,ebpfos-asm-file-batch,verify',
            CANONICAL/'linked-ir.bc', '-o', build/'assembly.bc'], 'assembly-files.gz',
            env=env, timeout=1800, input_bytes=elf, image_parse=True)
    wk.packed(run/'assembly-inputs.json.gz', json.dumps(dict(
        original_elf_archive='results/p-asm-files-20261007.tar.gz',
        elf_sha256=hashlib.sha256(elf).hexdigest(),
        catalog_sha256=wk.digest(build/'assembly-catalog.json'))).encode())
    del elf
    wk.packed(run/'assembly-report.json.gz', (build/'assembly-report.json').read_bytes())
    invoke(['opt-18', '-load-pass-plugin='+str(build/'bindings.so'),
            '-passes=ebpfos-static-call-lower,ebpfos-indirect-lower,verify',
            build/'assembly.bc', '-o', build/'bindings.bc'], 'bindings.gz',
            env=wk.environment(), timeout=1800, image_parse=True)
    (build/'assembly.bc').unlink()
    invoke([build/'units', '--input', build/'bindings.bc', '--out', build/'prepared',
            '--prepare'], 'prepare.gz', image_parse=True)
    (build/'bindings.bc').unlink()
    prepared = build/'prepared/linked.bc'
    invoke([build/'units', '--input', prepared, '--out', build/'inventory',
            '--inventory'], 'prepared-inventory.gz', image_parse=True)
    inventory = list(csv.DictReader((build/'inventory/functions-0.tsv').open(), delimiter='\t'))
    wk.packed(run/'functions.tsv.gz', (build/'inventory/functions-0.tsv').read_bytes())
    invoke(['opt-18', *['-load-pass-plugin='+str(build/(p+'.so')) for p in
            ['sections', 'clamp', 'fences', 'kop-bindings', 'assembly']],
            '-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,'
            'ebpfos-koperation-bindings,p-x86-lower,p-x86-inline-mc-inventory,verify',
            prepared, '-disable-output'], 'inline-mc.gz',
            env=dict(wk.environment(), P_X86_INLINE_MC_REPORT=str(run/'inline-mc.json')),
            timeout=1800, image_parse=True)
    rows = wk.compile_all(build, run, prepared, inventory, args.jobs, 0)
    finish(args, wk, build, run, original, inventory, rows)


if __name__ == '__main__': main()
