"""Boot native and AOT images separately and compare existing workloads."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
import tempfile

from tools.aot.elf import ELF
from tools.aot.link import read_tiers, tier_table
from tools.eval.whole_image.image_workloads import compare_output, workload_script
from tools.kvm_guest import guest


def image_counts(vmlinux, tiers_csv):
    image = ELF(vmlinux, relocatable=False)
    # Objtool adds STT_FUNC __pfx_* symbols for reserved entry padding after
    # replacement. Those are not additional callable Linux bodies.
    actual = Counter(name for _, name, sec, _, _ in image.functions()
                     if image.sections[sec].header[2] & 4 and not name.startswith('__pfx_'))
    rows = read_tiers(tiers_csv)
    recorded = Counter(row['function'] for row in rows)
    if actual != recorded:
        missing, removed = actual-recorded, recorded-actual
        raise ValueError('Image tier table differs from final function definitions: '+
                         str(dict(missing=sum(missing.values()), removed=sum(removed.values()),
                                  missing_examples=list(missing)[:10], removed_examples=list(removed)[:10])))
    section = next(s for s in image.sections if s.name == '.rodata')
    if tier_table(rows).encode() not in section.data:
        raise ValueError('Tier CSV is absent from the boot image read-only data')
    counts = Counter(row['tier'] for row in rows)
    return {tier: counts[tier] for tier in ('verified', 'trusted', 'native')}


def run(config, raw, work):
    raw, work = Path(raw), Path(work)
    raw.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    counts = image_counts(config['aot_vmlinux'], config['tiers_csv'])
    files = {name: Path(source) for name, source in config.get('files', {}).items()}
    script = work/'workloads.sh'
    script.write_text(workload_script(config['workloads']))
    files['workloads.sh'] = script
    (raw/'config.json').write_text(json.dumps(config, indent=2)+'\n')
    timings, comparisons = [], []
    for cycle in range(config.get('cycles', 3)):
        arms = ('native', 'aot') if cycle % 2 == 0 else ('aot', 'native')
        outputs = {}
        for arm in arms:
            label = f'{cycle:02d}-{arm}'
            launch = '\n'.join(['set -e', '/bin/busybox ln -s busybox /bin/sh',
                                *config.get('setup', []),
                                '/bin/busybox sh /workloads.sh'])+'\n'
            guest(work/label, raw, Path(config[arm+'_image']), files, launch, label,
                  memory_mib=config.get('memory_mib', 2048),
                  timeout_seconds=config.get('timeout_seconds', 300), retire_staging=True,
                  kernel_args=config.get('kernel_args', ''))

            def read(name):
                return gzip.decompress((raw/label/(name+'.gz')).read_bytes()).decode()

            status = int(read('launch.rc'))
            if status:
                raise RuntimeError(f'{label}: workload launch failed ({status}); raw output retained')
            outputs[arm] = {}
            for case in config['workloads']:
                name = case['name']
                data = read(name+'.stdout')
                outputs[arm][name] = data
                row = dict(cycle=cycle, arm=arm, workload=name, mode=config['mode'],
                           **counts, operations=case.get('operations', ''),
                           nanoseconds='', ns_per_operation='', unit=case.get('unit', ''))
                if int(read(name+'.rc')):
                    raise RuntimeError(label+': workload failed: '+name)
                if 'elapsed_column' in case or 'elapsed_field' in case:
                    timing = read(case['timing_csv']) if 'timing_csv' in case else data
                    reader = csv.DictReader if 'elapsed_field' in case else csv.reader
                    records = list(reader(io.StringIO(timing)))
                    if len(records) != 1:
                        raise ValueError(name+': expected one timing record')
                    key = case.get('elapsed_field', case.get('elapsed_column'))
                    row['nanoseconds'] = int(records[0][key])
                    if case.get('operations'):
                        row['ns_per_operation'] = row['nanoseconds']/case['operations']
                timings.append(row)
        for case in config['workloads']:
            name = case['name']
            matched = compare_output(case, outputs['native'][name], outputs['aot'][name])
            comparisons.append(dict(cycle=cycle, workload=name, matched=matched))
    for name, rows in [('timings.csv', timings), ('comparison.csv', comparisons)]:
        with (raw/name).open('w') as stream:
            writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
    if not all(row['matched'] for row in comparisons):
        raise RuntimeError('AOT/native output mismatch; raw results retained')
    return counts, timings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='aot-boot-', dir='/var/tmp') as temporary:
        run(json.loads(args.config.read_text()), args.out, Path(temporary))


if __name__ == '__main__':
    main()
