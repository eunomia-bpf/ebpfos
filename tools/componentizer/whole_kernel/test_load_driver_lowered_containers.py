#!/usr/bin/env python3
"""Check diagnostic inputs on an already lowered, supplied Linux unit."""
import argparse, gzip, json, os, re, subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('driver', 'baseline', 'source', 'btf', 'image', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--entry', required=True)
    p.add_argument('--field-tool', type=Path)
    p.add_argument('--field-baseline', type=Path)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(a.image.resolve()))
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        r = subprocess.run(argv, env=env, capture_output=True)
        (a.out / (label + '.log.gz')).write_bytes(gzip.compress(r.stdout + r.stderr, mtime=0))
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout.decode()

    text = run('source', ['llvm-dis-18', a.source, '-o', '-'])
    names = re.findall(r'^define .*?@([^ (]+)\(', text, re.M)

    def check(label, source, changed):
        emitted = []
        for arm, tool in [('before', a.baseline), ('after', a.driver)]:
            output = a.out / (label + '-' + arm + '.bc')
            run(label + '-' + arm, [tool, '--input', source, '--entry', a.entry,
                                   '--btf', a.btf, '--out', output])
            run(label + '-' + arm + '-verify', ['opt-18', '-passes=verify', output, '-disable-output'])
            run(label + '-' + arm + '-bodies', ['llvm-diff-18', source, output, *names])
            ir = run(label + '-' + arm + '-ir', ['llvm-dis-18', output, '-o', '-'])
            emitted.append((output, ir))
        assert ('@__wk_native_object_call' in emitted[1][1]) == changed, label
        if changed:
            assert '@__wk_native_object_call' not in emitted[0][1]
            assert 'i64 158 to ptr' in emitted[1][1] and 'i64 180 to ptr' in emitted[1][1]
            assert 'native.member' in emitted[1][1]
            for name in ('task', 'vma', 'data'):
                assert 'DILocalVariable(name: "' + name + '"' in emitted[1][1]
        else:
            run(label + '-unchanged', ['llvm-diff-18', emitted[0][0], emitted[1][0]])

    check('lowered', a.source, True)
    header = next(line for line in text.splitlines() if line.startswith('define ') and '@' + a.entry + '(' in line)
    saved = re.search(r'!ebpfos.source.value-abi (!\d+)', header)
    assert saved
    variants = {
        'missing-source': text.replace(saved.group(0), ''),
        'missing-contract': re.sub(r' "ebpfos.container.contract"="\d+"', '', text),
        'stale-contract': re.sub(r'("ebpfos.container.contract"=")(\d+)(")',
                                 lambda m: m[1] + str(int(m[2]) + 1) + m[3], text),
        'missing-view': re.sub(r' !ebpfos.container.arguments !\d+', '', text),
    }
    # The source signature must describe the member, not the enclosing record.
    physical = re.search(r'^' + re.escape(re.search(r'!dbg (!\d+)', header)[1]) +
                         r' = .*?type: (!\d+)', text, re.M)[1]
    variants['physical-as-source'] = re.sub(r'^' + re.escape(saved[1]) + r' = !\{!\d+\}$',
                                          saved[1] + ' = !{' + physical + '}', text, flags=re.M)
    for label, ir in variants.items():
        path = a.out / (label + '.ll')
        path.write_text(ir)
        check(label, path, False)
    field_controls = 0
    if a.field_tool:
        assert a.field_baseline

        def fields(label, tool, source):
            table = a.out / (label + '.tsv')
            run(label, [tool, '--input', source, '--btf', a.image,
                        '--table', a.out / (label + '-scalar.tsv'),
                        '--load-table', table, '--report', a.out / (label + '-sites.tsv')])
            return table.read_text().splitlines()[1:]

        assert not fields('authority-before', a.field_baseline, a.source)
        assert fields('authority-after', a.field_tool, a.source)
        field_controls += 2
        for label in ('missing-source', 'physical-as-source'):
            assert not fields('authority-' + label, a.field_tool, a.out / (label + '.ll'))
            field_controls += 1
        # A plausible member offset or similarly named record is insufficient.
        for label, ir in [('stale-view', re.sub(r'(!\{i64 \d+, !\d+, i64 )136(\})', r'\g<1>137\2', text)),
                          ('stale-layout', text.replace('size: 1536, elements:', 'size: 1544, elements:'))]:
            path = a.out / (label + '.ll')
            path.write_text(ir)
            assert not fields('authority-' + label, a.field_tool, path)
            field_controls += 1
    summary = dict(controls=6, field_controls=field_controls, original_bodies_unchanged=True,
                   complete_layout_checked=True, kvm_claim=False, execution_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
