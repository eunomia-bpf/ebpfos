"""Render function-check receipts and the existing six-number measurements."""
import argparse
import ast
from contextvars import ContextVar
import csv
import fcntl
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
ACTIVE = ContextVar('function_receipt', default=None)


def load(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def atomic(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(text)
    temporary.replace(path)


def git_state(root):
    def git(*args):
        result = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True)
        return result.stdout.strip() if result.returncode == 0 else 'unrecorded'
    return dict(commit=git('rev-parse', 'HEAD'),
                drafts=git('diff', '--name-only', '--no-renames', '--ignore-submodules', 'HEAD'))


def observe(kind, **fields):
    """Record an already chosen operation; never change its decision or outcome."""
    event = dict(kind=kind, **fields)
    active = ACTIVE.get()
    if active is not None:
        active['observations'].append(event)
    elif os.environ.get('EBPFOS_FUNCTION_EVENTS'):
        # Production commands use subprocesses; retain their actual guest
        # observations in TEST's same receipt rather than losing the context.
        try:
            with Path(os.environ['EBPFOS_FUNCTION_EVENTS']).open('a') as stream:
                fcntl.flock(stream, fcntl.LOCK_EX)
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
                for level in range(1, 7):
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


def legacy_receipts(root):
    # Only saved commands invoking documented checks qualify. Build statuses,
    # owner summaries and hand-written acceptance prose are not test verdicts.
    for folder in ('rung1-minimal', 'rung2-network', 'rung3-filesystems', 'rung4-isolation', 'rung5-bpf', 'rung6-full'):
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
                           seconds=status.get('seconds'), raw=str(command.parent),
                           timestamp=status.get('timestamp', 'unrecorded'),
                           first_failure=failure, receipt=str(status_path),
                           command=str(command), order=status_path.stat().st_mtime,
                           input_use='unrecorded', repository={}, images=[])


def junit_receipts(root):
    documented = {node for _, node in catalog(root)}
    paths = set()
    for pattern in ('*/*junit*.xml', '*/*/*junit*.xml', '*/*/*/*junit*.xml'):
        paths.update((root/'results').glob(pattern))
    for path in sorted(paths):
        try:
            tree = ET.parse(path).getroot()
        except (OSError, ET.ParseError):
            continue
        suites = [tree] if tree.tag == 'testsuite' else tree.findall('.//testsuite')
        for suite in suites:
            for case in suite.findall('testcase'):
                node = case.get('classname', '').replace('.', '/')+'.py::'+case.get('name', '')
                if node not in documented:
                    continue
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
        yield dict(result, nodeid='measure:verified:'+match[1], receipt=str(path),
                   seconds=result.get('step_seconds'), repository=result.get('repository', {}),
                   images=result.get('images') or [dict(image=result['definition_image'])],
                   input_use=result.get('input_use', 'unrecorded'),
                   first_failure=result.get('error', ''), outcome=result.get('status', 'unrecorded'),
                   order=path.stat().st_mtime, summary=summary)


def read_receipts(root):
    receipts = list(legacy_receipts(root))+list(junit_receipts(root))+list(measurement_receipts(root))
    for path in (root/'results/function-checks').glob('*/*.json'):
        data = load(path)
        if isinstance(data, dict) and data.get('producer') == 'pytest:function_check':
            receipts.append(dict(data, receipt=str(path), order=path.stat().st_mtime))
    return receipts


def cell(value):
    return str(value if value not in (None, '') else 'unrecorded').replace('|', '\\|').replace('\n', ' ')[:420]


def reference(path, root, output):
    path = Path(path)
    if not path.is_absolute():
        path = root/path
    return '['+path.name+']('+os.path.relpath(path, output.parent)+')'


def image_caption(row):
    images = row.get('images', [])
    commits = list(dict.fromkeys(image.get('kernel_commit', 'unrecorded') for image in images))
    names = list(dict.fromkeys((image.get('version') or image.get('image', 'unrecorded')) for image in images))
    return ', '.join(commits or ['unrecorded'])+(' / '+', '.join(names) if names else '')


