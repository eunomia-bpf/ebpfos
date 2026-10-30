"""Bisect prepared AOT bodies using normal Kbuild and small KVM guests.

Builds are serial and reuse one directory. Guests consume saved boot images,
so up to three selections can boot together after their links. A passing half never
clears its failing parent: interacting failures remain explicit open groups.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import io
import json
import os
from pathlib import Path
import shutil
import time

from tools.aot.build import build
from tools.aot.elf import ELF
from tools.eval.whole_image.image_workloads import workload_script
from tools.kvm_guest import guest, wait_for_guest_memory as wait_for_memory


def split(names):
    middle = len(names)//2
    return names[:middle], names[middle:]


def diagnose(names, evaluate):
    """Find all failing singletons, retaining groups whose halves both pass.

    evaluate accepts a list of selections and returns corresponding verdicts.
    Only 'passed' and actual guest failures are bisectable. Link/host errors
    remain open groups; they must never be reported as a guest culprit.
    """
    pending = [list(names)]
    culprits, groups = [], []
    while pending:
        # Descend promptly to a single failing function, so a shared defect
        # can be repaired before spending more guests on the same class.
        batch = [pending.pop()]
        for selected, verdict in zip(batch, evaluate(batch)):
            if verdict == 'passed':
                continue
            if verdict not in ('panic', 'hang', 'wrong-output'):
                groups.append(dict(functions=selected, behaviour=verdict))
            elif len(selected) == 1:
                culprits.append(dict(function=selected[0], behaviour=verdict))
            else:
                halves = list(split(selected))
                results = evaluate(halves)
                if all(result == 'passed' for result in results):
                    groups.append(dict(functions=selected, behaviour=verdict,
                                       cause='interaction: both halves pass'))
                else:
                    # Queue only failed halves; passing halves already have
                    # real receipts and need no duplicate build or guest.
                    for half, result in reversed(list(zip(halves, results))):
                        if result != 'passed':
                            pending.append(half)
    return culprits, groups


def diagnose_remainder(names, evaluate):
    """Repeat splits when removing known bad bodies exposes another failure.

    A passing half may be masked by a bad body in its sibling. Its union
    with other passing halves therefore needs its own guest, and a failing
    union needs another split. Stop with an explicit open group when a
    round cannot isolate another body; do not call that remainder passing.
    """
    remaining, culprits, groups = list(names), [], []
    while remaining:
        found, opened = diagnose(remaining, evaluate)
        culprits.extend(found)
        for group in opened:
            if group not in groups:
                groups.append(group)
        bad = {item['function'] for item in found}
        remaining = [name for name in remaining if name not in bad]
        verdict = evaluate([remaining])[0] if remaining else 'passed'
        if verdict == 'passed':
            return dict(culprits=culprits, open_groups=groups,
                        remainder_verdict=verdict)
        if not bad:
            return dict(culprits=culprits, open_groups=groups,
                        remainder_verdict=verdict)
        # This failed union will be split next. Earlier open groups are
        # still unexplained observations, even if the next union passes.
    return dict(culprits=culprits, open_groups=groups,
                remainder_verdict='passed')


def first_failure(serial, error):
    lines = serial.splitlines()
    for line in lines:
        if any(word in line for word in ('BUG:', 'Oops:', 'Kernel panic',
                                         'general protection fault')):
            return 'panic', line.strip()
    if 'did not retain TSC:' in str(error):
        # The shared launcher's timing policy can skip the workload entirely.
        # Its completed export is not evidence of a workload or a boot hang.
        return 'host-error', 'timing clock requirement blocked workload: '+str(error)
    if 'SeaBIOS' not in serial and 'Linux version' not in serial:
        return 'host-error', 'No firmware or kernel output: '+str(error)
    # A timeout with no fault is a hang observation, not a cause diagnosis.
    return 'hang', str(error)


def output_difference(case, native, linked):
    """Describe the first changed stable value, keeping timing fields out."""
    columns = case.get('stable_csv_columns')
    if columns is None:
        expected, actual = native.splitlines(keepends=True), linked.splitlines(keepends=True)
    else:
        expected, actual = (list(csv.reader(io.StringIO(data))) for data in (native, linked))
    for number in range(max(len(expected), len(actual))):
        left = expected[number] if number < len(expected) else None
        right = actual[number] if number < len(actual) else None
        if columns is not None:
            if left is None or right is None:
                return f"{case['name']} row {number+1}: native={left!r}, AOT={right!r}"
            for column in columns:
                a = left[column] if left is not None and column < len(left) else None
                b = right[column] if right is not None and column < len(right) else None
                if a != b:
                    return f"{case['name']} row {number+1} column {column}: native={a!r}, AOT={b!r}"
        elif left != right:
            return f"{case['name']} line {number+1}: native={left!r}, AOT={right!r}"
    return ''


class Runner:
    def __init__(self, config, raw, records, *, resume=False):
        self.config, self.raw, self.records = config, Path(raw), Path(records)
        self.raw.mkdir(parents=True, exist_ok=True)
        self.records.parent.mkdir(parents=True, exist_ok=True)
        self.inputs = Path(config['inputs'])
        self.inputs.mkdir(parents=True, exist_ok=True)
        self.entries = {entry['function']: entry for entry in
                        json.loads(Path(config['manifest']).read_text())}
        self.completed = {}
        self.counter = 0
        self.resume = resume
        if resume:
            for directory in sorted(self.raw.glob('trial-*')):
                self.counter = max(self.counter, int(directory.name.removeprefix('trial-'))+1)
                result = directory/'result.json'
                if result.exists():
                    verdict = json.loads(result.read_text())
                    if verdict['verdict'] in ('passed', 'panic', 'hang', 'wrong-output'):
                        names = tuple((directory/'functions.txt').read_text().splitlines())
                        self.completed[names] = verdict
        self.build_config = self.raw/(f'resume-config-{self.counter:04d}.json' if resume else 'config.json')
        self.pool = ThreadPoolExecutor(max_workers=config.get('guests', 3))
        self.baseline = None
        self.dependencies = {}

    def selection(self, names):
        # Outlined compiler bodies have no native fallback. Keep the actual
        # referenced ones with their caller when splitting original bodies.
        selected = set(names)
        pending = list(names)
        while pending:
            name = pending.pop()
            if name not in self.dependencies:
                elf = ELF(self.entries[name]['object'])
                self.dependencies[name] = {
                    elf.symbol_name(symbol) for symbol in elf.symbols
                    if symbol[3] == 0 and elf.symbol_name(symbol) in self.entries
                    and self.entries[elf.symbol_name(symbol)].get('new')}
            for callee in self.dependencies[name]-selected:
                selected.add(callee)
                pending.append(callee)
        return [entry for name, entry in self.entries.items() if name in selected]

    def boot(self, image, label, counts):
        start = time.monotonic()
        directory = self.raw/label
        directory.mkdir(parents=True, exist_ok=True)
        staging = Path(self.config['scratch'])/label
        staging.mkdir(parents=True, exist_ok=True)
        script = staging/'workloads.sh'
        script.write_text(workload_script(self.config['workloads']))
        files = {name: Path(path) for name, path in self.config.get('files', {}).items()}
        files['workloads.sh'] = script
        launch = 'set -e\n/bin/busybox ln -s busybox /bin/sh\n/bin/busybox sh /workloads.sh\n'
        outputs = {}
        def read(name):
            return gzip.decompress((directory/label/(name+'.gz')).read_bytes()).decode()
        try:
            debug = (('-d', self.config['qemu_debug'], '-D', str((directory/'qemu.log').resolve()))
                     if self.config.get('qemu_debug') else ())
            wait_for_memory()
            guest(staging/'guest', directory, image, files, launch, label,
                  memory_mib=2048, timeout_seconds=self.config.get('timeout_seconds', 90),
                  kernel_args=self.config.get('kernel_args', ''),
                  extra_qemu_args=debug,
                  require_tsc=False,
                  retire_staging=True)
            if int(read('launch.rc')):
                raise ValueError('workload launch returned '+read('launch.rc').strip())
            for case in self.config['workloads']:
                if int(read(case['name']+'.rc')):
                    raise ValueError('workload returned nonzero: '+case['name'])
                outputs[case['name']] = read(case['name']+'.stdout')
            wrong = [output_difference(case, self.baseline[case['name']], outputs[case['name']])
                     for case in self.config['workloads'] if self.baseline is not None]
            wrong = [detail for detail in wrong if detail]
            verdict, detail = ('wrong-output', wrong[0]) if wrong else ('passed', '')
        except ValueError as error:
            verdict, detail = 'wrong-output', str(error)
        except RuntimeError as error:
            transcript = directory/(label+'-serial.log.gz')
            serial = gzip.decompress(transcript.read_bytes()).decode(errors='replace') if transcript.exists() else ''
            verdict, detail = first_failure(serial, error)
            if 'did not retain TSC:' in str(error):
                for case in self.config['workloads']:
                    if (directory/label/(case['name']+'.stdout.gz')).is_file():
                        outputs[case['name']] = read(case['name']+'.stdout')
        result = dict(verdict=verdict, detail=detail, seconds=time.monotonic()-start,
                      counts=counts, raw=str(directory), outputs=outputs)
        trace = directory/'qemu.log'
        if trace.exists():
            with trace.open('rb') as source, gzip.open(directory/'qemu.log.gz', 'wb') as target:
                shutil.copyfileobj(source, target)
            trace.unlink()
        (directory/'result.json').write_text(json.dumps(result, indent=2)+'\n')
        # Failed guest staging is regenerable; raw serial has been saved.
        shutil.rmtree(staging)
        return result

    def record(self, label, names, result):
        row = dict(trial=label, verdict=result['verdict'], first_bad_behaviour=result['detail'],
                   phase='link' if result['verdict'] == 'link-error' else 'guest',
                   phase_seconds=round(result['seconds'], 3), raw=result['raw'])
        exists = self.records.exists()
        fields = list(row)
        if exists:
            with self.records.open() as stream:
                fields = next(csv.reader(stream))
        with self.records.open('a') as stream:
            # Older callers retain their old columns, left empty rather than
            # shifting verdicts into columns that once held coverage figures.
            writer = csv.DictWriter(stream, fields, lineterminator='\n')
            if not exists:
                writer.writeheader()
            writer.writerow(row)
        print(json.dumps(dict(trial=label, verdict=result['verdict'], detail=result['detail'])), flush=True)

    def evaluate(self, selections):
        futures, labels = [], []
        for names in selections:
            key = tuple(names)
            if key in self.completed:
                futures.append(None)
                labels.append(None)
                continue
            label = f'trial-{self.counter:04d}'
            self.counter += 1
            labels.append(label)
            directory = self.raw/label
            directory.mkdir()
            (directory/'functions.txt').write_text(''.join(name+'\n' for name in names))
            manifest = self.inputs/'selection.json'
            manifest.write_text(json.dumps(self.selection(names))+'\n')
            start = time.monotonic()
            try:
                wait_for_memory()
                # build() uses subprocess stdout; preserve the entire Kbuild
                # output by invoking this module's build subcommand separately.
                import subprocess
                import sys
                with (directory/'build.log').open('w') as log:
                    subprocess.run([sys.executable, '-m', 'tools.aot.boot_bisect',
                                    '--config', str(self.build_config), '--build'],
                                   stdout=log, stderr=subprocess.STDOUT, check=True)
                # This is a semantic diagnostic. MEASURE owns coverage and
                # its image census; do not audit tiers for every split.
                counts = {}
                image = self.inputs/(label+'.bzImage')
                shutil.copyfile(self.inputs/'aot.bzImage', image)
                futures.append((image, label, counts))
            except subprocess.CalledProcessError as error:
                errors = (directory/'build.log').read_text(errors='replace').splitlines()
                detail = next((line for line in errors if line.startswith('ValueError:')
                               or line.startswith('ERROR:')
                               or 'ld.lld' in line and 'error:' in line), str(error))
                result = dict(verdict='link-error', detail=detail, counts={},
                              seconds=time.monotonic()-start, raw=str(directory))
                (directory/'result.json').write_text(json.dumps(result, indent=2)+'\n')
                self.completed[key] = result
                self.record(label, names, result)
                futures.append(None)
        # Start the completed selections together. A short passing guest
        # should not finish while the next sibling is still being linked.
        futures = [self.pool.submit(self.boot, *job) if job is not None else None for job in futures]
        verdicts = []
        for names, label, future in zip(selections, labels, futures):
            key = tuple(names)
            if future is not None:
                result = future.result()
                self.completed[key] = result
                self.record(label, names, result)
                (self.inputs/(label+'.bzImage')).unlink()
            verdicts.append(self.completed[key]['verdict'])
        return verdicts

    def run(self, names=None):
        self.build_config.write_text(json.dumps(self.config, indent=2)+'\n')
        if self.resume and (self.raw/'summary.json').exists():
            shutil.copyfile(self.raw/'summary.json', self.raw/f'summary-before-{self.counter:04d}.json')
        receipt = self.raw/'native/result.json'
        native = json.loads(receipt.read_text()) if self.resume and receipt.exists() else None
        if native is None:
            native = self.boot(Path(self.config['native_image']), 'native', {})
            self.record('native', [], native)
        if native['verdict'] != 'passed':
            raise RuntimeError('Native baseline failed; bisection cannot continue')
        self.baseline = native['outputs']
        names = list(self.entries) if names is None else list(dict.fromkeys(names))
        missing = set(names)-self.entries.keys()
        if missing:
            raise ValueError('Functions absent from prepared manifest: '+', '.join(sorted(missing)))
        summary = diagnose_remainder(names, self.evaluate)
        (self.raw/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
        self.pool.shutdown()
        return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--raw', type=Path)
    parser.add_argument('--records', type=Path)
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--resume', action='store_true', help='reuse completed guest trials for the same prepared bodies')
    parser.add_argument('--functions', type=Path, help='diagnose these prepared function names, one per line')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if args.build:
        # The linker wrapper consumes the captured native.o. Rebuilding the
        # source archive cannot change that input and would repeat a whole
        # native compile when this independent build has a different path.
        # GNU make does not propagate -o through MAKEFLAGS. Put it in MAKE
        # so Kbuild's output-directory recursion keeps the fixed input too.
        os.environ['MAKE'] = 'make --assume-old=vmlinux.a --assume-old=.'
        # Compression changes packaging only. Use xz's fast preset for the
        # many diagnostic images; Kbuild retains its normal CRC and filter.
        os.environ.setdefault('XZ_OPT', '-0')
        build(config['kernel_source'], config['build'], config['inputs'], config['kernel_config'],
              jobs=config.get('jobs', 2), manifest=Path(config['inputs'])/'selection.json',
              link_only=True, function_pass=config['function_pass'], pahole=config.get('pahole'))
    else:
        if not args.raw or not args.records:
            parser.error('--raw and --records are required')
        if not 1 <= config.get('guests', 3) <= 3:
            parser.error('guest count must be between one and three')
        names = args.functions.read_text().splitlines() if args.functions else None
        result = Runner(config, args.raw, args.records, resume=args.resume).run(names)
        print(json.dumps(dict(remainder_verdict=result['remainder_verdict'],
                              summary=str(args.raw/'summary.json'))))


if __name__ == '__main__':
    main()
