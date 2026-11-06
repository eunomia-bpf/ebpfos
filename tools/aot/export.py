"""Export a focused source-function batch through the image's verifier and JIT."""
import argparse
from contextlib import ExitStack
from itertools import groupby
import shutil
import errno
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from tools.aot.elf import ELF
from tools.aot.jit import config_values, finish
from tools.aot.sections import load_sections
from tools.kvm_guest import guest

# Verifier logs are CSV fields now; Python's small default is not their limit.
csv.field_size_limit(sys.maxsize)


def csv_rows(path):
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as stream:
        yield from csv.DictReader(stream)


def source_layout(source_config, image_config):
    source, image = config_values(source_config), config_values(image_config)
    # This switch selects operation objects and native-result dispatch, with
    # no conditional data members. Keep it in config_values for JIT/cache
    # identity, but do not mistake it for a source member-layout change.
    changed = sorted(key for key in source.keys() | image.keys()
                     if key != 'CONFIG_EBPFOS_KOPERATION' and
                     source.get(key) != image.get(key))


def collect(raw, output, native, tool, config, sites=None, constant_pools=None, sections=None,
            derived_sections=None):
    from runtime.link.pipeline import stage
    Path(output).mkdir(parents=True, exist_ok=True)
    (Path(output)/'manifest.json').unlink(missing_ok=True)
    with stage(output, "aot-export"):
        from runtime.link.pipeline import command_result
        export_rc = int(gzip.decompress((raw/'run/export.rc.gz').read_bytes()))
        partial = bool(export_rc) and (raw/'run/objects/loads.csv.gz').is_file()
        if not partial:
            command_result(export_rc, ['image_export'])
        manifest = _collect(raw, output, native, tool, config, sites, constant_pools, sections,
                            derived_sections, partial=partial)
        if partial:
            raise RuntimeError('image_export reported failed loads; exported objects kept, see '
                               + str(Path(output)/'failures.json'))
        return manifest


