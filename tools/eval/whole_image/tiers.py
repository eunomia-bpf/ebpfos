"""Project saved census outcomes by explicitly recorded verifier options A-F."""
import argparse
from collections import Counter
import csv
import gzip
import json
import re
from pathlib import Path
from tools.common import csv_batches, json_lines, thread_map, write_csv, write_csv_stream

OPTIONS = frozenset('ABCDEF')
FIELDS = ['tier', 'functions', 'compiled', 'own_body_admitted', 'closure_complete', 'verified_linked']


def scope_observations(row):
    """Retain known partial options without changing the complete-tier group."""
    if row.get('verifier_tier_complete') is True:
        return dict(recorded_scope_options=tier(row), scope_record_complete=1)
    options = set()
    for field in ('verifier_scope_options', 'scope_preparation_options',
                  'scope_context_options', 'scope_argument_options', 'scope_runtime_options'):
        value = row.get(field)
        if isinstance(value, list) and all(isinstance(option, str) and option in OPTIONS for option in value):
            options.update(value)
    recorded = '+'.join(sorted(options)) or tier(row)
    complete = row.get('verifier_tier_complete')
    return dict(recorded_scope_options=recorded,
                scope_record_complete=int(complete) if isinstance(complete, bool) else '')


def frozen_source_record(name, row):
    """Keep source proof, root-load success and missing data separate."""
    if row is None:
        return dict(function=name, present_in_census=0, tier='unrecorded',
                    **scope_observations({}), compiled='',
                    independent_body_verified='', source_call_closure_complete='',
                    body_result='absent', root_load_recorded=0,
                    root_load_successful='', failure_class='')
    compiled = bool(row.get('compiled'))
    admitted = bool(row.get('admitted'))
    result = ('admitted' if admitted else 'compiler_failure' if not compiled
              else 'verifier_rejected' if row.get('own_body_verdict') == 'rejected'
              else 'body_not_checked')
    recorded = row.get('rc') is not None
    return dict(function=name, present_in_census=1, tier=tier(row),
                **scope_observations(row), compiled=int(compiled),
                independent_body_verified=int(admitted),
                source_call_closure_complete=int(bool(row.get('closure_complete'))),
                body_result=result, root_load_recorded=int(recorded),
                root_load_successful=int(row['rc'] == 0) if recorded else '',
                failure_class=str(row.get('failure_cause', ''))[:180] if not admitted else '')


def project_frozen_source(cohorts, source_rows, out):
    summaries = []
    for label, names in cohorts.items():
        records = [frozen_source_record(name, source_rows.get(name)) for name in names]
        path = out / ('frozen-source-' + label + '.csv')
        with path.open('w') as stream:
            write_csv_stream(stream, records, list(frozen_source_record('', None)))
        summaries.append(dict(cohort=label, names=len(names),
            present=sum(r['present_in_census'] for r in records),
            compiled=sum(r['compiled'] == 1 for r in records),
            independent_body_verified=sum(r['independent_body_verified'] == 1 for r in records),
            source_call_closures_complete=sum(r['source_call_closure_complete'] == 1 for r in records),
            compiler_failed=sum(r['body_result'] == 'compiler_failure' for r in records),
            body_rejected=sum(r['body_result'] == 'verifier_rejected' for r in records),
            body_not_checked=sum(r['body_result'] == 'body_not_checked' for r in records),
            absent=sum(r['body_result'] == 'absent' for r in records),
            successful_root_loads=sum(r['root_load_successful'] == 1 for r in records),
            entry_bindings_replayed=False))
    with (out / 'frozen-source.csv').open('w') as stream:
        if summaries:
            write_csv_stream(stream, summaries, list(summaries[0]))
    return summaries


def tier(row):
    # An old row lacking the new compiler record establishes no option tier.
    value = row.get('verifier_scope_options')
    if value is None:
        return 'unrecorded'
    if not isinstance(value, list) or any(option not in OPTIONS for option in value):
        return 'unrecorded'
    return '+'.join(sorted(set(value))) or 'no_scope_options'


