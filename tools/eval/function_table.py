"""Render function-check receipts and the existing six-number measurements."""
import argparse
import ast
from contextvars import ContextVar
from contextlib import contextmanager
import csv
import gzip
import io
import json
import os
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import tarfile
import tempfile
import time
import xml.etree.ElementTree as ET
from tools.common import file_lock

ROOT = Path(__file__).resolve().parents[2]
ACTIVE = ContextVar('function_receipt', default=None)
JOURNAL = ContextVar('function_event_journal', default=None)


def event_journal():
    """Use the explicit receipt/command context before the legacy child ABI."""
    active = ACTIVE.get()
    return (JOURNAL.get() or (active or {}).get('event_journal') or
            os.environ.get('EBPFOS_FUNCTION_EVENTS'))


@contextmanager
def journal_events(path):
    token = JOURNAL.set(path)
    try:
        yield
    finally:
        JOURNAL.reset(token)


def load(path):
    try:
        path = Path(path)
        return json.loads(gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_text())
    except (OSError, ValueError):
        return None




def git_state(root):
    """The runner checkout, never a retained image's producer identity."""
    def git(*args):
        result = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True)
        return result.stdout.strip() if result.returncode == 0 else 'unrecorded'
    return dict(commit=git('rev-parse', 'HEAD'),
                drafts=git('diff', '--name-only', '--no-renames', '--ignore-submodules', 'HEAD'))


def observe(kind, *, journal=None, **fields):
    """Record an already chosen operation; never change its decision or outcome."""
    event = dict(kind=kind, **fields)
    active = ACTIVE.get()
    if active is not None:
        active['observations'].append(event)
    elif destination := journal or event_journal():
        # Production commands use subprocesses; retain their actual guest
        # observations in TEST's same receipt rather than losing the context.
        try:
            with file_lock(Path(destination)) as stream:
                stream.write(json.dumps(event)+'\n')
        except Exception as error:
            print('function receipt observation: '+str(error), file=sys.stderr)


def catalog(root):
    """The documented function_check node IDs are the row declarations."""
    rows = []
    for line in (root/'docs/testing.md').read_text().splitlines():
        if not line.startswith('|') or '::test_' not in line:
            continue
        cells = line.split('|')
        label, tests = cells[1].strip(), cells[2]
        nodes = re.findall(r'`([^`]+::test_[^`]+)`', tests)
        # The live table abbreviates its second parameter variant.
        nodes += [nodes[0].split('[')[0]+parameter
                  for parameter in re.findall(r'`(\[[^`]+\])`', tests)] if nodes else []
        for node in nodes:
            if 'test_rung_source_compiles_and_loads' in node or 'test_rung_aot_boot_matches_native' in node:
                for level in range(1, 5):
                    rows.append((f'Rung {level} '+('A' if 'source_compiles' in node else 'B'),
                                 node+f'[{level}]'))
            else:
                suffix = ' '+node.split('[', 1)[1].rstrip(']') if len(nodes) > 1 else ''
                rows.append((label+suffix, node))
    return rows


def legacy_nodes(command):
    """Read old saved invocations of the real checks without executing them."""
    result = []
    if not isinstance(command, list):
        return result
    for argument in command:
        if not isinstance(argument, str):
            continue
        result.extend(re.findall(r'[\w/]+\.py::test_[\w]+(?:\[[^\s]+?\])?', argument))
    if '-c' not in command:
        return result
    try:
        tree = ast.parse(command[command.index('-c')+1])
    except (ValueError, SyntaxError, IndexError):
        return result
    imports = {alias.asname or alias.name: node.module.replace('.', '/')+'.py::'+alias.name
               for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module
               for alias in node.names if alias.name.startswith('test_')}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in imports:
            name = imports[node.func.id]
            if 'test_rung_' in name and node.args and isinstance(node.args[-1], ast.Constant):
                name += '['+str(node.args[-1].value)+']'
            result.append(name)
    return result


def sources(root):
    return (load(root/'experiments/measure/function-table/config.json') or {}).get('receipts', [])


