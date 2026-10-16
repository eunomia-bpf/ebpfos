#!/usr/bin/env python3
"""Read complete-source preparation and the unsuccessful first KVM recipe."""
import argparse
import csv
import json
from pathlib import Path
import re
from budget_report import text, rows, write

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--refused', type=Path, required=True)
    args = parser.parse_args(); raw, refused = args.raw, args.refused
    prepared = json.loads(text(raw/'source-preparation.json.gz'))
    admissions = list(csv.DictReader((HERE/'safety/source-admissions.csv').open()))
    for version, row in zip(['1', '2'], prepared):
        selected = [r for r in admissions if r['version'] == version]
        row['admitted_loads'] = len(selected)
        row['processed_instructions'] = ','.join(sorted({r['processed_instructions'] for r in selected}))
        row['root_jit_bytes'] = ','.join(sorted({r['root_jit_bytes'] for r in selected}))
    failures = [dict(stage='host-patch-layout', version='', rc='', installed_entries='', processed_instructions='', reason='initial overlay lacked mm/; corrected source layout before compilation; exit code was not retained', raw=str(raw/'initial-patch.log.gz'))]
    for label, path, reason in [
        ('host-native-entry-convention', raw/'original-emit.log.gz', 'native fentry remained because assembly lowering was omitted'),
        ('host-global-binding', raw/'initial-lowering/revised-configured-storage.log.gz', 'older storage pass refused the live sysctl_max_map_count allocation'),
        ('host-tool-selection', raw/'original-source-units.log.gz', 'load caller tool was selected instead of source-unit extractor'),
        ('host-report-format', raw/'initial-source-preparation-reader.log.gz', 'plain extracted CSV was passed to a gzip-only reader; corrected without another guest run'),
    ]:
        command = json.loads(text(path).split('\n', 1)[0])
        assert command['rc'] != 0
        failures.append(dict(stage=label, version='', rc=command['rc'], installed_entries='', processed_instructions='', reason=reason, raw=str(path)))
    root = refused/'ordinary/repeat-00/compiled-plain'
    summary = json.loads(text(root/'summary.json.gz'))
    assert summary['functions'] == 271 and summary['errors'] == 2 and int(text(root/'controller.rc.gz')) == 1
    for version, name in [('1', 'first'), ('2', 'second')]:
        path = root/('is_mergeable_anon_vma-'+name+'.verifier.gz')
        log = text(path); assert 'pointer arithmetic on mem_or_null prohibited' in log
        match = re.search(r'processed (\d+) insns', log); assert match
        load = next(r for r in rows(root/'loads.csv.gz') if r['function'] == 'is_mergeable_anon_vma' and r['version'] == version)
        assert load['rc'] == '-13'
        failures.append(dict(stage='KVM-cold-admission', version=version, rc=-13, installed_entries=271, processed_instructions=match[1], reason='nullable-use compiler pass omitted; memory replacement never installed; no memory-policy performance result', raw=str(path)))
    write(HERE/'usefulness/source-preparation.csv', prepared)
    write(HERE/'safety/source-recipe-refusals.csv', failures)
    print(json.dumps(dict(preparation=prepared, unsuccessful_recipe=failures), indent=2))


if __name__ == '__main__': main()
