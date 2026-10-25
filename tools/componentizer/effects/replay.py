#!/usr/bin/env python3
"""Replay retained source pairs with the shared reader and RT host comparator.

Config pairs have function, commit, old.ir and new.ir. No compilation,
verifier run or publication is performed. Retain compressed IR and commands.
"""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('config', 'reader', 'host', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--reference', type=Path, help='prior INDEX-comparison.json.gz reports')
    parser.add_argument('--differential', action='store_true', help='match IR and resolve only affected effects')
    parser.add_argument('--checker', type=Path, help='frozen shared C++ checker')
    parser.add_argument('--memory-diagnostics', action='store_true', help='retain unresolved source memory accesses')
    parser.add_argument('--assembly-diagnostics', action='store_true', help='retain source inline assembly sites')
    parser.add_argument('--address-diagnostics', action='store_true', help='retain source pointer/integer conversions')
    parser.add_argument('--union-diagnostics', action='store_true', help='retain source union and negative-offset accesses')
    args = parser.parse_args()
    if args.differential and any([args.memory_diagnostics,args.assembly_diagnostics,args.address_diagnostics,args.union_diagnostics]):
        parser.error('differential comparisons retain their own affected-effect diagnostics')
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    config = json.loads(args.config.read_text())
    (out / 'config.json.gz').write_bytes(gzip.compress(args.config.read_bytes()))
    commands, rows, retained_pairs = [], [], []

    def run(label, argv, data=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()
        return result.stdout

    def check(old,new):
        if args.checker:return json.loads(run('shared-checker',[args.checker.resolve()],json.dumps(dict(old=old,new=new))))
        return compare(old,new)

    for index, pair in enumerate(config['pairs']):
        effects, hashes, declarations = {}, {}, {}
        retained_pair = dict(pair)
        for version in ('old', 'new'):
            source = Path(pair[version]['ir'])
            if not source.is_absolute():
                source = args.config.resolve().parent / source
            data = source.read_bytes()
            if source.suffix == '.gz':
                data = gzip.decompress(data)
            hashes[version] = hashlib.sha256(data).hexdigest()
            if pair[version].get('code_comparison'):
                proof=Path(pair[version]['code_comparison'])
                evidence=proof.read_bytes()
                evidence=gzip.decompress(evidence) if proof.suffix=='.gz' else evidence
                record=json.loads(evidence)
                assert record['before_sha256']==pair[version]['source_ir_sha256'] and record['after_sha256']==hashes[version]
                assert record['rc']==0 and not record['stdout'] and not record['stderr'] and record['data_unchanged']
                declarations[version]=record
            retained = out / 'inputs' / (hashes[version] + '.bc.gz')
            retained.parent.mkdir(exist_ok=True)
            if not retained.exists():
                retained.write_bytes(gzip.compress(data))
            retained_pair[version] = dict(pair[version], ir=str(retained.relative_to(out)))
            # Analyze the captured bytes. Borrowed build trees may be removed
            # during a replay; retained inputs must also work after relocation.
            captured = out / (str(index) + '-' + version + '-input.bc')
            captured.write_bytes(data)
            path = out / (str(index) + '-' + version + '-effects.json')
            diagnostics = out / (str(index) + '-' + version + '-memory.json')
            assembly = out / (str(index) + '-' + version + '-assembly.json')
            addresses = out / (str(index) + '-' + version + '-addresses.json')
            unions = out / (str(index) + '-' + version + '-union.json')
            run(str(index) + '-' + version, [args.reader.resolve(), '--input', captured,
                '--function', pair['function'], '--shared-state', '--linux-primitives', '--output', path,
                *(['--differential'] if args.differential else []),
                *(['--memory-diagnostics', diagnostics] if args.memory_diagnostics else []),
                *(['--assembly-diagnostics', assembly] if args.assembly_diagnostics else []),
                *(['--address-diagnostics', addresses] if args.address_diagnostics else []),
                *(['--union-diagnostics', unions] if args.union_diagnostics else [])])
            captured.unlink()
            effects[version] = json.loads(path.read_text())
            path.with_suffix('.json.gz').write_bytes(gzip.compress(path.read_bytes()))
            path.unlink()
            if args.memory_diagnostics:
                diagnostics.with_suffix('.json.gz').write_bytes(gzip.compress(diagnostics.read_bytes()))
                diagnostics.unlink()
            if args.assembly_diagnostics:
                assembly.with_suffix('.json.gz').write_bytes(gzip.compress(assembly.read_bytes()))
                assembly.unlink()
            if args.address_diagnostics:
                addresses.with_suffix('.json.gz').write_bytes(gzip.compress(addresses.read_bytes()))
                addresses.unlink()
            if args.union_diagnostics:
                unions.with_suffix('.json.gz').write_bytes(gzip.compress(unions.read_bytes()))
                unions.unlink()
        retained_pairs.append(retained_pair)
        (out / 'retained-config.json').write_text(json.dumps(dict(pairs=retained_pairs), indent=2) + '\n')
        result = check(effects['old'], effects['new'])
        host = json.loads(run(str(index) + '-host', [args.host.resolve()], json.dumps(effects)))
        assert result['allowed'] == host['allowed'], (index, result, host)
        selves = {}
        for version, effect in effects.items():
            own = check(effect, effect)
            actual = json.loads(run(str(index) + '-' + version + '-self-host', [args.host.resolve()],
                                   json.dumps(dict(old=effect, new=effect))))
            assert own['allowed'] == actual['allowed'] == (True if args.differential else effect['complete']), (index, version, own, actual)
            selves[version] = int(own['allowed'])
        reference = None
        if args.reference:
            reference = json.loads(gzip.decompress((args.reference / (str(index) + '-comparison.json.gz')).read_bytes()))
            reference = reference.get('tool', reference)
        record = dict(tool=result, host=host, self_allowed=selves, reference=reference, inputs=hashes)
        if declarations:record['source_declarations']=declarations
        (out / (str(index) + '-comparison.json.gz')).write_bytes(gzip.compress(json.dumps(record).encode()))
        rows.append(dict(index=index, commit=pair['commit'], function=pair['function'],
                         allowed=int(result['allowed']), reason=result['reason'],
                         old_complete='' if args.differential else int(effects['old']['complete']),
                         new_complete='' if args.differential else int(effects['new']['complete']),
                         checkable=int(result.get('checkable',effects['old'].get('complete',False) and effects['new'].get('complete',False))),
                         self_old=selves['old'], self_new=selves['new'],
                         reference_allowed='' if reference is None else int(reference['allowed']),
                         reference_reason='' if reference is None else reference['reason'], kvm_runs=0))
        with (out / 'pairs.csv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    print(json.dumps(dict(pairs=len(rows), accepted=sum(row['allowed'] for row in rows),
                          checkable_pairs=sum(row['checkable'] for row in rows),
                          complete_pairs=None if args.differential else sum(row['old_complete'] and row['new_complete'] for row in rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
