"""Inventory compiler diagnostics against a retained whole-image checkpoint.

This is a source audit, not a compilation or admission gate. Matching a source
literal to a first diagnostic reports observations, not all latent failures:
an earlier stop can mask a later one, and several sites can share a literal.
"""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re


CPP_STOP = re.compile(
    r'\breport_fatal_error\s*\(|\bemitError\s*\(|\bthrow\s+|'
    r'\b(?:abort|exit)\s*\(|\breturn\s+[1-9][0-9]*\s*;|'
    r'\b(?:fail|refuse|reject)\s*\(')
CPP_DECLINE = re.compile(
    r'\breturn\s+(?:false|nullptr|std::nullopt|createStringError\b|'
    r'make_error\b)|\b(?:reason|error|status)\s*=\s*"')
PY_STOP = re.compile(r'\braise\s+|\b(?:sys\.exit|parser\.error)\s*\(|'
                     r'\breturn\s+[1-9][0-9]*\b')


def write_csv(path, fields, rows):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def sources(root):
    for path in sorted(root.rglob('*')):
        if path.suffix not in {'.cpp', '.h', '.py'}:
            continue
        if any(part in {'tests', '__pycache__', '.saved_commands'}
               or part.startswith('test') or 'fixture' in part
               for part in path.relative_to(root).parts):
            continue
        yield path


def role(path):
    name = path.name
    if ('audit' in name or 'preflight' in name or name in {
            'refusal_inventory.py', 'refusal_replay.cpp'}):
        return ('diagnostic', 'No function gate; validate report inputs and I/O.')
    if path.parts[0] in {'effects', 'migrate'} or name in {
            'link.cpp', 'link_units.cpp', 'semantics.cpp', 'import_abi.h',
            'unit_types.h', 'native_import_plan.h'}:
        return ('link_or_source_contract',
                'Retain source ABI/layout/effects before input merging or rewriting; '
                'a later verifier sees only the resulting program.')
    if path.suffix == '.py':
        return ('orchestration',
                'Compiler invocation, option/input/report validation; '
                'inspect the cited condition for any function-selection policy.')
    return ('lowering',
            'Transformation eligibility or emission failure. Preserve the original '
            'operation when declining; P owns the whole-function native path.')


def inventory(root, failures):
    """Include declining transformations, not just process-fatal diagnostics.

    A return-false candidate is deliberately not called a process refusal:
    many passes leave the original instruction for a later pass or backend.
    """
    for source in sources(root):
        relative = source.relative_to(root)
        category, disposition = role(relative)
        for number, code in enumerate(source.read_text().splitlines(), 1):
            if code.lstrip().startswith(('//', '# ', '/*', '*')):
                continue
            stop = PY_STOP.search(code) if source.suffix == '.py' else CPP_STOP.search(code)
            decline = source.suffix != '.py' and CPP_DECLINE.search(code)
            if not stop and not decline:
                continue
            literals = [json.loads('"'+s+'"') for s in
                        re.findall(r'"((?:[^"\\]|\\.)*)"', code)
                        if len(s) >= 16 and not re.search(r'\\(?!["\\/bfnrtu])', s)]
            observations = sum(count for text, count in failures.items()
                               if any(literal in text for literal in literals))
            yield dict(file=str(relative), line=number,
                       syntax='stop' if stop else 'decline_or_status',
                       role=category, observed_matching_first_stops=observations,
                       latent_blocks='not_measured',
                       disposition=disposition, condition=code.strip())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path,
                        default=Path(__file__).resolve().parents[2])
    parser.add_argument('--checkpoint', type=Path, required=True)
    parser.add_argument('--frozen', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--original-count', type=int, default=20965)
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    with gzip.open(args.checkpoint, 'rt') as stream:
        rows = [json.loads(line) for line in stream]
    failures = Counter(row.get('compiler_message') or row.get('compiler_diagnostic') or ''
                       for row in rows if not row['compiled'])
    sites = list(inventory(args.source_root, failures))
    # Keep each extract below the repository's 1 MB evidence limit.
    fields = list(sites[0])
    part, batch, size = 0, [], 0
    for site in sites:
        extent = len(json.dumps(site).encode())
        if size + extent > 800000 and batch:
            write_csv(args.out/f'sites-{part:02}.csv', fields, batch)
            part, batch, size = part+1, [], 0
        batch.append(site)
        size += extent
    if batch:
        write_csv(args.out/f'sites-{part:02}.csv', fields, batch)
    causes = {}
    for row in rows:
        if row['compiled']:
            continue
        key = row.get('compiler_cause') or row['compiler_message']
        counts = causes.setdefault(key, Counter())
        counts['originals' if row['id'] < args.original_count else 'helpers'] += 1
    ranked = [dict(rank=i+1, cause=cause, originals=counts['originals'],
                   helpers=counts['helpers'], total=sum(counts.values()))
              for i, (cause, counts) in enumerate(sorted(
                  causes.items(), key=lambda entry: (-sum(entry[1].values()), entry[0])))]
    write_csv(args.out/'compiler-failures.csv',
              ['rank', 'cause', 'originals', 'helpers', 'total'], ranked)
    compiled = {row['function']: row['compiled'] for row in rows}
    frozen = json.loads(args.frozen.read_text())
    counts = [dict(cohort=label, names=len(names),
                   present=sum(name in compiled for name in names),
                   compiled=sum(compiled.get(name, False) for name in names))
              for label, names in frozen.items()]
    write_csv(args.out/'baseline-frozen.csv', list(counts[0]), counts)
    summary = dict(units=len(rows), originals=sum(row['id'] < args.original_count for row in rows),
                   compiled=sum(row['compiled'] for row in rows), source_sites=len(sites),
                   first_stop_counts_are_not_latent_counts=True, KVM_runs=0)
    (args.out/'inventory.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))
    return 0
