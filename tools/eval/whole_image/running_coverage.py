"""Attribute recorded running-image tiers; never decide whether code may load.

W2 counts source functions and their resident copies. AOT counts final ELF
definitions, including aliases and boot code. These populations stay separate.
"""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
import os
from pathlib import Path
import re

from tools.aot.link import read_tiers, write_tiers
from tools.eval.whole_image.verifier_diagnostics import classify, verifier_failure


def read(path):
    path = Path(path)
    data = path.read_bytes()
    return gzip.decompress(data).decode(errors='replace') if path.suffix == '.gz' else data.decode(errors='replace')


def proof(text):
    diagnostic, _ = verifier_failure(text)
    return dict(stage='verifier', cause=classify(diagnostic), diagnostic=diagnostic)


def owner(stage, cause=''):
    if stage == 'verifier' or cause == 'native_variadic_abi' or (stage == 'measurement' and cause.endswith('kernel_fault')):
        return 'U/VERIFY2/VERIFY3'
    if stage == 'compiler':
        return 'P/COMPILE2'
    return 'WK/EXTRACT/NOREFUSE/AOTALL'


def refusal_cause(record):
    reason = record['reason']
    if reason.startswith('component is not replaceable'):
        component = record['discovery']
        cause = ('boot_only' if component.get('boot_only') else
                 'native_only_holder' if component.get('native_only_holders') else
                 'unbound_entry' if component.get('unbound_entries') else
                 'incomplete_inline_ranges' if not component.get('inline_ranges_complete', True) else
                 'component_not_replaceable')
        return dict(stage='extraction', cause=cause, diagnostic=reason)
    if reason.startswith('native target resolution'):
        # Keep the actual target/import diagnostics, without a class per symbol.
        reasons = {target['reason'] for target in record['targets']}
        reasons.update(imp['reason'] for target in record['targets'] for imp in target.get('imports', []))
        return dict(stage='preparation', cause='; '.join(sorted(reasons)), diagnostic=json.dumps(record['targets']))
    log = Path(record.get('logs', ''))
    text, stage = reason, 'extraction'
    if log.is_file():
        body = read(log)
        marker = 'COMPONENT '+str(record.get('census_local_index', ''))+' '
        if marker not in body:
            # Older extractors retain component IDs beside the local ordinal.
            match = re.search(r'^COMPONENT \d+ '+re.escape(record['component'])+r'\s*$', body, re.M)
            marker = match[0] if match else None
        text = body.split(marker, 1)[-1].split('\nCOMPONENT ', 1)[0] if marker else reason
    elif log.is_dir() and record.get('command'):
        for command in log.glob('*.json'):
            try:
                matches = json.loads(read(command)) == record['command']
            except ValueError:
                continue
            diagnostic = command.with_suffix('.log')
            if matches and diagnostic.is_file():
                text, stage = read(diagnostic), command.stem.split('.')[-1]
                break
    if reason.startswith('compiler refused'):
        if str(record.get('returncode')) in {'-9', '124'}:
            cause = 'compiler_process_killed' if str(record['returncode']) == '-9' else 'compiler_process_timeout'
            return dict(stage='measurement', cause=cause, diagnostic=text)
        from tools.eval.whole_image.report import compiler_cause
        cause, diagnostic = compiler_cause(dict(compiled=False, compiler_stage=stage), text)
        return dict(stage='compiler', cause=cause, diagnostic=diagnostic)
    # Source-specific symbol names belong in the diagnostic, not the ranking.
    prefixes = ('native import needs its original C register ABI',
                'native entry needs physical ABI lowering', 'missing source member',
                'recursive local calls require a native component')
    cause = next((prefix for prefix in prefixes if prefix in text), reason)
    return dict(stage='extraction', cause=cause, diagnostic=text)


def native_causes(path):
    result = defaultdict(list)
    for record in json.loads(read(path)):
        cause = dict(refusal_cause(record), evidence=str(path), component=record['component'])
        for name in record['members']:
            result[name].append(cause)
    return result


def native_loader_diagnostics(config):
    """Recover libbpf open failures omitted from the structured tier records."""
    if not config.get('stderr') or not config.get('plan'):
        return {}
    targets = {fields[0]: fields[2] for line in read(config['plan']).splitlines()
               if len(fields := line.split('\t')) >= 3}
    result, start = {}, 0
    text = read(config['stderr'])
    markers = re.compile(r'^(?:retained native component\t(object-\d+\.o)\t(-?\d+)|verified rejection\t[^\n]+)$', re.M)
    for marker in markers.finditer(text):
        body = text[start:marker.start()]
        start = marker.end()
        if not marker[1] or marker[1] not in targets:
            continue
        # Only a concrete extern failure is associated here. Generic load
        # summaries and diagnostics from an earlier normal attempt are not.
        failures = re.findall(r"^libbpf: extern .*: (?:func_proto .* incompatible with vmlinux .*|not found in kernel or module BTFs)$", body, re.M)
        if failures:
            diagnostic = failures[-1]
            cause = ('native_import_btf_prototype' if 'incompatible with vmlinux' in diagnostic
                     else 'native_import_missing_btf')
            result[targets[marker[1]]] = dict(stage='loading', cause=cause,
                diagnostic=diagnostic, error=int(marker[2]), evidence=config['stderr'])
    return result