def render(root, output, receipts):
    rows = catalog(root)
    rows += [(f'Rung {level} verified share', f'measure:verified:{level}') for level in range(1, 7)]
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
        order = (dated, timestamp, row.get('order', 0))
        if key not in latest or order > latest[key][0]:
            latest[key] = (order, row)
    lines = ['# Function results (generated)', '',
             'Generated by `python3 -m tools.eval function-table`; do not edit verdicts. '
             'Latest dated receipt per documented check; undated legacy receipts are a fallback. '
             'Retained inputs do not establish a fresh rebuild or current-main acceptance. '
             'Missing metadata is unrecorded. Skips and interruptions are not passes. '
             'A/B and verified shares are independent; placement is not an every-body call witness.', '',
             '| Function | Result | Kernel commit / image | Repository commit tested | UTC / seconds | Inputs | First failure | Raw receipt |',
             '|---|---|---|---|---|---|---|---|']
    for label, nodeid in rows:
        if nodeid not in latest:
            lines.append('| '+label+' | no receipt | — | — | — | — | — | — |')
            continue
        row = latest[nodeid][1]
        outcome = row.get('outcome', 'unrecorded')
        summary = row.get('summary', {})
        if nodeid.startswith('measure:'):
            outcome += '; '+str(summary.get('verified') or 'unknown')+'/'+str(summary.get('definitions') or 'unknown')
        repository = row.get('repository', {})
        commit = repository.get('commit', 'unrecorded')
        if repository.get('drafts'):
            commit += ' + drafts (receipt)'
        end = row.get('repository_end', {}).get('commit')
        if end and end != commit.split(' ')[0]:
            commit += ' → '+end
        failure = row.get('first_failure', '')
        if not failure:
            failure = '—' if outcome.startswith('passed') else 'unrecorded'
        evidence = reference(row['receipt'], root, output)
        if row.get('raw'):
            evidence += ' / '+reference(row['raw'], root, output)
        values = [label, outcome, image_caption(row), commit,
                  str(row.get('timestamp', 'unrecorded'))+' / '+str(row.get('seconds', 'unrecorded')),
                  row.get('input_use', 'unrecorded'), failure]
        lines.append('| '+' | '.join(cell(value) for value in values)+' | '+evidence+' |')
    return '\n'.join(lines)+'\n'


def refresh(root=ROOT, output=None):
    root = Path(root)
    output = Path(output) if output else root/'docs/function-status.md'
    lock = root/'.build/function-table.lock'
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        text = render(root, output, read_receipts(root))
        if not output.exists() or output.read_text() != text:
            atomic(output, text)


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
    return dict(repository=state.get('repository', {}),
                images=[event for event in state['observations'] if event['kind'] == 'guest'],
                input_use='+'.join(sorted({event['input_use'] for event in state['observations']
                                          if 'input_use' in event})) or 'unrecorded')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'docs/function-status.md')
    parser.add_argument('--extract', type=Path, help='retain the receipt inventory as the usual paginated CSV')
    parser.add_argument('--watch', action='store_true', help='refresh as retained receipts change; never runs tests')
    args = parser.parse_args(argv)
    while True:
        refresh(ROOT, args.output)
        if args.extract:
            from tools.aot.link import write_tiers
            records = []
            for row in read_receipts(ROOT):
                records.append(dict(nodeid=row['nodeid'], outcome=row.get('outcome', 'unrecorded'),
                                    repository_commit=row.get('repository', {}).get('commit', 'unrecorded'),
                                    kernel=image_caption(row), timestamp=row.get('timestamp', 'unrecorded'),
                                    seconds=row.get('seconds'), input_use=row.get('input_use', 'unrecorded'),
                                    first_failure=row.get('first_failure', ''), raw=row.get('raw', ''),
                                    receipt=row['receipt']))
            args.extract.parent.mkdir(parents=True, exist_ok=True)
            write_tiers(args.extract, records)
        if not args.watch:
            return 0
        time.sleep(10)