def _collect(raw, output, native, tool, config, sites=None, constant_pools=None, sections=None,
             derived_sections=None, partial=False):
    output.mkdir(parents=True, exist_ok=True)
    failures = []
    rows = list(csv_rows(raw/'run/objects/objects.csv.gz'))
    from tools.eval.whole_image.verifier_diagnostics import classify, verifier_failure
    rejections, native_records = {}, []
    for row in csv_rows(raw/'run/objects/loads.csv.gz'):
        if partial and row['tier'] == 'pipeline_bug':
            # The function stays native in the image; its failed load is reported.
            failures.append(dict(function=row['function'], program=row.get('program', ''),
                                 load_error=int(row['load_error']), reason=row.get('rejection', '')))
            native_records.append(dict(function=row['function'], program='', index='',
                                       load_tier='native', export_errno='', object='',
                                       reason='pipeline_bug_'+row['load_error']))
            continue
        if row['tier'] not in ('verified', 'trusted', 'native') or (
                (row['tier'] == 'native') != (int(row['load_error']) < 0)):
            raise RuntimeError('AOT load failed without a JIT verdict: '+str(row))
        if row['tier'] == 'native':
            native_records.append(dict(function=row['function'], program='', index='',
                                       load_tier='native', export_errno='', object='',
                                       reason='jit_errno_'+row['load_error']))
        if row['tier'] != 'trusted':
            continue
        log = row.get('rejection', '')
        cause, instruction = verifier_failure(log) if log else ('unrecorded verifier rejection', None)
        rejections[row.get('program') or row['function']] = dict(
            function=row['function'], error=int(row['verified_error']),
            log_level=int(row['verifier_log_level']) if row.get('verifier_log_level') else None,
            instruction=instruction, cause=cause,
            **{'class': classify(cause) if log else 'unrecorded'})
    if partial:
        (output/'failures.json').write_text(json.dumps(failures, indent=2)+'\n')
    # A source member can also be exported as another unit's subprogram.
    # Prefer an actual accepted export over a trusted copy of the same body.
    rows.sort(key=lambda row: (row['error'] != '0', row['tier'] != '0'))
    image = ELF(native, load_data=False)
    sites = sites or {}
    constant_pools = constant_pools or {}
    functions = {}
    for index, name, section, offset, size in image.functions():
        functions.setdefault(name, []).append((index, section, offset, size))
    manifest, records, extra, retained_pools = [], native_records, {}, {}
    used_bodies, used_names = set(), set()
    for row in rows:
        name = row['function']
        choices = functions.get(name, [])
        # Build-only callers never enter the image. Other absent symbols can
        # be compiler-created source subprograms required by a retained body.
        if name.startswith('__wk_load_test') or name in used_names:
            continue
        reason = ''
        selected = None
        if row.get('jit_error') == '1' and int(row['error']) == errno.EOPNOTSUPP:
            records.append(dict(function=name, program=row['program'], index=row['index'],
                                load_tier='native', export_errno=row['error'], object='',
                                reason='jit_export_errno_'+row['error']))
            continue
        if row['error'] != '0':
            raise RuntimeError('AOT export failed after load: ' + name + ': ' + row['error'])
        elif not choices:
            if name in extra:
                continue
        elif len(choices) == 1:
            _, section, offset, _ = choices[0]
            if (section, offset) in used_bodies:
                continue  # another native alias already supplies this body
            selected = section
        # Export eligibility is independent of native-name counts and section
        # shape. Preserve the emitted object for the actual image link, which
        # resolves its displaced instructions and surviving references.
        tier = {0: 'verified', 1: 'trusted'}.get(int(row['tier']), 'native')
        if not reason and tier == 'native':
            raise RuntimeError('AOT export returned an unknown tier: ' + name)
        mapped = sites.get(name, [])
        # Original native patch records belong to displaced instructions.
        # The JIT object and objtool describe the generated instructions;
        # their metadata need not duplicate the native compiler's records.
        destination = output/(row['program']+'-'+row['index']+'.o')
        if not reason:
            source = output/('raw-'+destination.name)
            source.write_bytes(gzip.decompress((raw/'run/objects'/(row['file']+'.gz')).read_bytes()))
            native_section = image.sections[selected].name if selected is not None else '.text.'+name
            source_section = (sections or {}).get(row['program'], {}).get(name)
            if source_section is not None:
                from tools.aot.place_sections import body_section
                native_section = body_section(source_section, name)
            finish(source, destination, mapped, section=native_section)
            if not reason:
                entry = dict(function=name, object=str(destination.resolve()), tier=tier)
                if tier == 'trusted':
                    entry['verifier_rejection'] = rejections.get(
                        row['program'], rejections.get(name, dict(
                            function=None, error=None, log_level=None, instruction=None,
                            cause='unrecorded verifier rejection', **{'class': 'unrecorded'})))
                if source_section is not None:
                    entry['section'] = native_section
                    entry['source_section'] = source_section
                    if name in (derived_sections or {}).get(row['program'], {}):
                        entry['derived_section'] = True
                if row['program'] in constant_pools:
                    from tools.aot.reemit import pin
                    pool = Path(constant_pools[row['program']]).resolve()
                    if pool not in retained_pools:
                        retained = output/('constants-'+str(len(retained_pools))+'.o')
                        if not retained.exists() or not retained.samefile(pool):
                            retained.unlink(missing_ok=True)
                            pin(pool, retained)
                        retained_pools[pool] = str(retained.resolve())
                    entry['data'] = retained_pools[pool]
                if choices:
                    manifest.append(entry)
                    if len(choices) == 1:
                        used_bodies.add((selected, choices[0][2]))
                else:
                    entry['new'] = True
                    extra[name] = entry
                used_names.add(name)
        records.append(dict(function=name, program=row['program'], index=row['index'],
                            load_tier=tier, export_errno=row['error'],
                            object=str(destination.resolve()) if not reason else '', reason=reason))
    # AOT contains every successfully exported census body, including roots
    # absent from the optimized native image. No live-entry selection or
    # reachability filter determines whether a compiled body enters the link.
    manifest.extend(extra.values())
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    if records:
        with (output/'functions.csv').open('w') as stream:
            writer = csv.DictWriter(stream, records[0], lineterminator='\n')
            writer.writeheader(); writer.writerows(records)
    return manifest