def archive_members(root, descriptors, *, importing=False):
    """Cache only requested JSON members; never unpack build or guest payloads."""
    wanted = {}
    for descriptor in descriptors:
        for key in ('status', 'command', 'context'):
            value = descriptor.get(key, '')
            if '::' in value:
                archive, member = value.split('::', 1)
                wanted.setdefault(archive, set()).add(member)
    documents = {}
    for name, members in wanted.items():
        archive = root/name
        cache = root/'results/measure-function-table/archives'/(archive.name+'.json')
        saved = load(cache) or {}
        if not archive.is_file():
            continue
        stamp = [archive.stat().st_size, archive.stat().st_mtime_ns]
        if importing and (saved.get('archive_stamp') != stamp or not members <= saved.get('members', {}).keys()):
            selected = {}
            with tarfile.open(archive, 'r|gz') as stream:
                for member in stream:
                    if member.name in members and member.isfile():
                        selected[member.name] = json.load(stream.extractfile(member))
                        if members <= selected.keys():
                            break
            saved = dict(archive_stamp=stamp, members=selected)
            _atomic_path, _atomic_text = cache, json.dumps(saved, indent=2)+'\n'
            _atomic_path = Path(_atomic_path)
            _atomic_path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w', dir=_atomic_path.parent, delete=False) as _atomic_stream:
                _atomic_stream.write(_atomic_text)
            os.replace(_atomic_stream.name, _atomic_path)
        if saved.get('archive_stamp') == stamp:
            documents.update({name+'::'+member: data for member, data in saved.get('members', {}).items()})
    return documents


