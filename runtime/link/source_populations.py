"""Read nominal private C record populations from configured kernel recipes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import subprocess
import time

from runtime.native.native_build import compiler_command, recipe_commands
from runtime.link.link_units import transactions, units


def user_units(record, inventory, source_root, canonical_root):
    """Join complete C declaration identities, including users folded by LLVM."""
    prepared = units(inventory)
    by_declaration = {}
    for row in prepared:
        key = (str(Path(row['file']).resolve()), row['line'], row['source_name'])
        by_declaration.setdefault(key, []).append(row)
    selected, failures = [], []
    for user in record['users']:
        path = Path(user['file']).resolve()
        if path.is_relative_to(source_root):
            path = canonical_root/path.relative_to(source_root)
        matches = by_declaration.get((str(path), user['line'], user['name']), [])
        if len(matches) != 1:
            failures.append(dict(user=user, reason='missing_source_user' if not matches
                                 else 'ambiguous_source_user'))
        else:
            selected.append(matches[0]['function'])
    plan, = transactions(prepared, [selected])
    return dict(source_users=len(record['users']), matched_users=len(selected),
                source_user_failures=failures, transaction=plan,
                source_users_closed=not failures and plan['status'] == 'prepared',
                scope='source users and entry reservations only; no layout epoch or execution-context admission')


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['base', 'source', 'archive', 'plugin', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--fallback-source', type=Path)
    parser.add_argument('--members-file', type=Path,
                        help='scan only these archive member paths, one per line')
    parser.add_argument('--inventory', type=Path,
                        help='optional final-image source-unit inventory for user closure')
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args(arguments)
    if args.workers < 1:
        parser.error('positive worker count required')
    base, source, out = args.base.resolve(), args.source.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('less than 6 GB available before source census')
    (out/'memory-start.txt').write_text(memory)
    members = subprocess.check_output(['llvm-ar-18', 't', str(args.archive.resolve())], text=True).splitlines()
    if args.members_file:
        selected_members = set(args.members_file.read_text().splitlines())
        unknown = selected_members-set(members)
        if unknown:
            raise ValueError('requested members absent from archive: '+str(sorted(unknown)))
        members = [member for member in members if member in selected_members]
    jobs, skipped, seen = [], [], set()
    canonical = (base/'source').resolve()
    for member in members:
        path = Path(member).resolve()
        try:
            relative = path.relative_to(base)
        except ValueError:
            skipped.append(dict(member=member, reason='outside_configured_build'))
            continue
        recipe = path.parent/('.'+path.name+'.cmd')
        if not recipe.exists():
            skipped.append(dict(member=member, reason='no_configured_recipe'))
            continue
        try:
            command = compiler_command(recipe)
            original = Path(recipe_commands(recipe)[0][-1])
        except ValueError:
            skipped.append(dict(member=member, reason='not_configured_clang_c'))
            continue
        configured = (base/original).resolve()
        selected = configured
        selected_root = source
        if configured.is_relative_to(canonical):
            selected = source/configured.relative_to(canonical)
            if not selected.exists() and args.fallback_source:
                selected_root = args.fallback_source.resolve()
                selected = selected_root/configured.relative_to(canonical)
        if not selected.exists():
            skipped.append(dict(member=member, reason='missing_frozen_source', source=str(selected)))
            continue
        key = (str(recipe), str(selected))
        if key in seen:
            continue
        seen.add(key)
        command = [word.replace(str(canonical), str(selected_root)) for word in command]
        jobs.append(dict(member=str(path), recipe=str(recipe), source=str(selected), command=command))
    (out/'jobs.json.gz').write_bytes(gzip.compress(json.dumps(dict(jobs=jobs, skipped=skipped,
        canonical_source=str(canonical), actual_source=str(source))).encode()))

    def parse(item):
        index, job = item
        destination = out/f'{index:04d}.json'
        command = [*job['command'], '-fsyntax-only', '-Xclang', '-load', '-Xclang',
            str(args.plugin.resolve()), '-Xclang', '-add-plugin', '-Xclang',
            'ebpfos-source-population', '-Xclang', '-plugin-arg-ebpfos-source-population',
            '-Xclang', str(destination), job['source']]
        began = time.monotonic()
        result = subprocess.run(command, cwd=base, capture_output=True)
        (out/f'{index:04d}.log.gz').write_bytes(gzip.compress(json.dumps(dict(
            argv=command, cwd=str(base), rc=result.returncode,
            seconds=time.monotonic()-began)).encode()+b'\n'+result.stdout+result.stderr))
        return dict(index=index, rc=result.returncode, source=job['source'],
                    output=str(destination), seconds=time.monotonic()-began)

    outcomes = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(parse, enumerate(jobs)):
            outcomes.append(result)
            if len(outcomes) % 20 == 0:
                print(json.dumps(dict(completed=len(outcomes), total=len(jobs),
                                      failed=sum(r['rc'] != 0 for r in outcomes))), flush=True)
    (out/'outcomes.json').write_text(json.dumps(outcomes, indent=2)+'\n')
    counts, candidates, records = {}, [], 0
    for row in outcomes:
        if row['rc']:
            counts['frontend_failure'] = counts.get('frontend_failure', 0)+1
            continue
        document = json.loads(Path(row['output']).read_text())
        for record in document['records']:
            records += 1
            record['translation_unit'] = row['source']
            if record['source_candidate']:
                candidates.append(record)
            for reason in record['refusals']:
                counts[reason] = counts.get(reason, 0)+1
    (out/'candidates.json').write_text(json.dumps(dict(records=candidates,
        scope='source candidates only; no LLVM footprint, assembly, live code or execution-context acceptance'), indent=2)+'\n')
    if args.inventory:
        from runtime.link.link_units import read
        inventory = read(args.inventory)
        plans = [dict(name=record['name'], file=record['file'],
                      **user_units(record, inventory, source, canonical)) for record in candidates]
        (out/'user-units.json').write_text(json.dumps(plans, indent=2)+'\n')
    with (out/'ranked-failures.csv').open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['class', 'nominal_source_records', 'scope'])
        writer.writerows((reason, count, 'overlapping source refusals')
            for reason, count in sorted(counts.items(), key=lambda row: (-row[1], row[0])))
    summary = dict(archive_members=len(members), configured_c_units=len(jobs),
        completed=sum(row['rc'] == 0 for row in outcomes),
        frontend_failures=sum(row['rc'] != 0 for row in outcomes), skipped_members=len(skipped),
        records=records, source_candidates=len(candidates))
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