def w2_rows(config):
    causes = native_causes(config['native'])
    loader = native_loader_diagnostics(config)
    tiers = json.loads(read(config['tiers']))
    for row in tiers['functions']:
        if row['tier'] == 'verified':
            yield dict(function=row['function'], tier='verified', causes=[])
            continue
        failures = []
        for copy in row['copies']:
            load = copy.get('load')
            if load and load['tier'] == row['tier']:
                if row['tier'] == 'native':
                    text = load.get('native_rejection') or load.get('verifier_log') or ''
                    diagnostic, _ = verifier_failure(text)
                    category = classify(diagnostic)
                    error = load.get('native_error')
                    bare_errno = error and text.strip() == os.strerror(abs(error))
                    if category.startswith('no_diagnostic') or not text or bare_errno:
                        category = 'native_load_errno_'+str(load.get('native_error'))+'_without_diagnostic'
                    failure = dict(stage='loading', cause=category, diagnostic=diagnostic)
                    recorded = loader.get(load['target'])
                    if category.endswith('_without_diagnostic') and recorded and recorded['error'] == error:
                        failure = {key: value for key, value in recorded.items() if key != 'error'}
                else:
                    failure = proof(load.get('rejection') or '')
                failures.append(dict(failure, evidence=failure.get('evidence', config['tiers']), component=load['target']))
        if row['tier'] == 'native':
            failures.extend(causes.get(row['function'], []))
        if not failures:
            failures = [dict(stage='attribution', cause='missing_recorded_diagnostic', diagnostic=json.dumps(row), evidence=config['tiers'])]
        yield dict(function=row['function'], tier=row['tier'], causes=failures)


def export_diagnostics(path):
    text = read(path)
    # The exporter names every rejected normal attempt, including those whose
    # subsequent trusted load succeeds. Do not classify the trusted log as proof.
    matches = list(re.finditer(r'^verified rejection\t([^\t\n]+)\t(-?\d+)\n', text, re.M))
    result = {}
    for index, match in enumerate(matches):
        end = matches[index+1].start() if index+1 < len(matches) else len(text)
        body = text[match.end():end].split('\nlibbpf:', 1)[0]
        result[match[1]] = proof(body)
    return result


def aot_rows(config):
    native = native_causes(config['native'])
    diagnostics = export_diagnostics(config['stderr'])
    exports = {r['function']: r for r in read_tiers(Path(config['exports']))}
    failed_loads = {}
    if config.get('plan'):
        targets = {fields[0]: fields[2] for line in read(config['plan']).splitlines()
                   if len(fields := line.split('\t')) >= 3}
        for match in re.finditer(r'^load (object-\d+\.o): (-?\d+)$', read(config['stderr']), re.M):
            if match[1] in targets:
                # Historical exporters sometimes retained only errno. Do not
                # substitute a rejection from an earlier successful object.
                failed_loads[targets[match[1]]] = dict(stage='loading',
                    cause='loader_errno_'+match[2], diagnostic=match[0], evidence=config['stderr'])
    programs = defaultdict(list)
    for exported in exports.values():
        if exported['function'] in diagnostics:
            programs[exported['program']].append(exported['function'])
    tiers = list(read_tiers(Path(config['tiers'])))
    aliases = defaultdict(list)
    for row in tiers:
        if row['function'] in diagnostics:
            aliases[row['native_section'], row['offset']].append(row['function'])
    for row in tiers:
        name, tier = row['function'], row['tier']
        failures = []
        if tier == 'trusted':
            original = name if name in diagnostics else next(iter(aliases[row['native_section'], row['offset']]), None)
            if original is None and name in exports:
                # Exported private subprograms inherit their containing
                # object's tier, just as private members do in W2.
                original = next(iter(programs[exports[name]['program']]), None)
            if original:
                failures = [dict(diagnostics[original], evidence=config['stderr'], component=original)]
        elif tier == 'native':
            exported = exports.get(name)
            if name in failed_loads:
                failures = [failed_loads[name]]
            elif exported and exported.get('reason'):
                reason = exported['reason']
                stage = 'JIT' if reason.startswith('jit_') else 'export' if reason.startswith('objtool') else 'loading'
                cause = 'objtool_or_placement' if reason.startswith('objtool_or_placement:') else reason
                failures = [dict(stage=stage, cause=cause, diagnostic=reason, evidence=config['exports'])]
            elif name in native:
                failures = native[name]
            else:
                cause = 'boot_body_not_prepared' if row['native_section'].startswith('.init') else 'no_prepared_source_body'
                failures = [dict(stage='extraction', cause=cause, diagnostic=row['native_section'], evidence=config['tiers'])]
        if tier != 'verified' and not failures:
            failures = [dict(stage='attribution', cause='missing_recorded_diagnostic', diagnostic=name, evidence=config['tiers'])]
        yield dict(function=name, tier=tier, causes=failures)


