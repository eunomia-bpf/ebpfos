#!/usr/bin/env python3
"""Build native modules for retained changed Linux functions, without linking them.

Use the shared source-version compiler and its normal Kbuild/modpost path.
This measures module construction, not source effects or runtime admission.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import shlex
import signal
import subprocess
import sys
import tarfile
import time
from datetime import datetime, timezone
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.componentizer.driver import command as driver_command
from tools.eval.change_study import Study, packed, read, study_analysis
from tools.eval.whole_image.scratch_space import allocated, CAP_BYTES, RESERVE_BYTES


def retained_source(prior, row):
    version = row['function']['versions']['new']
    directory = Path(version['source_artifact']).parent.name
    return prior / row['commit'] / directory / 'new-source.c.gz'


def labeled_source(data, logical):
    # External Kbuild inputs otherwise change __FILE__ in Linux diagnostics.
    # The definition bytes are retained verbatim after this source directive.
    return ('#line 1 '+json.dumps(str(logical))+'\n').encode()+data


def overlay_recipe(recipe, overlay, destination):
    from runtime.native.native_build import recipe_commands
    commands = recipe_commands(recipe)
    commands[0][-1:-1] = ['-ivfsoverlay', str(overlay)]
    destination.write_text('cmd_native := '+' ; '.join(shlex.join(command) for command in commands)+'\n')


def outcome(directory, result):
    """Report the first real compiler failure; a C frontend is not a module."""
    failures = []
    for path in directory.glob('*.log.gz'):
        text = gzip.decompress(path.read_bytes()).decode(errors='replace')
        command, _, message = text.partition('\n')
        if json.loads(command)['rc']:
            failures.append((path.stat().st_mtime_ns, path.name[:-7], message.strip()))
    if failures:
        _, stage, message = min(failures)
        return dict(built=False, stage=stage, message=message)
    module = directory / 'wk_stable_version.ko'
    receipt = directory / 'versions.json'
    if result.returncode == 0 and module.is_file() and receipt.is_file():
        versions = json.loads(receipt.read_text())['versions']
        if len(versions) != 1 or len(versions[0]['entries']) != 1:
            raise ValueError('expected one changed function version')
        return dict(built=True, stage='module', message='', module_bytes=module.stat().st_size)
    return dict(built=False, stage='driver', message=result.stderr.decode(errors='replace').strip())


def join(report, results, out):
    path = report / 'results.csv'
    with path.open() as stream:
        reader = csv.DictReader(stream); fields = list(reader.fieldnames); rows = list(reader)
    by_commit = {row['commit']: [] for row in rows}
    seen = set()
    for result in results:
        key = result['commit'], result['function']
        if key in seen or result['commit'] not in by_commit:
            raise ValueError('unexpected or repeated native version')
        seen.add(key); by_commit[result['commit']].append(result)
    additions = ['native_version_tested', 'native_version_built', 'native_version_loaded', 'native_version_unloaded', 'native_version_failures', 'native_version_raw']
    fields.extend(field for field in additions if field not in fields)
    for row in rows:
        members = by_commit[row['commit']]
        failures = {}
        for member in members:
            if not member['built']:
                lines = member['message'].splitlines()
                errors = [line for line in lines if 'ERROR: modpost:' in line or ': error:' in line or 'LLVM ERROR:' in line]
                reason = errors[0] if errors else lines[0] if lines else member['stage']
                failures[reason] = failures.get(reason, 0) + 1
        row.update(native_version_tested=len(members), native_version_built=sum(m['built'] for m in members),
                   native_version_loaded=sum(m.get('loaded', False) for m in members),
                   native_version_unloaded=sum(m.get('loaded', False) and m.get('unload_rc') == 0 for m in members),
                   native_version_failures=json.dumps(failures, separators=(',', ':')),
                   native_version_raw=str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out))
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n');writer.writeheader();writer.writerows(rows)
    if all('patch_application' in row for row in rows):study_analysis(rows, report, out)
    return dict(tested=len(results), built=sum(row['built'] for row in results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--retained-run', type=Path, required=True)
    for name in ['work', 'out', 'report']: parser.add_argument('--'+name, type=Path)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--functions', help='diagnostic subset; does not update the study CSV')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--through', choices=['build', 'load'], default='load')
    args = parser.parse_args()
    if not 1 <= args.jobs <= 16: parser.error('jobs must be between 1 and 16')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    work = (args.work or Path('/var/tmp/ebpfos-wk')/('native-changes-'+stamp)).resolve()
    out = (args.out or ROOT/'results'/('wk-native-changes-'+stamp)).resolve()
    report = (args.report or args.config.resolve().parent).resolve()
    prior = args.retained_run.resolve(); config = json.loads(args.config.read_text())
    work.mkdir(parents=True, exist_ok=True);out.mkdir(parents=True, exist_ok=True)
    (out/'orchestration-source.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    if allocated() >= CAP_BYTES-RESERVE_BYTES: raise RuntimeError('WK scratch reserve reached')
    snapshot = work/'snapshot'; compiler = work/'native-version'
    if not args.resume:
        revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        archive = subprocess.check_output(['git', 'archive', revision, 'tools/compiler.py', 'tools/componentizer', 'runtime/native/native_build.py'], cwd=ROOT)
        (out/'compiler-source.tar.gz').write_bytes(gzip.compress(archive))
        snapshot.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as source: source.extractall(snapshot, filter='data')
        packed(out/'inputs.json.gz', dict(revision=revision, config=config, retained_run=str(prior),
                                        canonical_inputs_copied=0, kvm_runs=0))
        build = subprocess.run(driver_command('component-link', 'build-native-version', compiler, source_root=snapshot), capture_output=True)
        (out/'compiler-build.log.gz').write_bytes(gzip.compress(build.stdout+build.stderr));build.check_returncode()
    with gzip.open(prior/'per-function.jsonl.gz', 'rt') as stream: originals = [json.loads(line) for line in stream]
    selected = [row for row in originals if row['function'].get('versions', {}).get('new', {}).get('compiled')]
    if args.functions: selected = [row for row in selected if row['function']['function'] in args.functions.split(',')]
    study = Study(SimpleNamespace(config=args.config, work=work/'source-replay', out=out/'source-replay', report=report))
    commits = {row['commit'] for row in selected}; replays = {}
    for candidate in read(prior/'selected.json.gz'):
        if candidate['commit'] not in commits:continue
        replay = study.replay(candidate)
        if replay['mode'] == 'refused':raise RuntimeError('retained image patch no longer applies: '+candidate['commit'])
        replays[candidate['commit']] = replay
    def build_one(row):
        key = row['commit']+'/'+row['function']['function']; destination = out/key
        if args.resume and (destination/'verdict.json.gz').exists():return read(destination/'verdict.json.gz')
        if allocated() >= CAP_BYTES-RESERVE_BYTES: raise RuntimeError('WK scratch reserve reached')
        unit = work/key
        if unit.exists():shutil.rmtree(unit)
        unit.mkdir(parents=True);destination.mkdir(parents=True, exist_ok=True)
        source = retained_source(prior, row); data = gzip.decompress(source.read_bytes())
        build = Path(config['kernel_build']).resolve();module = unit/'module'
        logical = build.parent/'source'/row['function']['path']
        replay = replays[row['commit']]
        if (replay['new']/row['function']['path']).read_bytes() != data:
            raise RuntimeError('retained C differs from the exact image patch replay')
        (unit/'changed.c').write_bytes(labeled_source(data, logical))
        (unit/'roots').write_text(row['function']['function']+'\n')
        recipe = unit/'changed.cmd'
        overlay_recipe(build/row['function']['recipe'], replay['new_overlay'], recipe)
        argv = [sys.executable, snapshot/'runtime/native/native_build.py', '--build', build, '--source-tree', build.parent/'source',
                '--recipe', recipe, '--extractor', compiler, '--out', module,
                '--roots', unit/'roots', '--source', unit/'changed.c', '--module', 'wk_stable_version',
                '--pahole', config.get('pahole', str(build.parent/'pahole/build/pahole'))]
        begin = time.monotonic_ns()
        process = subprocess.Popen(list(map(str, argv)), cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   start_new_session=True, env=dict(os.environ, TMPDIR=str(unit)))
        try:
            stdout, stderr = process.communicate(timeout=180)
            result = subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            stdout, stderr = process.communicate()
            result = subprocess.CompletedProcess(argv, 124, stdout, stderr+b'\nNATIVE_CHANGE_TIMEOUT')
        packed(destination/'command.json.gz', dict(argv=list(map(str, argv)), rc=result.returncode))
        (destination/'driver.log.gz').write_bytes(gzip.compress(result.stdout+result.stderr))
        verdict = dict(commit=row['commit'], function=row['function']['function'], **outcome(module, result),
                       elapsed_ns=time.monotonic_ns()-begin, source_sha256=hashlib.sha256(data).hexdigest(),
                       logical_source=str(logical), kvm_runs=0, publications=0)
        with tarfile.open(destination/'build.tar.gz', 'w:gz') as archive:
            if module.exists():archive.add(module, arcname='module')
        packed(destination/'verdict.json.gz', verdict)
        shutil.rmtree(unit)
        print(json.dumps(verdict), flush=True)
        return verdict
    results = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for future in as_completed([pool.submit(build_one, row) for row in selected]):results.append(future.result())
    with tarfile.open(out/'source-replay.tar.gz', 'w:gz') as archive:archive.add(work/'source-replay', arcname='source-replay')
    results.sort(key=lambda row:(row['commit'], row['function']))
    if args.through == 'load':
        from runtime.link.pipeline import guest
        files = {}; commands = ['echo index,load_rc,unload_rc > /output/modules.csv']
        modules = [row for row in results if row['built']]
        for index, row in enumerate(modules):
            module = work/('stable-'+str(index)+'.ko')
            with tarfile.open(out/row['commit']/row['function']/'build.tar.gz') as archive:
                module.write_bytes(archive.extractfile('module/wk_stable_version.ko').read())
            files[module.name] = module
            commands.extend([f'/bin/busybox insmod /{module.name} > /output/load-{index}.log 2>&1',
                'load_rc=$?', '/bin/busybox rmmod wk_stable_version > /output/unload-'+str(index)+'.log 2>&1',
                'unload_rc=$?', f'echo {index},$load_rc,$unload_rc >> /output/modules.csv'])
        if modules:
            commands.append('/bin/busybox dmesg > /output/dmesg.log')
            image = Path(config['kernel_build']).resolve()/'arch/x86/boot/bzImage'
            guest(work/'guest', out/'load', image, files, '\n'.join(commands)+'\n', 'native-module-load', memory_mib=512, timeout_seconds=180)
            with gzip.open(out/'load/native-module-load/modules.csv.gz', 'rt') as stream: loaded = list(csv.DictReader(stream))
            if len(loaded) != len(modules):raise RuntimeError('module load results incomplete')
            for index, row in enumerate(modules):
                observed = loaded[index]
                if int(observed['index']) != index:raise RuntimeError('module load row order changed')
                row.update(loaded=int(observed['load_rc']) == 0, load_rc=int(observed['load_rc']), unload_rc=int(observed['unload_rc']))
                packed(out/row['commit']/row['function']/'verdict.json.gz', row)
            for path in files.values():path.unlink()
    packed(out/'native-versions.json.gz', results)
    summary = dict(tested=len(results), built=sum(row['built'] for row in results), loaded=sum(row.get('loaded', False) for row in results),
                   kvm_runs=int(args.through == 'load' and any(row['built'] for row in results)), publications=0)
    if not args.functions:summary.update(join(report, results, out))
    packed(out/'summary.json.gz', summary); print(json.dumps(summary), flush=True)


if __name__ == '__main__':main()