def export_units(files, args):
    """Reuse complete object loads, with their verifier result and JIT exports."""
    from collections import Counter
    from tools.eval.whole_image.cache import Cache, InvalidBlob, verdict_key
    cache = Cache(args.cache or '/var/tmp/ebpfos-source-cache', args.run/'verdict-cache')
    plan = [line.split('\t') for line in files['image.tsv'].read_text().splitlines()]
    groups = {}
    for index, row in enumerate(plan):
        groups.setdefault(row[0], []).append(index)
    targets = Counter(row[2] for row in plan)
    object_inputs = set(groups)
    frame_inputs = {row[4] for row in plan}
    extra = {name:cache.file(path) for name,path in files.items()
             if name not in object_inputs | frame_inputs | {'image.tsv'}}
    cpu = next((line for line in Path('/proc/cpuinfo').read_text().splitlines()
                if line.startswith('flags')), '')
    context = (cache.file(args.kernel_image), cache.file(args.native), cache.file(args.driver))
    settings = dict(consumer='aot-export-v1', memory_mib=args.memory_mib, cpus=getattr(args, 'cpus', 4),
                    cpu=cpu, config=cache.file(args.config), extras=extra)
    if getattr(args, 'load_jobs', 1) != 1:
        settings['load_jobs'] = args.load_jobs
    keys, restored, pending, validated = {}, {}, [], set()
    loader_rc = 0
    raw = args.run/'run'
    complete = False
    try:
        for obj, indices in groups.items():
            protocol = dict(settings, entries=[
                [*plan[i][1:4], cache.file(files[plan[i][4]]) if plan[i][4] in files else plan[i][4],
                 *plan[i][5:]] for i in indices])
            identity = verdict_key(Path(files[obj]).read_bytes(), *context, protocol)
            keys[obj] = identity
            saved = cache.read(identity)
            if saved is not None:
                record, payload = saved
                try:
                    for value in [*record['outputs'].values(), *record.get('logs', {}).values()]:
                        if value not in validated:
                            cache.read_blob(value)
                            validated.add(value)
                except (InvalidBlob, FileNotFoundError):
                    saved = None
                else:
                    restored[obj] = identity
            cache.count('aot_verdict', saved is not None)
            if saved is None:
                pending.extend(indices)
        pending.sort()
        if pending:
            supplied = dict(files, image_export=args.driver)
            if len(pending) != len(plan):
                selected = args.run/'pending-image.tsv'
                selected.write_text(''.join('\t'.join(plan[i])+'\n' for i in pending))
                supplied['image.tsv'] = selected
            load_option = ' '+str(args.load_jobs) if getattr(args, 'load_jobs', 1) != 1 else ''
            launch = '/image_export /image.tsv /output/objects'+load_option+' > /output/export.stdout 2> /output/export.stderr\necho $? > /output/export.rc\n/bin/busybox dmesg > /output/kernel.log\n'
            with tempfile.TemporaryDirectory(prefix='aot-a1-guest-', dir=os.environ.get('TMPDIR','/var/tmp')) as temporary:
                guest(Path(temporary), args.run, args.kernel_image, supplied, launch, 'run',
                      memory_mib=args.memory_mib, timeout_seconds=args.timeout_seconds,
                      retire_staging=True, cpus=getattr(args, 'cpus', 4))
            # An incomplete guest or failed exporter is never a cache receipt.
            rc = int(gzip.decompress((raw/'export.rc.gz').read_bytes()))
            # A loader that finished every object wrote a row for each; its
            # failed loads do not discard the objects it exported.
            if rc and not (raw/'objects/loads.csv.gz').is_file():
                return
            loader_rc = rc
        raw.mkdir(parents=True, exist_ok=True)
        folder = raw/'objects'
        folder.mkdir(exist_ok=True)
        fields = dict(objects=['program','index','function','tier','error','file','bytes','jit_error'],
                      loads=['function','tier','load_error','verified_error','program','verifier_log_level','rejection'])
        with ExitStack() as streams:
            writers = {}
            for name in fields:
                stream = streams.enter_context(gzip.open(folder/(name+'.csv.gz.new'), 'wt', encoding='utf-8', newline=''))
                writer = csv.DictWriter(stream, fields[name], lineterminator=chr(10), extrasaction='ignore')
                writer.writeheader()
                writers[name] = writer
            if pending:
                fresh = list(csv_rows(folder/'objects.csv.gz'))
                by_object = {}
                # Stage compressed bodies before sparse plan-label renaming:
                # a later local label may equal an earlier destination label.
                with tempfile.TemporaryDirectory(prefix='body-labels-', dir=folder) as staging:
                    for row in fresh:
                        if row['file']:
                            (folder/(row['file']+'.gz')).rename(Path(staging)/(row['file']+'.gz'))
                    for row in fresh:
                        local = int(row['program'].removeprefix('entry-'))
                        index = pending[local]
                        row['program'] = 'entry-'+str(index)
                        if row['file']:
                            source = Path(staging)/(row['file']+'.gz')
                            row['file'] = row['program']+'-'+row['index']+'.o'
                            source.rename(folder/(row['file']+'.gz'))
                        writers['objects'].writerow(row)
                        by_object.setdefault(plan[index][0], []).append(row)
                owners = {row[2]:row[0] for row in plan}
                def mapped_loads():
                    for row in csv_rows(folder/'loads.csv.gz'):
                        if row.get('program'):
                            local = int(row['program'].removeprefix('entry-'))
                            row['program'] = 'entry-'+str(pending[local])
                        yield row
                def owner(row):
                    return (plan[int(row['program'].removeprefix('entry-'))][0]
                            if row.get('program') else owners.get(row['function']))
                log_blobs = None
                for obj, batch in groupby(mapped_loads(), owner):
                    loads = list(batch)  # One object's verifier text, never the whole batch.
                    writers['loads'].writerows(loads)
                    indices = groups.get(obj, [])
                    if not indices or obj in restored or any(targets[plan[i][2]] != 1 for i in indices):
                        continue
                    if len(loads) != len(indices) or any(
                            row['tier'] not in ('verified', 'trusted', 'native') or
                            int(row['load_error']) in (-4, -11, -12) or
                            int(row['verified_error']) in (-4, -11, -12, -28) for row in loads):
                        continue
                    slots = {'entry-'+str(i):str(n) for n,i in enumerate(indices)}
                    rows = [dict(row) for row in by_object.get(obj, [])]
                    if any(row['error'] != '0' and row.get('jit_error') != '1' for row in rows):
                        continue
                    outputs = {}
                    for row in rows:
                        slot = slots[row['program']]
                        row['program'] = slot
                        if row['file']:
                            with gzip.open(folder/(row['file']+'.gz'),'rb') as source, (
                                    tempfile.NamedTemporaryFile(dir=args.run)) as unpacked:
                                shutil.copyfileobj(source, unpacked)
                                unpacked.flush()
                                row['file'] = slot+'-'+row['index']+'.o'
                                outputs[row['file']] = cache.blob_file(unpacked.name)
                    for row in loads:
                        if row.get('program'):
                            row['program'] = slots[row['program']]
                    if log_blobs is None:
                        log_blobs = {name:cache.blob_file(raw/name) for name in
                            ('export.stdout.gz','export.stderr.gz','kernel.log.gz') if (raw/name).is_file()}
                    cache.put(keys[obj], dict(kind='aot-verdict-export', outputs=outputs,
                        objects=rows, loads=loads, origin=str(args.run), logs=log_blobs), {})
            written_logs = set()
            for obj, identity in restored.items():
                record, _ = cache.read(identity)
                for name, value in record.get('logs', {}).items():
                    if (name, value) not in written_logs:
                        (raw/('cached-'+value+'-'+name)).write_bytes(cache.read_blob(value))
                        written_logs.add((name, value))
                indices = groups[obj]
                for saved in record['loads']:
                    row = dict(saved)
                    if row.get('program'):
                        row['program'] = 'entry-'+str(indices[int(row['program'])])
                    writers['loads'].writerow(row)
                for saved in record['objects']:
                    row = dict(saved)
                    row['program'] = 'entry-'+str(indices[int(row['program'])])
                    if row['file']:
                        data = cache.read_packed_blob(record['outputs'][row['file']])
                        row['file'] = row['program']+'-'+row['index']+'.o'
                        (folder/(row['file']+'.gz')).write_bytes(data)
                    writers['objects'].writerow(row)
        for name in fields:
            (folder/(name+'.csv.gz.new')).replace(folder/(name+'.csv.gz'))
        (raw/'export.rc.gz').write_bytes(gzip.compress(f'{loader_rc}\n'.encode()))
        complete = True
    finally:
        cache.close(complete)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--files', type=Path, required=True,
                        help='JSON map of guest input names to prepared source files; includes image.tsv')
    parser.add_argument('--driver', type=Path, required=True)
    parser.add_argument('--kernel-image', type=Path, required=True)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--native', type=Path, required=True,
                        help='AOTLINK native vmlinux.o before its objtool pass')
    parser.add_argument('--objtool', type=Path, required=True)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--source-config', type=Path, required=True,
                        help='configuration used to compile the source BPF inputs')
    parser.add_argument('--cache', type=Path, default=os.environ.get('EBPFOS_SOURCE_CACHE'), help='shared content cache, as for compile-source')
    parser.add_argument('--collect-only', action='store_true')
    parser.add_argument('--memory-mib', type=int, default=2048)
    parser.add_argument('--cpus', type=int, default=4)
    parser.add_argument('--load-jobs', type=int, default=1,
                        help='concurrent object loads inside each guest; 0 uses its online CPUs')
    parser.add_argument('--timeout-seconds', type=int, default=600,
                        help='stop after this many seconds without console output')
    parser.add_argument('--constant-pools', type=Path,
                        help='build-only data sidecars by object path or exported program label')
    parser.add_argument('--sites', type=Path,
                        help='JSON map from original function names to rewritten-BPF patch sites')
    args = parser.parse_args()
    source_layout(args.source_config, args.config)
    args.run.mkdir(parents=True, exist_ok=True)
    timing_file = args.run/'timing.json'
    timing = json.loads(timing_file.read_text()) if args.collect_only and timing_file.exists() else {}
    if not args.collect_only:
        before = time.monotonic()
        files = {name: Path(path) for name, path in json.loads(args.files.read_text()).items()}
        memory = subprocess.check_output(['free', '-g'], text=True)
        (args.run/'memory.txt').write_text(memory)
        export_units(files, args)
        timing['guest_seconds'] = time.monotonic() - before
    before = time.monotonic()
    from tools.aot.prepare import pool_labels
    pools = pool_labels(json.loads(args.files.read_text()),
                        json.loads(args.constant_pools.read_text()) if args.constant_pools else {})
    manifest = collect(args.run, args.output, args.native, args.objtool, args.config,
                       json.loads(args.sites.read_text()) if args.sites else None,
                       pools,
                       load_sections(json.loads(args.files.read_text())),
                       load_sections(json.loads(args.files.read_text()), '.BPF.derived_sections'))
    timing['finish_seconds'] = time.monotonic() - before
    (args.run/'timing.json').write_text(json.dumps(timing, indent=2)+'\n')
    print(json.dumps(dict(objects=len(manifest), manifest=str(args.output/'manifest.json'))))


if __name__ == '__main__':
    main()