def component_rows(path):
    for line in read(Path(path)/'per-function.jsonl.gz').splitlines():
        row = json.loads(line)
        failures = []
        for failure in row['failures']:
            # A later trusted-load failure is the cause of native placement;
            # its nested proof rejection remains available in the source row.
            stage = failure['stage']
            category = failure['failure_class']
            if stage in {'verifier', 'verified_load', 'trusted_load'}:
                current = classify(failure['diagnostic'])
                if current != 'other' and not current.startswith('no_diagnostic'):
                    category = current
            stage = 'compiler' if stage not in {'discovery', 'extract', 'measurement', 'verifier', 'verified_load', 'trusted_load', 'diagnostic'} else stage
            if stage == 'verified_load':
                stage = ('loading' if category in {
                    'unresolved_symbol', 'elf_section', 'native_catalog',
                    'koperation_registration', 'btf_metadata'} else 'verifier')
            stage = {'discovery': 'extraction', 'extract': 'extraction', 'trusted_load': 'loading'}.get(stage, stage)
            failures.append(dict(stage=stage, cause=category, diagnostic=failure['diagnostic'], evidence=str(path), component=failure['component']))
        if row['tier'] != 'verified' and not failures:
            failures = [dict(stage='attribution', cause='missing_recorded_diagnostic', diagnostic=row['function'], evidence=str(path))]
        yield dict(function=row['function'], tier=row['tier'], causes=failures)


def completed_census_counts(spec):
    """An interrupted census supplies no final totals, including no zeroes."""
    status = Path(spec['status'])
    if not status.is_file() or json.loads(read(status))['returncode'] != 0:
        return []
    summary = json.loads(read(Path(spec['raw'])/'summary.json.gz'))
    return [dict(cohort='per-function-census', metric=metric, functions=summary[key])
            for metric, key in [('source_functions', 'measured'), ('compiled', 'compiled'),
                                ('own_body_verifier_admitted', 'own_body_admitted')]]


def publish(config, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    groups = []
    for label, reader in [('W2', w2_rows), ('AOT', aot_rows)]:
        if label.lower() in config:
            groups.append((label, list(reader(config[label.lower()]))))
    if config.get('component_census'):
        groups.append(('component-census', list(component_rows(config['component_census']))))
    details, affected, totals = [], defaultdict(set), []
    for cohort, rows in groups:
        for tier, count in Counter(row['tier'] for row in rows).items():
            totals.append(dict(cohort=cohort, metric=tier, functions=count))
        for row in rows:
            if row['tier'] == 'verified':
                continue
            seen = set()
            for failure in row['causes']:
                key = cohort, row['tier'], failure['stage'], failure['cause']
                if key in seen:
                    continue
                seen.add(key)
                affected[key].add(row['function'])
                details.append(dict(cohort=cohort, function=row['function'], tier=row['tier'],
                    owner=owner(failure['stage'], failure['cause']), stage=failure['stage'], cause=failure['cause'],
                    component=failure.get('component', ''), evidence=failure['evidence'],
                    diagnostic=' '.join(failure['diagnostic'].split())[:240].rstrip()))
    ranked = [dict(rank=index, cohort=key[0], tier=key[1], stage=key[2], cause=key[3],
                   functions=len(names), owner=owner(key[2], key[3]))
              for index, (key, names) in enumerate(sorted(affected.items(), key=lambda item: (-len(item[1]), item[0])), 1)]
    if config.get('per_function_census'):
        totals.extend(completed_census_counts(config['per_function_census']))
    for filename, rows in [('causes.csv', ranked), ('functions.csv', details), ('counts.csv', totals)]:
        if rows:
            write_tiers(output/filename, rows)
    return ranked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    publish(json.loads(args.config.read_text()), args.out)


if __name__ == '__main__':
    main()