def configured_receipts(root, *, importing=False):
    """Cohort selection is input metadata, never a hand-authored test verdict."""
    descriptors = sources(root)
    archived = archive_members(root, descriptors, importing=importing)
    junit = {}
    def document(reference):
        return archived.get(reference) if '::' in reference else load(root/reference) if reference else None
    for descriptor in descriptors:
        status_ref = descriptor.get('status', '')
        status = document(status_ref)
        context = document(descriptor.get('context', '')) or {}
        command = document(descriptor.get('command', '')) or {}
        row = dict(nodeid=descriptor['nodeid'], configured=True,
                   executed_nodeid=descriptor.get('executed_nodeid', descriptor['nodeid']),
                   canonical=descriptor.get('canonical', False),
                   result_scope=descriptor.get('result_scope', {}),
                   cohort=descriptor.get('cohort', ''), scope=descriptor.get('scope', context.get('scope', '')),
                   input_use=descriptor.get('input_use', 'unrecorded'),
                   repository=dict(commit=command.get('commit', 'unrecorded')) if isinstance(command, dict) else {},
                   images=[], raw=descriptor.get('raw', ''), order=0,
                   timestamp=context.get('utc', context.get('observed_utc', context.get('at', context.get('time',
                             command.get('utc', 'unrecorded') if isinstance(command, dict) else 'unrecorded')))),
                   receipt=status_ref, seconds=None, outcome='no receipt', first_failure='')
        if descriptor.get('junit'):
            name = descriptor['junit']
            if name not in junit:
                junit[name] = list(junit_rows(root/name))
            matched = next((case for case in junit[name]
                            if case['nodeid'] == descriptor['executed_nodeid']), None)
            if matched:
                identity = row['repository']
                row.update(matched, nodeid=descriptor['nodeid'], receipt=descriptor['junit'])
                if identity.get('commit') not in (None, 'unrecorded'):
                    row['repository'] = identity
        elif isinstance(status, dict) and 'returncode' in status:
            row.update(outcome='passed' if status['returncode'] == 0 else 'failed',
                       returncode=status['returncode'], seconds=status.get('seconds'),
                       first_failure=status.get('error', ''))
        elif '::' in status_ref and (root/status_ref.split('::', 1)[0]).is_file():
            row['outcome'] = 'archived receipt; metadata not imported'
        lifecycle = descriptor.get('lifecycle', {})
        if lifecycle.get('state'):
            row.update(outcome=lifecycle['state'], lifecycle=lifecycle,
                       receipt=lifecycle['receipt'], first_failure='')
        # Paired B observations describe its guest images, not the export
        # engine used by A in the same accepted input cohort.
        if descriptor.get('observed_images'):
            for name, version in context.get('versions', {}).items():
                row['images'].append(dict(image=name, version=version))
            for arm in context.get('arms', {}).values():
                row['images'].append(dict(image=arm.get('image', arm.get('kernel')),
                                          version=arm.get('version')))
        for data in (status, context, command):
            if not isinstance(data, dict):
                continue
            identity = data.get('repository', {})
            commit = identity.get('commit') or data.get('repository_commit') or data.get('commit')
            if commit:
                row['repository'] = dict(identity, commit=commit)
            if data.get('input_use'):
                row['input_use'] = data['input_use']
        input_ref = descriptor.get('input_receipt')
        if input_ref:
            data = document(input_ref) or {}
            note = data.get(descriptor.get('input_field', 'input_use'))
            if note:
                row['input_use'] = note
                row.setdefault('evidence', []).append(input_ref)
        for data in [command, *(document(ref) for ref in descriptor.get('image_receipts', []))]:
            argv = data.get('argv', []) if isinstance(data, dict) else data or []
            for index, argument in enumerate(argv):
                if argument in ('--kernel-image', '-kernel') and index+1 < len(argv):
                    row['images'].append(dict(image=argv[index+1]))
                elif argument.startswith('KERNEL_IMAGE='):
                    row['images'].append(dict(image=argument.split('=', 1)[1]))
        row.setdefault('evidence', []).extend(descriptor.get('image_receipts', []))
        if descriptor.get('context'):
            row['evidence'].append(descriptor['context'])
        # Compact TEST timestamps describe execution, not publication commits.
        if re.fullmatch(r'\d{8}T\d{6}Z', row['timestamp']):
            from datetime import datetime, timezone
            row['timestamp'] = datetime.strptime(row['timestamp'], '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc).isoformat()
        yield row


def performance_evidence(root):
    """Retained timings are evidence, even without a normalized function check.

    Do not turn workload measurements into a fabricated test pass. A later
    real function-check receipt takes precedence over this undated fallback.
    """
    config = load(root/'experiments/measure/function-table/config.json') or {}
    artifacts = []
    has_timings = False
    for source in config.get('performance_evidence', []):
        path = root/source
        if path.is_file():
            artifacts.append(source)
            if path.suffix == '.csv':
                with path.open() as stream:
                    table = csv.DictReader(stream)
                    has_timings |= 'seconds' in (table.fieldnames or []) and next(table, None) is not None
    if has_timings:
        yield dict(nodeid='tools/aot/test_rung.py::test_native_aot_performance_baseline',
                   outcome='timings recorded; function-check receipt missing', order=-1,
                   receipt=artifacts[0], evidence=artifacts[1:], images=[], repository={},
                   scope='Historical AOT/native and scoped use-case results; see linked configurations and setup receipts',
                   first_failure='Function-check verdict, tested commits, run elapsed time and input freshness unrecorded in timing tables')


def committed_text(root, commit, path):
    """Read the published record, independent of later edits to that path."""
    result = subprocess.run(['git', 'show', commit+':'+path], cwd=root, capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else ''


def use_case_table(root, output):
    """Display committed performance records without inventing test verdicts."""
    cases = (load(root/'experiments/measure/function-table/config.json') or {}).get('use_cases', [])
    if not cases:
        return []
    lines = ['Use-case results below come from the named **record commits**, not a claim about the current checkout. '
             'Ratios are paired medians [minimum, maximum]; below 1 is faster for the numerator arm.', '',
             '| Use case | Configuration | Record commit | Result / spread | Limits | Records |',
             '|---|---|---|---|---|---|']
    for case in cases:
        commit, folder = case['commit'], case['directory']
        values, evidence = [], [folder+'/config.json', folder+'/analysis.md']
        for spec in case['records']:
            path = folder+'/'+spec['file']
            evidence.append(path)
            records = list(csv.DictReader(io.StringIO(committed_text(root, commit, path))))
            records = [record for record in records if all(
                record.get(key) in (value if isinstance(value, list) else [value])
                for key, value in spec.get('where', {}).items())]
            if spec.get('paired'):
                pair = spec['paired']
                indexed = {(row[pair['index']], row[pair['arm']]): float(row[pair['value']]) for row in records}
                ratios = [indexed[index, pair['selected']]/indexed[index, pair['original']]
                          for index in dict.fromkeys(row[pair['index']] for row in records)
                          if (index, pair['selected']) in indexed and (index, pair['original']) in indexed]
                if ratios:
                    values.append(f"{spec['label']}: {median(ratios):.6f} [{min(ratios):.6f}, {max(ratios):.6f}]"
                                  f"; faster {sum(value < 1 for value in ratios)}/{len(ratios)}")
            else:
                for record in records:
                    label = ' '.join(record[key] for key in spec['labels'])
                    columns = spec['columns']
                    values.append(f"{label}: {float(record[columns['median']]):.6f} "
                                  f"[{float(record[columns['min']]):.6f}, {float(record[columns['max']]):.6f}]"
                                  f"; n={record[columns['n']]}")
        evidence += [folder+'/'+path for path in case.get('evidence', [])]
        links = ' / '.join(reference(path, root, output) for path in dict.fromkeys(evidence))
        if case.get('raw'):
            links += ' / '+reference(case['raw'], root, output)
        cells = [case['label'], case['configuration'], commit,
                 '; '.join(values) or 'no committed receipt', case['limits']]
        lines.append('| '+' | '.join(cell(value, limit=1600 if index == 3 else 420)
                                      for index, value in enumerate(cells))+' | '+links+' |')
    return lines+['']


def legacy_receipts(root):
    # Only saved commands invoking documented checks qualify. Build statuses,
    # owner summaries and hand-written acceptance prose are not test verdicts.
    for folder in ('rung1-minimal', 'rung2-network', 'rung3-filesystems', 'rung4-isolation'):
        for command in (root/'results'/folder).glob('**/*-command.json'):
            status_path = command.with_name(command.name.replace('-command.json', '-status.json'))
            status = load(status_path)
            if not isinstance(status, dict) or 'returncode' not in status:
                continue
            for nodeid in legacy_nodes(load(command)):
                log = command.with_name(command.name.replace('-command.json', '.log'))
                failure = status.get('error', '')
                if status['returncode'] and not failure and log.exists():
                    with log.open(errors='replace') as stream:
                        for line in stream.read(131072).splitlines():
                            if re.search(r'^(E\s|FAILED\s)|(?:Error|Exception):', line):
                                failure = line.strip()
                                break
                yield dict(nodeid=nodeid, outcome='passed' if status['returncode'] == 0 else 'failed',
                           returncode=status['returncode'],
                           seconds=status.get('seconds'), raw=str(command.parent),
                           timestamp=status.get('timestamp', 'unrecorded'),
                           first_failure=failure, receipt=str(status_path),
                           command=str(command), order=status_path.stat().st_mtime,
                           input_use='unrecorded', repository={}, images=[])


def junit_rows(path):
    try:
        tree = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return
    suites = [tree] if tree.tag == 'testsuite' else tree.findall('.//testsuite')
    for suite in suites:
        for case in suite.findall('testcase'):
            node = case.get('classname', '').replace('.', '/')+'.py::'+case.get('name', '')
            properties = {entry.get('name'): entry.get('value')
                          for entry in [*suite.findall('properties/property'), *case.findall('properties/property')]}
            failures = [*case.findall('failure'), *case.findall('error')]
            yield dict(nodeid=node, outcome='failed' if failures else 'skipped' if case.find('skipped') is not None else 'passed',
                       seconds=case.get('time'), timestamp=suite.get('timestamp', 'unrecorded'),
                       first_failure=(failures[0].get('message') or failures[0].text or '') if failures else '',
                       repository=dict(commit=properties.get('repository_commit', 'unrecorded')),
                       images=[dict(image=properties.get('kernel_image', 'unrecorded'),
                                    kernel_commit=properties.get('kernel_commit', 'unrecorded'))],
                       input_use=properties.get('input_use', 'unrecorded'),
                       raw=str(path.parent), receipt=str(path), order=path.stat().st_mtime)


def junit_receipts(root):
    documented = {node for _, node in catalog(root)}
    paths = set()
    for pattern in ('*/*junit*.xml', '*/*/*junit*.xml', '*/*/*/*junit*.xml'):
        paths.update((root/'results').glob(pattern))
    for path in sorted(paths):
        yield from (row for row in junit_rows(path) if row['nodeid'] in documented)


def published_verified(root, rung, path):
    """The verified cell the configuration's own runs.csv publishes for an attempt.

    `None`: no row for this attempt; `''`: the row publishes no verified count.
    An image-path run loads every body through the trusted load and asks the
    verifier nothing, so the export's per-body label is not a verdict. Network
    on 2026-11-15 labelled 26,863 bodies verified with 0 refused, exactly its
    running count, and its own daily report says "verified not measured (image
    path)"; the same configuration's censuses of 11-13 and 11-18 refused 14,187
    and 19,330 bodies.
    """
    directory = root/'experiments/measure/rungs'/rung
    table = directory/'runs.csv'
    if not table.is_file():
        return None
    for ancestor in path.parents:
        if ancestor.parent != directory:
            continue
        with table.open() as stream:
            for row in csv.DictReader(stream):
                if row.get('run') == ancestor.name:
                    return row.get('verified', '')
        return None
    return None


def measurement_receipts(root):
    for path in (root/'experiments/measure').glob('**/result.json'):
        result, config = load(path), load(path.parent/'config.json')
        if not isinstance(result, dict) or not isinstance(config, dict) or 'definition_image' not in result:
            continue
        rung = config.get('measurement_rung', path.parent.parent.name)
        match = re.match(r'0?([1-6])(?:-|$)', rung)
        if not match:
            continue
        # Summary rows are produced by measure, never from export row totals.
        stage = path.parent/'stages/verification.csv'
        if not stage.exists():
            stage = path.parent.with_suffix('.csv')
        summary = {}
        if stage.exists():
            with stage.open() as stream:
                for row in csv.DictReader(stream):
                    if row.get('record') == 'summary' and not row.get('cause'):
                        summary[row['metric']] = row['value']
                    elif row.get('record') == 'function':
                        break
        if summary.get('verified', '') == '':
            # A compilation-only receipt cannot replace an actual verification
            # result. Its counts remain available in the measurement report.
            continue
        published = published_verified(root, rung, path)
        if published is not None and published.strip() == '':
            # The configuration's own row publishes no verified count for this
            # attempt, so the receipt's number is an export label, not a verdict.
            continue
        yield dict(result, nodeid='measure:verified:'+match[1], receipt=str(path),
                   seconds=result.get('step_seconds'), repository=result.get('repository', {}),
                   repository_role=result.get('repository_role',
                       'receipt checkout; image producer unestablished'),
                   images=result.get('images') or [dict(image=result['definition_image'])],
                   input_use=result.get('input_use', 'unrecorded'),
                   first_failure=result.get('error', ''), outcome=result.get('status', 'unrecorded'),
                   order=path.stat().st_mtime, summary=summary)


def read_receipts(root, *, importing=False):
    receipts = (list(legacy_receipts(root))+list(junit_receipts(root))+
                list(measurement_receipts(root))+list(performance_evidence(root)))
    configuration = load(root/'experiments/measure/function-table/config.json') or {}
    paths = [*(root/'results/function-checks').glob('*/*.json'),
             *(root/path for path in configuration.get('function_receipts', []))]
    for path in paths:
        data = load(path)
        if isinstance(data, dict) and data.get('producer') == 'pytest:function_check':
            receipts.append(dict(data, receipt=str(path), order=path.stat().st_mtime))
    for descriptor in sources(root):
        if descriptor.get('lifecycle') and descriptor.get('raw'):
            prefix = root/descriptor['raw']
            for row in receipts:
                raw = Path(row.get('raw', ''))
                if not raw.is_absolute():
                    raw = root/raw
                if raw.is_relative_to(prefix):
                    # The original wrapper result remains intact. Cancellation
                    # describes this input cohort, not the cause of every prior
                    # signal or the outcome of its individual attempts.
                    row.update(cohort=descriptor.get('cohort', ''),
                               scope='Historical attempt; not canonical acceptance',
                               cohort_lifecycle=descriptor['lifecycle'])
    receipts.extend(configured_receipts(root, importing=importing))
    return receipts


def cell(value, *, limit=420):
    return str(value if value not in (None, '') else 'unrecorded').replace('|', '\\|').replace('\n', ' ')[:limit]


def receipt_text(value):
    """Keep traceback text in CSV without trailing whitespace in quoted lines."""
    return '\n'.join(line.rstrip() for line in str(value if value is not None else '').splitlines())


def reference(path, root, output):
    if '::' in str(path):
        archive, member = str(path).split('::', 1)
        return reference(archive, root, output)+' (`'+member+'`)'
    path = Path(path)
    if not path.is_absolute():
        path = root/path
    return '['+path.name+']('+os.path.relpath(path, output.parent)+')'


def image_caption(row):
    images = row.get('images', [])
    commits = list(dict.fromkeys(image.get('kernel_commit', 'unrecorded') for image in images))
    names = list(dict.fromkeys(name for image in images
                              if (name := image.get('version') or image.get('image')) not in (None, '', 'unrecorded')))
    return ', '.join(commits or ['unrecorded'])+(' / '+', '.join(names) if names else '')


def measurement_rules(root, row):
    """Label historical measurements without treating a later read as a rebuild."""
    boundary = (load(root/'experiments/measure/function-table/config.json') or {}).get('rules_boundary', {})
    if not boundary:
        return 'rules unrecorded'
    # repository records the receipt/measurement checkout. Its ancestry cannot
    # establish the compiler rules used to prepare retained input images.
    # A receipt predating removal necessarily used old rules. A later receipt
    # alone says nothing about when its retained compiler inputs were built.
    from datetime import datetime
    try:
        if datetime.fromisoformat(row['timestamp']) < datetime.fromisoformat(boundary['utc']):
            return 'old rules, not comparable'
    except (KeyError, ValueError, TypeError):
        pass
    return 'rules unrecorded'


def render(root, output, receipts):
    rows = catalog(root)
    rows += [(f'Rung {level} verified share', f'measure:verified:{level}') for level in range(1, 5)]
    rows += [(row['label'], row['nodeid']) for row in sources(root) if row.get('label')]
    configuration = load(root/'experiments/measure/function-table/config.json') or {}
    row_scopes = configuration.get('row_scopes', {})
    result_scopes = configuration.get('row_result_scopes', {})
    latest = {}
    for row in receipts:
        key = row['nodeid']
        # Receipt timestamps order attempts; filesystem time is only a legacy
        # selection fallback and is never printed as execution time.
        stamp = row.get('timestamp', '')
        try:
            from datetime import datetime
            timestamp = datetime.fromisoformat(stamp.replace('Z', '+00:00')).timestamp()
            dated = True
        except (ValueError, TypeError):
            timestamp = row.get('order', 0)
            dated = False
        # Copying an undated historical status is not a later execution.
        order = (row.get('canonical', False), dated, timestamp, row.get('order', 0))
        if key not in latest or order > latest[key][0]:
            latest[key] = (order, row)
    lines = ['# Function results (generated)', '',
             'Generated by `python3 -m tools.eval function-table`; do not edit verdicts. '
             'Accepted cohorts and explicit cancellation metadata are selected by the receipt references in '
             '`experiments/measure/function-table/config.json`; other rows use the latest dated receipt. '
             'Retained inputs do not establish a fresh rebuild or current-main acceptance. '
             'Missing metadata is unrecorded. Skips and interruptions are not passes. '
             'A/B and verified shares are independent; placement is not an every-body call witness.', '']
    lines += use_case_table(root, output)
    lines += [
             '| Function | Result | Cohort / scope | Kernel commit / image | Repository commit / role | UTC / seconds | Inputs | First failure | Raw receipt |',
             '|---|---|---|---|---|---|---|---|---|']
    for label, nodeid in rows:
        if nodeid not in latest:
            scope = configuration.get('missing_receipt_scopes', {}).get(nodeid, row_scopes.get(nodeid))
            lines.append('| '+label+' | no receipt | '+cell(scope)+' | — | — | — | — | — | — |'
                         if scope else '| '+label+' | no receipt | — | — | — | — | — | — | — |')
            continue
        row = latest[nodeid][1]
        outcome = row.get('outcome', 'unrecorded')
        extent = row.get('result_scope') or result_scopes.get(nodeid, {})
        if extent and outcome in ('passed', 'failed', 'skipped', 'interrupted'):
            outcome = extent['check']+' '+outcome
            if extent.get('limit'):
                outcome += '; '+extent['limit']
        summary = row.get('summary', {})
        if nodeid.startswith('measure:'):
            outcome = (str(summary.get('verified', 'unknown'))+'/'+str(summary.get('definitions', 'unknown'))+
                       '; '+measurement_rules(root, row))
        repository = row.get('repository', {})
        commit = repository.get('commit', 'unrecorded')
        if repository.get('drafts'):
            commit += ' + drafts (receipt)'
        end = row.get('repository_end', {}).get('commit')
        if end and end != commit.split(' ')[0]:
            commit += ' → '+end
        if row.get('repository_role'):
            commit += ' ('+row['repository_role']+')'
        failure = row.get('first_failure', '')
        if not failure:
            failure = '—' if row.get('outcome') == 'passed' or row.get('lifecycle') else 'unrecorded'
        evidence = reference(row['receipt'], root, output)
        if row.get('raw'):
            evidence += ' / '+reference(row['raw'], root, output)
        for path in dict.fromkeys(row.get('evidence', [])):
            evidence += ' / '+reference(path, root, output)
        scope = '; '.join(dict.fromkeys(value for value in
                         (row.get('cohort', ''), row.get('scope', ''), row_scopes.get(nodeid, '')) if value))
        timing = cell(row.get('timestamp'))+' / '+cell(row.get('seconds'))
        values = [label, outcome, scope, image_caption(row), commit, timing,
                  row.get('input_use', 'unrecorded'), failure]
        lines.append('| '+' | '.join(cell(value) for value in values)+' | '+evidence+' |')
    return '\n'.join(lines)+'\n'


def refresh(root=ROOT, output=None, *, importing=False):
    """Write the table to the build folder by default. The committed
    docs/function-status.md changes only when a receipt run names it."""
    root = Path(root)
    output = Path(output) if output else root/'.build/function-status.md'
    lock = root/'.build/function-table.lock'
    lock.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(lock):
        text = render(root, output, read_receipts(root, importing=importing))
        if not output.exists() or output.read_text() != text:
            _atomic_path, _atomic_text = output, text
            _atomic_path = Path(_atomic_path)
            _atomic_path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w', dir=_atomic_path.parent, delete=False) as _atomic_stream:
                _atomic_stream.write(_atomic_text)
            os.replace(_atomic_stream.name, _atomic_path)


def refresh_after_receipt(root=ROOT):
    # Reporting must never turn a compiler, guest or test result into a refusal.
    try:
        refresh(root)
    except Exception as error:
        print('function-table reporting: '+str(error), file=sys.stderr)


def measurement_identity():
    state = ACTIVE.get()
    if state is None:
        return {}
    # No repository_role here: a receipt names the checkout it was written in, and
    # only its own command or job record could show the run happened there. The
    # table's default says that; asserting "runner" here made every new receipt
    # claim more than it proves.
    return dict(repository=state.get('repository', {}),
                images=[event for event in state['observations'] if event['kind'] == 'guest'],
                stage_use='+'.join(sorted({event['input_use'] for event in state['observations']
                                          if 'input_use' in event})) or 'unrecorded')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'.build/function-status.md',
                        help='the committed docs/function-status.md changes only when named here')
    parser.add_argument('--extract', type=Path, help='retain the receipt inventory as the usual paginated CSV')
    parser.add_argument('--watch', action='store_true', help='refresh as retained receipts change; never runs tests')
    args = parser.parse_args(argv)
    while True:
        refresh(ROOT, args.output, importing=True)
        if args.extract:
            from tools.aot.link import write_tiers
            records = []
            for row in read_receipts(ROOT):
                records.append(dict(nodeid=row['nodeid'], outcome=row.get('outcome', 'unrecorded'),
                                    repository_commit=row.get('repository', {}).get('commit', 'unrecorded'),
                                    repository_role=row.get('repository_role', 'unrecorded'),
                                    kernel=image_caption(row), timestamp=row.get('timestamp', 'unrecorded'),
                                    seconds=row.get('seconds'), input_use=row.get('input_use', 'unrecorded'),
                                    cohort=row.get('cohort', ''), scope=row.get('scope', ''),
                                    lifecycle=json.dumps(row.get('lifecycle', {})),
                                    cohort_lifecycle=json.dumps(row.get('cohort_lifecycle', {})),
                                    executed_nodeid=row.get('executed_nodeid', row['nodeid']),
                                    raw_returncode=row.get('returncode', ''),
                                    first_failure=receipt_text(row.get('first_failure', '')), raw=row.get('raw', ''),
                                    receipt=row['receipt']))
            args.extract.parent.mkdir(parents=True, exist_ok=True)
            write_tiers(args.extract, records)
        if not args.watch:
            return 0
        time.sleep(10)
