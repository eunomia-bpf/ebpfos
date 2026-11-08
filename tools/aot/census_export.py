"""Admit and export a census in bounded build guests, then join its manifests."""
import argparse
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import subprocess
import shutil
import sys
from threading import Lock
import gzip
import re

from tools.kvm_guest import available_memory_gib
from tools.aot.elf import ELF
from tools.aot.prepare import pool_labels
from tools.aot.outputs import set_aside


def guest_capacity(memory_mib):
    available = available_memory_gib() << 30
    group = Path('/sys/fs/cgroup')
    limit = group/'memory.max'
    if limit.is_file() and (value := limit.read_text().strip()) != 'max':
        available = min(available, int(value)-int((group/'memory.current').read_text()))
    # Keep the existing export start allowance for host work and other jobs.
    return max(1, (available-(12 << 30))//(memory_mib << 20))


def run(args):
    try:
        failures = _run(args)
    except BaseException:
        # A failed orchestration did not produce a current joined result:
        # the earlier manifest moves aside, so the make caller finds none.
        set_aside(args.output/'manifest.json')
        raise
    if failures:
        raise RuntimeError('export batches failed; see '+str(args.output/'receipt.json'))


def _run(args):
    args.output.mkdir(parents=True, exist_ok=True)
    # Keep unchanged verdicts and their times, including the joined manifest.
    manifest = args.output/'manifest.json'
    args.run.mkdir(parents=True, exist_ok=True)
    files = json.loads(args.files.read_text())
    pools = json.loads(args.constant_pools.read_text()) if args.constant_pools else {}
    pools = pool_labels(files, pools)
    plan = Path(files['image.tsv']).read_text().splitlines()
    native = ELF(args.native, load_data=False)
    bodies = {}
    for _, name, section, offset, _ in native.functions():
        bodies.setdefault(name, set()).add((section, offset))
    manifests, failures = {}, []
    children, lock = set(), Lock()
    def batch(label, indices):
        folder = args.output/label
        folder.mkdir(exist_ok=True)
        lines = [plan[index] for index in indices]
        old_lines = (folder/'image.tsv').read_text().splitlines() if (folder/'image.tsv').is_file() else []
        inputs = ({'field-authority.tsv': files['field-authority.tsv']}
                  if 'field-authority.tsv' in files else {})
        for index, line in enumerate(lines):
            fields = line.split('\t')
            for name in (fields[0], fields[4]):
                if name != '-':
                    inputs[name] = files[name]
        write_if_changed(folder/'image.tsv', '\n'.join(lines)+'\n')
        inputs['image.tsv'] = str((folder/'image.tsv').resolve())
        batch_pools = pool_labels(pools, indices)
        write_if_changed(folder/'files.json', json.dumps(inputs, indent=2)+'\n')
        command = [sys.executable, '-m', 'tools.aot.export', '--files', str(folder/'files.json'),
                   '--driver', str(args.driver), '--kernel-image', str(args.kernel_image),
                   '--run', str(args.run/label), '--output', str(folder/'objects'),
                   '--native', str(args.native), '--objtool', str(args.objtool),
                   '--config', str(args.config), '--source-config', str(args.source_config),
                   '--memory-mib', str(args.memory_mib), '--timeout-seconds', str(args.timeout_seconds)]
        if getattr(args, 'load_jobs', 1) != 1:
            command.extend(['--load-jobs', str(args.load_jobs)])
        if getattr(args, 'cpus', 4) != 4:
            command.extend(['--cpus', str(args.cpus)])
        if batch_pools:
            write_if_changed(folder/'pools.json', json.dumps(batch_pools)+'\n')
            command.extend(['--constant-pools', str(folder/'pools.json')])
        persistent = getattr(args, 'verifier_inputs', None) is not None and not args.collect_only
        incremental = None
        if persistent:
            from tools.aot.export import reload_plan, save_verdicts
            options = SimpleNamespace(**vars(args))
            options.run, options.output = args.run/label, folder/'objects'
            options.previous_plan = old_lines
            options.constant_pools = folder/'pools.json' if batch_pools else None
            incremental = reload_plan(inputs, options)
            if not incremental['changed'] and (folder/'objects/manifest.json').is_file():
                save_verdicts(options, incremental)
                previous = json.loads((folder/'receipt.json').read_text()) if (folder/'receipt.json').exists() else {}
                return label, folder, previous.get('returncode', 0), label+'.log'
            write_if_changed(folder/'reload.json', json.dumps(incremental, indent=2)+'\n')
            command.extend(['--reload-plan', str(folder/'reload.json')])
        receipt_path = folder/'receipt.json'
        identity = dict(command=list(command))
        previous = json.loads(receipt_path.read_text()) if receipt_path.exists() else {}
        recorded = (folder/'objects/manifest.json').is_file() and (previous.get('returncode') == 0 or (
            # In a persistent tree, refused or stopped loads are the batch's
            # verdicts (objects/failures.json), kept like any made target.
            getattr(args, 'verifier_inputs', None) is not None and (folder/'objects/failures.json').is_file()))
        completed = not persistent and {key: value for key, value in previous.items() if key != 'returncode'} == identity and recorded
        if completed:
            stamp = receipt_path.stat().st_mtime
            # The plan and pools are inputs too: they change when the batch's
            # members change.
            sources = [Path(path) for path in inputs.values()] + [folder/'pools.json', folder/'files.json']
            sources += [args.kernel_image, args.driver, *(getattr(args, 'verifier_inputs', None) or [])]
            completed = all(path.stat().st_mtime <= stamp for path in sources if path.exists())
        if completed and not args.collect_only and (args.resume or getattr(args, 'verifier_inputs', None) is not None):
            # Collection runs objtool/objcopy and rewrites every JIT object.
            # A made batch already has those outputs: do not recollect it.
            collection_sources = [args.native, args.objtool, args.config, args.source_config,
                                  Path(__file__).with_name('export.py'),
                                  Path(__file__).with_name('jit.py')]
            if all(path.stat().st_mtime <= stamp for path in collection_sources if path.exists()):
                return label, folder, previous['returncode'], label+'.log'
        collect = args.collect_only or ((args.resume or getattr(args, 'verifier_inputs', None) is not None) and completed)
        if (args.resume or getattr(args, 'verifier_inputs', None) is not None) and not collect and not persistent and (args.run/label).exists():
            # A cancelled extraction can contain export.rc before the object
            # files have arrived. Preserve it and run the unfinished guest.
            suffix = 0
            while (args.run/(label+f'.incomplete-{suffix:03d}')).exists():
                suffix += 1
            shutil.move(args.run/label, args.run/(label+f'.incomplete-{suffix:03d}'))
        if collect:
            command.append('--collect-only')
        (folder/('collect-command.json' if collect else 'command.json')).write_text(json.dumps(command)+'\n')
        log_name = label+('-collect.log' if collect else '.log')
        with (args.run/log_name).open('w') as stream:
            with lock:
                process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT)
                children.add(process)
            try:
                rc = process.wait()
            finally:
                with lock:
                    children.discard(process)
        temporary = receipt_path.with_suffix('.json.new')
        temporary.write_text(json.dumps(dict(identity, returncode=rc))+'\n')
        temporary.replace(receipt_path)
        return label, folder, rc, log_name

    capacity = guest_capacity(args.memory_mib)
    workers = min(getattr(args, 'jobs', 1) or capacity, capacity)
    print('export batch workers:', workers, flush=True)
    executor = ThreadPoolExecutor(max_workers=workers)
    try:
        # A tree's units keep their numbers (tools/aot/extract_units.py) and
        # a batch holds a range of them, so a unit added or removed changes
        # only its own batch. Other plans are cut in order.
        numbers = [re.fullmatch(r'object-\d+_(\d+)\.o', line.split('\t')[0]) for line in plan]
        numbered = all(numbers)
        groups = {}
        for index, number in enumerate(numbers):
            groups.setdefault((int(number[1]) if numbered else index) // args.batch_size, []).append(index)
        # The active batches; folders of batches that no longer exist stay
        # untouched and out of the evidence (audit 2026-11-07 F25).
        write_if_changed(args.output/'batches.json',
                         json.dumps([f'batch-{key:03d}' for key in sorted(groups)])+'\n')
        futures = {executor.submit(batch, f'batch-{key:03d}', indices): f'batch-{key:03d}'
                   for key, indices in sorted(groups.items())}
        results = []
        for future in as_completed(futures):
            label = futures[future]
            try:
                results.append(future.result())
            except Exception as error:
                log_name = label+'.log'
                with (args.run/log_name).open('a') as stream:
                    stream.write(str(error)+'\n')
                results.append((label, args.output/label, 1, log_name))
        results.sort(key=lambda result: result[0])
        # Ordered collection retains deterministic native-alias selection.
        for label, folder, rc, log_name in results:
            partial = rc and all((folder/'objects'/name).is_file()
                                 for name in ('manifest.json', 'failures.json'))
            if partial:
                failures.extend(dict(batch=label, rc=rc, function=item['function'],
                                     program=item['program'], load_error=item['load_error'],
                                     reason=item['reason'], log=str(args.run/log_name))
                                for item in json.loads((folder/'objects/failures.json').read_text()))
            if rc and not partial:
                active = set()
                serial = args.run/label/'run-serial.log.gz'
                if serial.exists():
                    for line in gzip.decompress(serial.read_bytes()).decode(errors='replace').splitlines():
                        if line.startswith('AOT load begin '):
                            active.add(line.split()[3])
                        elif line.startswith('AOT load complete '):
                            active.discard(line.split()[3])
                lines = (folder/'image.tsv').read_text().splitlines()
                failed_objects = active or {line.split('\t')[0] for line in lines}
                failures.extend(dict(batch=label, rc=rc, object=obj,
                    functions=[line.split('\t')[2] for line in lines if line.split('\t')[0] == obj],
                    log=str(args.run/log_name), serial=str(serial)) for obj in sorted(failed_objects))
            else:
                for entry in json.loads((folder/'objects/manifest.json').read_text()):
                    # Only aliases at the same native address share a body. A
                    # text section can contain several independent functions.
                    choices = bodies.get(entry['function'], set())
                    key = (next(iter(choices)) if not entry.get('new') and len(choices) == 1
                           else ('name', entry['function']))
                    old = manifests.get(key)
                    if old is None or (old['tier'] == 'trusted' and entry['tier'] == 'verified'):
                        manifests[key] = entry
            print(label, 'complete' if not rc else 'failed; see '+str(args.run/log_name), flush=True)
    finally:
        with lock:
            active = list(children)
            for process in active:
                process.terminate()
        for process in active:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill(); process.wait()
        executor.shutdown(wait=True, cancel_futures=True)
    write_if_changed(args.output/'transport-failures.json', json.dumps(failures, indent=2)+'\n')
    write_if_changed(manifest, json.dumps(list(manifests.values()), indent=2)+'\n')
    write_if_changed(args.output/'receipt.json', json.dumps(dict(
        status='failed' if failures else 'passed', failures=failures), indent=2)+'\n')
    return failures


def write_if_changed(path, text):
    """Keep an unchanged batch input and its time, as make needs."""
    if not path.is_file() or path.read_text() != text:
        path.write_text(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('files', 'driver', 'kernel-image', 'run', 'output', 'native', 'objtool',
                 'config', 'source-config'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--constant-pools', type=Path)
    parser.add_argument('--jobs', type=int, default=0,
                        help='parallel batch guests; 0 sizes from available memory')
    parser.add_argument('--batch-size', type=int, default=2048)
    parser.add_argument('--memory-mib', type=int, default=4096)
    parser.add_argument('--cpus', type=int, default=4)
    parser.add_argument('--load-jobs', type=int, default=0,
                        help='concurrent object loads per guest; 0 uses its online CPUs')
    parser.add_argument('--timeout-seconds', type=int, default=600,
                        help='stop after this many seconds without console output')
    parser.add_argument('--collect-only', action='store_true')
    parser.add_argument('--resume', action='store_true',
                        help='finish completed guest outputs and run only unfinished batches')
    parser.add_argument('--jit-inputs', type=Path, nargs='*',
                        help='persistent tree: JIT engine inputs invalidate every load tier')
    parser.add_argument('--verifier-inputs', type=Path, nargs='*',
                        help='persistent tree: verifier changes reload only previously verified objects')
    args = parser.parse_args()
    if min(args.batch_size, args.memory_mib, args.timeout_seconds) <= 0:
        parser.error('batch size, memory and timeout must be positive')
    run(args)


if __name__ == '__main__':
    main()
