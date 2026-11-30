# SPDX-License-Identifier: GPL-2.0-only
"""List source-layout references and experiment materials without running experiments."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
INTERNAL = (r'\b([Cc][Oo][Dd][Ee][Xx]|[Cc]laude|[Oo]pen[Cc]ode|[Aa]nthropic|'
            r'[Cc]hat[Gg][Pp][Tt]|[Ss]onnet|[Oo]pus|[Qq]wen|[Dd]eep[Ss]eek|'
            r'[Gg][Pp][Tt]-[0-9][^ /]*|DEFECT|USECASE|AOTLINK|AOTJIT)\b|'
            r'ebpfos-lanes|\.agent-state|agent-loop|lane-keeper|'
            r'\b([Gg]emini|[Kk]imi|[Gg]rok|[Gg][Ll][Mm]|MiniMax|[Mm]inimax|'
            r'[Oo]pen[Aa][Ii]|OPENAI|[Mm]oonshot)\b|'
            r'AGENTS\.md|CLAUDE\.md|\.codex/|\.claude/|\.opencode/|\.agents/|'
            r'docs/(user-instruction|coordination-archive|coordinator-todo|questions-for-author)\.md|'
            r'\bcoordination\.md\b')
CODE = {'.py', '.sh', '.mk', '.c', '.h', '.cpp', '.cmake'}
REFERENCE = re.compile(r'experiments/[A-Za-z0-9_./-]+\.(?:py|sh|mk|c|h|cpp)\b')
MODULE = re.compile(r'experiments(?:\.[A-Za-z0-9_-]+)+')


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def scope(path):
    if path.startswith(('archive/', 'docs/history/')):
        return 'history'
    if path.startswith(('docs/paper', 'docs/design', 'formal/design')):
        return 'frozen_document'
    return 'active'


def write(out, name, fields, rows):
    with (out/name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(name, len(rows), flush=True)



def configuration_metadata(raw):
    try:
        pending = [json.loads(raw)]
    except ValueError as error:
        return type(error).__name__, ''
    review = set()
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            for key, child in item.items():
                if key.lower().replace('-', '_') in {'env', 'environment', 'api_key', 'apikey', 'authorization', 'password', 'access_token', 'refresh_token', 'secret', 'credentials'}:
                    review.add(key)
                pending.append(child)
        elif isinstance(item, list):
            pending.extend(item)
    return 'JSON_OK', ';'.join(sorted(review))


def historical_configurations(studies):
    if not studies:
        return []
    specs = [':(glob)'+study+'/config*.json*' for study in sorted(studies)]
    history = git('-c', 'core.quotepath=false', 'log', '--format=@@%H', '--name-only', '--diff-filter=D', '--', *specs).decode().splitlines()
    rows, seen, revision = [], set(), None
    for line in history:
        if line.startswith('@@'):
            revision = line[2:]+'^'
        elif line and revision and str(Path(line).parent) in studies and line not in seen and not (ROOT/line).exists():
            seen.add(line)
            result = subprocess.run(['git', 'show', revision+':'+line], cwd=ROOT, capture_output=True)
            status, review_fields = 'GIT_INPUT_MISSING', ''
            if result.returncode == 0:
                try:
                    raw = gzip.decompress(result.stdout) if line.endswith('.gz') else result.stdout
                    status, review_fields = configuration_metadata(raw)
                except OSError as error:
                    status = type(error).__name__
            rows.append(dict(study=str(Path(line).parent), source='git:'+revision+':'+line,
                             source_bytes=len(result.stdout), status=status, review_fields=review_fields))
    return rows


def configuration_candidates(study, text):
    references = re.findall(r'(?:/workspaces/(?:store|repository/results)/|results/)[^\s`<>()\[\],;]+', text)
    references += re.findall(r'`([^`\s]*config[^`\s]*\.json(?:\.gz)?)`', text)
    references += re.findall(r'\]\(([^)\s]*config[^)\s]*\.json(?:\.gz)?)\)', text)
    sources = set()
    for reference in references:
        reference = reference.rstrip(".,;'")
        if any(c in reference for c in '*{}'):
            continue
        path = Path(reference)
        if not path.is_absolute():
            path = ROOT/path if reference.startswith(('results/', 'experiments/')) else ROOT/study/path
        if path.is_dir():
            sources.update(p.resolve() for p in (path/'config.json', path/'config.json.gz') if p.is_file())
        elif 'config' in path.name.lower() and path.name.endswith(('.json', '.json.gz')) and path.is_file():
            sources.add(path.resolve())
    rows = []
    for path in sorted(sources):
        try:
            raw = gzip.decompress(path.read_bytes()) if path.name.endswith('.gz') else path.read_bytes()
            status, review_fields = configuration_metadata(raw)
        except OSError as error:
            status, review_fields = type(error).__name__, ''
        rows.append(dict(study=study, source=str(path), source_bytes=path.stat().st_size,
                         status=status, review_fields=review_fields))
    return rows



def retain_queue_records(out, paths, matches):
    from tools.eval.whole_image.owned_rows import commit_selected
    fields = ['path', 'raw_store', 'kind', 'bytes', 'job', 'returncode']
    known = set(paths)
    dirty = set(git('diff', '--name-only').decode().splitlines()) | set(git('diff', '--cached', '--name-only').decode().splitlines())
    names = set(matches) | {p for p in paths if any(k in Path(p).name for k in ('queue', 'request', 'receipt'))}
    store = out/'queue-records'
    groups, moved, skipped, exclude = {}, [], [], []
    manifest = ROOT/'archive/history/queue-record-locations-2026-11-30.csv.gz'
    previous = list(csv.DictReader(gzip.open(manifest, 'rt'))) if manifest.exists() else []
    if str(manifest.relative_to(ROOT)) in dirty:
        raise RuntimeError('queue record index has an existing edit')
    for name in sorted(names):
        source = ROOT/name
        if not name.startswith('experiments/') or not name.endswith('.json') or source.is_symlink():
            continue
        if name in dirty:
            skipped.append(name)
            continue
        raw = source.read_bytes()
        try:
            value = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(value, dict):
            continue
        kind = 'request' if {'command', 'cwd', 'group', 'lane'} <= value.keys() else 'receipt' if {'ended', 'job', 'lane', 'returncode'} <= value.keys() else None
        if not kind:
            continue
        study = next((str(p) for p in Path(name).parents if str(p/'analysis.md') in known), str(Path(name).parent))
        pointer = Path(study)/'raw-queue-records.csv'
        target = store/name
        if str(pointer) in dirty or target.exists() or git('show', 'HEAD:'+name) != raw:
            skipped.append(name)
            continue
        if (ROOT/pointer).exists() and list(csv.DictReader((ROOT/pointer).open()).fieldnames) != fields:
            skipped.append(name)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        source.rename(target)
        source.symlink_to(target)
        assert source.read_bytes() == raw
        row = dict(path=name, raw_store=str(target), kind=kind, bytes=len(raw), job=value.get('job', ''), returncode=value.get('returncode', ''))
        moved.append(row)
        groups.setdefault(str(pointer), []).append(row)
        exclude.append('/'+''.join('\\'+c if c in '\\*?[] ' else c for c in name))
    with (ROOT/'.git/info/exclude').open('a') as stream:
        stream.write('\n# Retained raw orchestration record aliases.\n'+'\n'.join(exclude)+'\n')
    for name, rows in groups.items():
        target = ROOT/name
        old = list(csv.DictReader(target.open())) if target.exists() else []
        with target.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
            writer.writeheader()
            writer.writerows(old+rows)
    if moved:
        with gzip.open(manifest, 'wt', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
            writer.writeheader()
            writer.writerows(previous+moved)
        commit = commit_selected(ROOT, [str(manifest.relative_to(ROOT)), *groups], {}, 'ORG: retain orchestration records with study raw-store indexes', removed_paths=[r['path'] for r in moved])
        print('COMMIT', commit, flush=True)
    write(out, 'retained-queue-records.csv', fields, moved)
    print('RETAINED_BYTES', sum(r['bytes'] for r in moved), 'STUDY_INDEXES', len(groups), 'SKIPPED_EXISTING_EDITS_OR_TARGETS', len(skipped), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--retain-queue-records', action='store_true',
                        help='retain queue-only metadata outside the published tree with local aliases')
    parser.add_argument('--history-configs', action='store_true',
                        help='also locate deleted configuration snapshots in main history')
    options = parser.parse_args()
    out = options.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    paths = git('ls-files', '-z').decode().split('\0')[:-1]
    known = set(paths)
    result = subprocess.run(['git', 'grep', '-I', '-l', '-z', '-E', INTERNAL],
                            cwd=ROOT, capture_output=True)
    if result.returncode not in (0, 1):
        raise RuntimeError('git grep exit '+str(result.returncode))
    matches = result.stdout.decode().split('\0')[:-1]
    if options.retain_queue_records:
        retain_queue_records(out, paths, matches)
        return
    write(out, 'internal-references.csv', ['path', 'scope'],
          [dict(path=p, scope=scope(p)) for p in sorted(matches)])
    subjects = git('log', '--format=%h %s').decode()
    with gzip.open(out/'commit-subjects.txt.gz', 'wt') as stream:
        stream.write(subjects)
    catalog = list(csv.DictReader((ROOT/'archive/history/experiments-catalog-2026-10-24.csv').open()))
    referenced = {r['study'] for r in catalog if r['kept_referenced'] not in ('', '0')}
    code = [p for p in paths if scope(p) == 'active' and
            (Path(p).suffix in CODE or Path(p).name == 'Makefile')]
    def calls(p):
        text = (ROOT/p).read_text(errors='replace')
        targets = set(REFERENCE.findall(text))
        targets.update(m.replace('.', '/')+'.py' for m in MODULE.findall(text))
        return [dict(caller=p, target=t, target_kind=('script' if Path(t).suffix in ('.py', '.sh', '.mk') else 'source_input'), catalog_kept_referenced=int(
                    any(t.startswith(d+'/') for d in referenced)))
                for t in sorted(targets & known) if Path(p).parent != Path(t).parent]
    with ThreadPoolExecutor(max_workers=len(os.sched_getaffinity(0))) as pool:
        edges = sorted((r for batch in pool.map(calls, code) for r in batch),
                       key=lambda r: (r['target'], r['caller']))
    write(out, 'experiment-callers.csv', ['caller', 'target', 'target_kind', 'catalog_kept_referenced'], edges)
    by_directory = {}
    for p in paths:
        if not p.startswith('experiments/'):
            continue
        for parent in Path(p).parents:
            name = parent.as_posix()
            if name == 'experiments':
                break
            by_directory.setdefault(name, []).append(p)
    studies = {str(Path(p).parent) for p in paths if p.startswith('experiments/') and
               (Path(p).name == 'analysis.md' or Path(p).name in
                ('run.py', 'prepare.py', 'runner.py', 'Makefile')) and not (ROOT/p).is_symlink()}
    studies.update(r['study'] for r in catalog if r['study'] in by_directory)
    def materials(study):
        members = by_directory[study]
        direct = [p for p in members if str(Path(p).parent) == study]
        configs = [p for p in direct if 'config' in Path(p).name.lower() and
                   (Path(p).suffix in ('.json', '.yaml', '.yml', '.toml', '.config', '.csv', '.tsv') or p.endswith(('.json.gz', '.csv.gz', '.tsv.gz')))]
        analyses = [p for p in direct if Path(p).name == 'analysis.md']
        data = [p for p in members if p.endswith(('.csv', '.csv.gz', '.tsv', '.tsv.gz', '.jsonl', '.jsonl.gz')) or
                (p.endswith(('.json', '.json.gz')) and any(n in Path(p).name for n in
                 ('result', 'summary', 'receipt')))]
        pointers = []
        candidates = []
        for p in analyses:
            text = (ROOT/p).read_text(errors='replace')
            if not configs:
                candidates.extend(configuration_candidates(study, text))
            if re.search(r'results/|/workspaces/store/|/srv/archive/|\braw/', text):
                pointers.append(p)
        missing = [part for part, present in [('config', configs),
                   ('data_or_pointer', data or pointers), ('analysis', analyses)] if not present]
        return dict(study=study, config=';'.join(configs), data_files=len(data),
                    raw_pointer=';'.join(pointers), analysis=';'.join(analyses),
                    missing=';'.join(missing)), candidates
    with ThreadPoolExecutor(max_workers=len(os.sched_getaffinity(0))) as pool:
        materials_and_candidates = list(pool.map(materials, sorted(studies)))
    rows = [row for row, _ in materials_and_candidates]
    candidates = [row for _, group in materials_and_candidates for row in group]
    if options.history_configs:
        candidates.extend(historical_configurations({r['study'] for r in rows if 'config' in r['missing'].split(';')}))
    write(out, 'configuration-candidates.csv',
          ['study', 'source', 'source_bytes', 'status', 'review_fields'], candidates)
    write(out, 'experiment-materials.csv',
          ['study', 'config', 'data_files', 'raw_pointer', 'analysis', 'missing'], rows)
    write(out, 'summary.csv', ['item', 'count'], [
        dict(item='tracked_paths', count=len(paths)),
        dict(item='internal_reference_paths', count=len(matches)),
        dict(item='literal_code_references', count=len(edges)),
        dict(item='referenced_experiment_code_paths', count=len({r['target'] for r in edges})),
        dict(item='referenced_experiment_scripts', count=len({r['target'] for r in edges if r['target_kind'] == 'script'})),
        dict(item='studies', count=len(rows)),
        dict(item='studies_missing_parts', count=sum(bool(r['missing']) for r in rows))])
    print('REVISION', git('rev-parse', 'HEAD').decode().strip(), flush=True)


if __name__ == '__main__':
    main()