def project(source, entries, out, frozen=None):
    out.mkdir(parents=True, exist_ok=True)
    cohorts = {}
    if frozen is not None:
        data = frozen.read_bytes()
        cohorts = json.loads(gzip.decompress(data) if frozen.suffix == '.gz' else data)
    wanted = set().union(*(set(names) for names in cohorts.values()))
    source_rows = {}
    links = {}
    if entries is not None:
        for row in json_lines(entries):
            links[row['function']] = bool(row.get('linked'))
    groups = {}
    parts, writer, stream = [], None, None
    seen = set()
    try:
        for index, row in enumerate(json_lines(source)):
            name = row['function']
            seen.add(name)
            value = tier(row)
            if name in wanted:
                source_rows[name] = {key: row[key] for key in (
                    'compiled', 'admitted', 'closure_complete', 'rc',
                    'own_body_verdict', 'failure_cause', 'verifier_scope_options',
                    'verifier_tier_complete', 'scope_preparation_options',
                    'scope_context_options', 'scope_argument_options', 'scope_runtime_options') if key in row}
            group = groups.setdefault(value, Counter())
            record = dict(function=name, tier=value, **scope_observations(row),
                compiled=int(bool(row.get('compiled'))),
                own_body_admitted=int(bool(row.get('admitted'))),
                closure_complete=int(bool(row.get('closure_complete'))),
                verified_linked=int(links.get(name, False)) if entries is not None else '')
            group['functions'] += 1
            group.update({key: record[key] for key in FIELDS[2:] if record[key] != ''})
            if index % 4000 == 0:
                if stream is not None:stream.close()
                path = out / f'functions-{index // 4000 + 1:02d}.csv';parts.append(path)
                stream = path.open('w')
                writer = csv.DictWriter(stream, fieldnames=list(record), lineterminator='\n')
                writer.writeheader()
            writer.writerow(record)
    finally:
        if stream is not None:stream.close()
    with (out / 'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator='\n');writer.writeheader()
        for value, counts in sorted(groups.items()):
            record=dict(tier=value, **counts)
            if entries is None:record['verified_linked']=''
            writer.writerow(record)
    if frozen is not None:
        project_frozen_source(cohorts, source_rows, out)
    if frozen is not None and entries is not None:
        summary=[]
        for label,names in cohorts.items():
            retained=0
            with (out/('frozen-'+label+'.csv')).open('w') as stream:
                writer=csv.writer(stream,lineterminator='\n')
                writer.writerow(['function','present_in_census','verified_linked'])
                for name in names:
                    retained+=int(links.get(name,False))
                    writer.writerow([name,int(name in seen),int(links.get(name,False))])
            summary.append([label,len(names),retained,len(names)-retained,len(set(names)-seen)])
        with (out/'frozen.csv').open('w') as stream:
            writer=csv.writer(stream,lineterminator='\n')
            writer.writerow(['cohort','names','retained_bindings','lost_bindings','absent_names'])
            writer.writerows(summary)
    return dict(functions=len(seen), groups={key:dict(value) for key,value in groups.items()},
        entries_supplied=entries is not None, source=str(source), entries=str(entries) if entries else None,
        fully_proven='not inferred from option metadata; retains the original proof definition')


def project_census_scopes(label, census, out, logged_options=OPTIONS):
    """Read named option-use notes; missing success traces remain unknown."""
    from tools.eval.whole_image.runtime_scopes import record_runtime_scopes
    census, out = Path(census), Path(out)/label
    logged_options = set(logged_options)
    out.mkdir(parents=True, exist_ok=True)
    from tools.common import census_diagnostics
    rows = census_diagnostics(census)
    records, combinations = [], Counter()
    for index, row in enumerate(rows):
        scope = dict(function=row['function'])
        record_runtime_scopes(scope, row.get('diagnostic') or '')
        own = scope['scope_own_runtime_options']
        observed = sorted(set(re.findall(r'relies on verifier option ([A-F])', row.get('diagnostic') or '')))
        level = int(row.get('log_level') or 0)
        complete = (row['status'] == 'verified' and bool(level & 2 and level & 8)
                    and row.get('log_truncated') is False and bool((row.get('diagnostic') or '').strip()))
        combination = '+'.join(observed) or ('none' if complete and logged_options == OPTIONS
                                            else 'no_logged_options' if complete else 'unrecorded')
        combinations[row['status'], combination] += 1
        if row['status'] == 'verified':
            records.append(dict(diagnostic_row=index, object=row['object'], function=row['function'],
                observed_entry_options='+'.join(own), observed_program_options='+'.join(observed),
                option_record='complete' if complete else 'partial' if observed else 'unrecorded', log_level=row.get('log_level'),
                log_truncated=row.get('log_truncated'),
                source_invariant_metadata=int(bool(row.get('source_invariant_metadata')))))
    fields = list(records[0]) if records else []
    for index, page in enumerate(csv_batches(records, fields, limit=900000), 1):
        write_csv(out/f'verified-{index:02d}.csv', page, fields)
    options = [dict(option=option, verified_entries=len(records),
        observed_entry_uses=sum(option in r['observed_entry_options'].split('+') for r in records),
        observed_program_uses=sum(option in r['observed_program_options'].split('+') for r in records),
        exact_reliance_count=(sum(option in r['observed_program_options'].split('+') for r in records)
                              if option in logged_options and records and
                              all(r['option_record'] == 'complete' for r in records) else None),
        complete_option_records=sum(r['option_record'] == 'complete' for r in records),
        metadata_present_entries=(sum(r['source_invariant_metadata'] for r in records) if option == 'B' else None))
        for option in sorted(OPTIONS)]
    write_csv(out/'options.csv', options)
    write_csv(out/'combinations.csv', [dict(status=status, observed_options=options, entries=count,
        record_scope='explicit option-use notes; none requires successful fixed verbose log; unrecorded remains unknown')
        for (status, options), count in sorted(combinations.items())])
    summary = dict(census=str(census), entries=len(rows), verified_entries=len(records),
        verified_with_named_notes=sum(bool(r['observed_program_options']) for r in records),
        verified_without_named_notes=sum(not r['observed_program_options'] for r in records),
        verified_truncated_logs=sum(bool(r['log_truncated']) for r in records),
        verified_log_levels=dict(Counter(str(r['log_level']) for r in records)),
        zero_option_entries=(sum(r['option_record'] == 'complete' and not r['observed_program_options'] for r in records)
                             if logged_options == OPTIONS and any(r['option_record'] == 'complete' for r in records) else None),
        zero_logged_option_entries=sum(r['option_record'] == 'complete' and not r['observed_program_options'] for r in records),
        logged_options=sorted(logged_options), unrecorded_options=sorted(OPTIONS-logged_options),
        complete_option_records=sum(r['option_record'] == 'complete' for r in records),
        exact_reliance_counts=({r['option']: r['exact_reliance_count'] for r in options}
                              if records and all(r['option_record'] == 'complete' for r in records) else None),
        limitation='Counts describe explicit verifier option-use notes on successful fixed verbose logs. Other missing notes remain unknown; source-invariant metadata is not a visited option-B use. Sample counts are not population totals.')
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    return dict(cohort=label, **summary)


def project_census_remainder(label, census, out):
    """Account for recorded non-verdicts without reclassifying them as refusals."""
    census, out = Path(census), Path(out)/label
    out.mkdir(parents=True, exist_ok=True)
    from tools.common import census_diagnostics
    rows = census_diagnostics(census)
    counts = Counter(row.get('status', 'unrecorded') for row in rows)
    remainder = [row for row in rows if row.get('status') not in ('verified', 'rejected')]
    details = []
    for row in remainder:
        status = row.get('status')
        diagnostic = row.get('first_diagnostic') or ''
        if status in ('budget_exceeded', 'timeout'):
            category = 'budget_or_timeout'
        elif status == 'incomplete' and diagnostic.startswith('load worker ended during this load'):
            category = 'incomplete_batch_or_worker'
        elif row.get('log_truncated') or not diagnostic:
            category = 'missing_or_truncated_diagnostic'
        elif row.get('load_error'):
            category = 'load_error_without_classified_refusal'
        elif diagnostic.startswith('no terminating verifier diagnostic'):
            category = 'missing_or_truncated_diagnostic'
        else:
            category = 'other'
        details.append(dict(category=category, **{key: row.get(key) for key in
            ('object', 'program', 'function', 'batch', 'status', 'first_error_class',
             'load_error', 'verified_error', 'log_level', 'log_truncated', 'first_diagnostic')}))
    categories = {
        'load_error_without_classified_refusal': 'Returned error, no complete classified refusal; log not marked truncated',
        'budget_or_timeout': 'Explicit saved budget_exceeded or timeout status; signal alone is not attributed to a budget',
        'incomplete_batch_or_worker': 'Saved incomplete status with worker-ended diagnostic; not an entirely absent batch',
        'missing_or_truncated_diagnostic': 'Saved truncated log or missing diagnostic; fragments are not promoted to a refusal',
        'other': 'Other recorded non-verdicts'}
    distribution = Counter(row['category'] for row in details)
    write_csv(out/'results.csv', [dict(category=category, entries=distribution[category], evidence=evidence)
                                  for category, evidence in categories.items()])
    with (out/'entries.csv').open('w') as stream:
        write_csv_stream(stream, details, ['category', 'object', 'program', 'function', 'batch',
            'status', 'first_error_class', 'load_error', 'verified_error', 'log_level',
            'log_truncated', 'first_diagnostic'])
    errors = Counter((row['category'], row['load_error'], row['log_truncated']) for row in details)
    write_csv(out/'errors.csv', [dict(category=c, load_error=e, log_truncated=t, entries=n)
        for (c, e, t), n in sorted(errors.items(), key=lambda item: str(item[0]))])
    progress = json.loads((census/'progress.json').read_text())
    summary = dict(census=str(census), entries=len(rows), distinct_functions=len({r['function'] for r in rows}),
        recorded_status_counts=dict(counts), nonverified_entries=len(rows)-counts['verified'],
        classified_refusals=counts['rejected'], remaining_entries=len(remainder),
        categories={category: distribution[category] for category in categories},
        batches=dict(complete=progress.get('complete'), planned=progress.get('planned_batches'),
                     collected=len(progress.get('completed_batches', []))),
        classification='Budget status first, then worker-ended incomplete, truncated/missing diagnostic, returned error, other. '
                       'Categories are exclusive. All error returns also retain their diagnostic fields; '
                       'a load_error category is not a new verifier-refusal class.',
        scope='Host-only retained census read; no guest, load, compilation, or coverage-definition change')
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    return dict(cohort=label, **summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--source', type=Path)
    inputs.add_argument('--census', action='append', metavar='LABEL=PATH',
                        help='read retained census diagnostics; missing option notes stay unknown')
    parser.add_argument('--entries', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--frozen',type=Path,help='saved JSON old/new name lists; report both without changing the cohort')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--trusted-remainder', action='store_true',
                        help='account for retained census non-verdicts beside classified refusals')
    parser.add_argument('--logged-options', default='ABCDEF',
                        help='options whose use notes this retained kernel emits; others remain unknown')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(source=str(args.source) if args.source else None,
                              census=args.census, out=str(args.out),
                              trusted_remainder=args.trusted_remainder)))
        return
    if args.census:
        def one(spec):
            label, path = spec.split('=', 1)
            if args.trusted_remainder:
                return project_census_remainder(label, path, args.out)
            return project_census_scopes(label, path, args.out, args.logged_options)
        with thread_map(one, args.census) as results:
            print(json.dumps(list(results), sort_keys=True))
        return
    print(json.dumps(project(args.source, args.entries, args.out,args.frozen), sort_keys=True))
