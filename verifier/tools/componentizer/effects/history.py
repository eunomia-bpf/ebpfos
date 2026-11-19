"""Compare complete upstream translation units with the shared effects checker.

These are host source-compatibility controls, not verifier or execution claims.
Use pinned commits; retain the parent, full source, IR, failures and verdicts.
"""
import argparse
import csv
from functools import partial
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from verifier.tools.componentizer.effects.contract import compare as compare_contract


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'reader', 'host', 'source-command', 'kernel-build', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--cache-root', type=Path)
    args = parser.parse_args(argv)
    compare = partial(compare_contract, cache_root=args.cache_root)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    config = json.loads(args.config.read_text())
    (out / 'config.json').write_text(json.dumps(config, indent=2) + '\n')
    command = json.loads(args.source_command.read_text())
    (out / 'kernel-source-command.json').write_text(json.dumps(command) + '\n')
    commands, rows = [], []

    def run(label, argv, data=None, cwd=ROOT, expected=0):
        argv = list(map(str, argv))
        p = subprocess.run(argv, input=data, cwd=cwd, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, cwd=str(cwd), rc=p.returncode,
                             stdout=p.stdout, stderr=p.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert p.returncode == expected, (label, p.returncode, p.stderr)
        return p.stdout

    def fetched(url, path):
        # A retained source also supports an offline readback of the same run.
        if not path.exists():
            with urllib.request.urlopen(url, timeout=30) as response:
                path.write_bytes(response.read())
        return path.read_bytes()

    for index, pair in enumerate(config['pairs']):
        prefix = str(index) + '-' + pair['commit'][:12]
        metadata = json.loads(fetched('https://api.github.com/repos/torvalds/linux/commits/' + pair['commit'],
                                      out / (prefix + '-commit.json')))
        revisions = dict(old=metadata['parents'][0]['sha'], new=metadata['sha'])
        effects, baseline = {}, {}
        inputs = {}
        for version, revision in revisions.items():
            stem = prefix + '-' + version
            source, raw, bitcode = [out / (stem + suffix) for suffix in ['.c', '-raw.bc', '.bc']]
            fetched('https://raw.githubusercontent.com/torvalds/linux/' + revision + '/' + pair['path'], source)
            run(stem + '-compile', ['clang-18', *command, '-O1', '-g', '-fno-discard-value-names',
                '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', raw], cwd=args.kernel_build.resolve())
            run(stem + '-promote', ['opt-18', '-passes=sroa,mem2reg,simplifycfg', raw, '-o', bitcode])
            inputs[version] = bitcode
            for reader_name, reader in [('candidate', args.reader), *([('baseline', args.baseline)] if args.baseline else [])]:
                path = out / (stem + '-' + reader_name + '.json')
                run(stem + '-' + reader_name, [reader.resolve(), '--input', bitcode, '--function', pair['function'],
                    '--shared-state', '--linux-primitives', '--output', path])
                (effects if reader_name == 'candidate' else baseline)[version] = json.loads(path.read_text())
        verdict = compare(effects['old'], effects['new'], pair.get('extensions'))
        host = json.loads(run(prefix + '-host', [args.host.resolve()],
                              json.dumps(dict(old=effects['old'], new=effects['new'], extensions=pair.get('extensions')))))
        expected = bool(pair['expected'])
        assert verdict['allowed'] == host['allowed'] == expected, (prefix, verdict, host)
        if 'expected_complete' in pair:
            assert all(effect['complete'] == pair['expected_complete'] for effect in effects.values()), (prefix, effects)
        if 'expected_reason' in pair:
            assert verdict['reason'] == pair['expected_reason'], (prefix, verdict)
        # An actual effect difference must be distinguished from an unknown
        # analysis that refuses even its own input. Exercise the same host
        # linker on both self comparisons, not just the before/after pair.
        self_allowed = {}
        for version, effect in effects.items():
            own = compare(effect, effect)
            actual = json.loads(run(prefix + '-' + version + '-self-host', [args.host.resolve()],
                                     json.dumps(dict(old=effect, new=effect))))
            assert own['allowed'] == actual['allowed'] == effect['complete'], (prefix, version, own, actual)
            self_allowed[version] = int(own['allowed'])
        baseline_verdict = compare(baseline['old'], baseline['new']) if baseline else None
        if baseline_verdict is not None and 'baseline_expected' in pair:
            assert baseline_verdict['allowed'] == bool(pair['baseline_expected']), baseline_verdict
        (out / (prefix + '-comparison.json')).write_text(json.dumps(dict(tool=verdict, host=host,
            baseline=baseline_verdict, self_allowed=self_allowed), indent=2))
        # The same real pair goes through RT's public batch preflight as well.
        runtime_out = out / (prefix + '-runtime')
        runtime_command = [sys.executable, ROOT / 'tools/rt.py', 'compatibility',
            '--old', inputs['old'], '--new', inputs['new'], '--reader', args.reader.resolve(),
            '--shared-state', '--linux-primitives', '--function', pair['function'], '--out', runtime_out]
        if pair.get('extensions') is not None:
            declaration = out / (prefix + '-extensions.json')
            declaration.write_text(json.dumps({pair['function']: pair['extensions']}))
            runtime_command += ['--extensions', declaration]
        run(prefix + '-runtime', runtime_command, expected=0 if expected else 1)
        receipt = json.loads((runtime_out / 'comparison.json').read_text())
        assert receipt['allowed'] == expected
        rows.append(dict(case=prefix, expected=int(expected), tool=int(verdict['allowed']), host=int(host['allowed']),
            checked_write_ranges=verdict.get('checked_write_ranges', 0), extension_used=int(verdict.get('extension_used', False)),
            compared=host['compared'], kvm_runs=0, commit=metadata['sha'], source_function=pair['function'],
            baseline_allowed='' if baseline_verdict is None else int(baseline_verdict['allowed']),
            old_complete=int(effects['old']['complete']), new_complete=int(effects['new']['complete']),
            self_old=self_allowed['old'], self_new=self_allowed['new'], reason=verdict['reason']))
    with (out / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(history_pairs=len(rows), accepted=sum(row['tool'] for row in rows), kvm_runs=0)))
