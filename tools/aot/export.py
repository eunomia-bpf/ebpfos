"""Export a focused source-function batch through the image's verifier and JIT."""
import argparse
from contextlib import ExitStack
from itertools import groupby
import shutil
import errno
import csv
import gzip
import hashlib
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
    # Only entries are linked by name. A subprogram is its program's own body:
    # LLVM may have specialized it there (constants, dropped arguments,
    # calling convention), so a same-named body of another program or of the
    # native image is not it (docs/design/linking.md, "Packaging and
    # verification"). Entries come first, so their programs are known.
    rows.sort(key=lambda row: (row['index'] != '0', row['error'] != '0', row['tier'] != '0'))
    image = ELF(native, load_data=False)
    sites = sites or {}
    constant_pools = constant_pools or {}
    functions = {}
    for index, name, section, offset, size in image.functions():
        functions.setdefault(name, []).append((index, section, offset, size))
    manifest, records, extra, retained_pools = [], native_records, {}, {}
    used_bodies, used_names = set(), set()
    # The exported objects of each program whose entry is in the image, the
    # private symbols of its subprograms and the entry's section family.
    programs, private, families = {}, {}, {}
    scope = hashlib.sha256(str(Path(output).resolve()).encode()).hexdigest()[:8]
    for row in rows:
        name = row['function']
        subprogram = row['index'] != '0'
        symbol = f"{name}__{scope}_{row['program'].replace('-', '_')}" if subprogram else name
        choices = [] if subprogram else functions.get(name, [])
        # Build-only callers never enter the image.
        if name.startswith('__wk_load_test') or symbol in used_names:
            continue
        if subprogram and row['program'] not in programs:
            continue  # its entry is not in the image, so nothing calls it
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
            if symbol in extra:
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
        mapped = [] if subprogram else sites.get(name, [])
        # Original native patch records belong to displaced instructions.
        # The JIT object and objtool describe the generated instructions;
        # their metadata need not duplicate the native compiler's records.
        destination = output/(row['program']+'-'+row['index']+'.o')
        if not reason:
            source = output/('raw-'+destination.name)
            source.write_bytes(gzip.decompress((raw/'run/objects'/(row['file']+'.gz')).read_bytes()))
            native_section = image.sections[selected].name if selected is not None else '.text.'+symbol
            source_section = (sections or {}).get(row['program'], {}).get(name)
            from tools.aot.place_sections import body_section, section_family
            if source_section is not None:
                native_section = body_section(source_section, symbol)
            if subprogram:
                # Only its entry calls it. A compiler-created subprogram takes
                # the entry's family, as derived helpers take their callers';
                # a source copy keeps its own section (.ref.text may refer to
                # init data) unless its entry is init text, which bounds
                # every call.
                family = families[row['program']]
                if source_section is None or family.startswith('.init.text'):
                    native_section = body_section(family, symbol)
            else:
                families[row['program']] = section_family(native_section)
            finish(source, destination, mapped, section=native_section)
            programs.setdefault(row['program'], []).append(destination)
            if subprogram:
                private.setdefault(row['program'], {})[name] = symbol
            if not reason:
                entry = dict(function=symbol, object=str(destination.resolve()), tier=tier)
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
                    extra[symbol] = entry
                used_names.add(symbol)
        records.append(dict(function=name, program=row['program'], index=row['index'],
                            load_tier=tier, export_errno=row['error'],
                            object=str(destination.resolve()) if not reason else '', reason=reason))
    # AOT contains every successfully exported census body, including roots
    # absent from the optimized native image. No live-entry selection or
    # reachability filter determines whether a compiled body enters the link.
    manifest.extend(extra.values())
    # Calls between a program's functions name its subprograms privately.
    for program, names in private.items():
        flags = [f'--redefine-sym={old}={new}' for old, new in names.items()]
        for destination in programs[program]:
            subprocess.run(['llvm-objcopy-18', *flags, str(destination)], check=True)
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    if records:
        with (output/'functions.csv').open('w') as stream:
            writer = csv.DictWriter(stream, records[0], lineterminator='\n')
            writer.writeheader(); writer.writerows(records)
    return manifest


def export_units(files, args):
    """Load every planned object in one guest; keep its verifier result and JIT exports."""
    plan = [line.split('\t') for line in files['image.tsv'].read_text().splitlines()]
    pending = list(range(len(plan)))
    loader_rc = 0
    raw = args.run/'run'
    if pending:
        supplied = dict(files, image_export=args.driver)
        load_option = ' '+str(args.load_jobs) if getattr(args, 'load_jobs', 1) != 1 else ''
        launch = '/image_export /image.tsv /output/objects'+load_option+' > /output/export.stdout 2> /output/export.stderr\necho $? > /output/export.rc\n/bin/busybox dmesg > /output/kernel.log\n'
        with tempfile.TemporaryDirectory(prefix='aot-a1-guest-', dir=os.environ.get('TMPDIR','/var/tmp')) as temporary:
            guest(Path(temporary), args.run, args.kernel_image, supplied, launch, 'run',
                  memory_mib=args.memory_mib, timeout_seconds=args.timeout_seconds,
                  retire_staging=True, cpus=getattr(args, 'cpus', 4))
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
            # Stage compressed bodies before plan-label renaming: a later local
            # label may equal an earlier destination label.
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
            def mapped_loads():
                for row in csv_rows(folder/'loads.csv.gz'):
                    if row.get('program'):
                        local = int(row['program'].removeprefix('entry-'))
                        row['program'] = 'entry-'+str(pending[local])
                    yield row
            writers['loads'].writerows(mapped_loads())
    for name in fields:
        (folder/(name+'.csv.gz.new')).replace(folder/(name+'.csv.gz'))
    (raw/'export.rc.gz').write_bytes(gzip.compress(f'{loader_rc}\n'.encode()))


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
