#!/usr/bin/env python3
"""Check typed measurement inputs on supplied source units; no execution claim."""
import argparse, gzip, json, os, re, subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('driver', 'baseline', 'source', 'btf', 'image_btf', 'legacy_btf', 'out'):
        p.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    p.add_argument('--native-entry', required=True)
    p.add_argument('--ordinary-entry', action='append', default=[])
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, env=None):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, env=env)
        (a.out / (label + '.log.gz')).write_bytes(gzip.compress(r.stdout + r.stderr, mtime=0))
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        assert b'ignoring invalid debug info' not in r.stderr, label
        return r.stdout.decode()

    def emit(label, driver, entry, source, image):
        output = a.out / (label + '.bc')
        env = dict(os.environ, EBPFOS_TYPE_BTF=str(image.resolve()))
        run(label, [driver, '--input', source, '--entry', entry,
                    '--btf', a.btf, '--out', output], env)
        run(label + '-verify', ['opt-18', '-passes=verify', output, '-disable-output'])
        return output, run(label + '-ir', ['llvm-dis-18', output, '-o', '-'])

    checked = []
    for entry in [a.native_entry, *a.ordinary_entry]:
        before, old = emit(entry + '-before', a.baseline, entry, a.source, a.image_btf)
        after, new = emit(entry + '-after', a.driver, entry, a.source, a.image_btf)
        # Every retained original definition, including real callees, is equal.
        definitions = re.findall(r'^define .*?@([^ (]+)\(', old, re.M)
        originals = [name for name in definitions if name != '__wk_load_test']
        run(entry + '-originals', ['llvm-diff-18', before, after, *originals])
        if entry == a.native_entry:
            assert '@__wk_native_object_call' in new
            assert 'i64 158 to ptr' in new and 'i64 180 to ptr' in new
            assert 'native.member' in new
            assert '@__wk_native_object_call' not in old
        else:
            run(entry + '-unchanged', ['llvm-diff-18', before, after])
            assert '@__wk_native_object_call' not in new
        checked.append(entry)

    for label, source, image in [('legacy', a.source, a.legacy_btf)]:
        before, _ = emit(label + '-before', a.baseline, a.native_entry, source, image)
        after, new = emit(label + '-after', a.driver, a.native_entry, source, image)
        run(label + '-unchanged', ['llvm-diff-18', before, after])
        assert '@__wk_native_object_call' not in new

    # The view must describe the source member, not just a plausible offset.
    text = run('source-ir', ['llvm-dis-18', a.source, '-o', '-'])
    header = next(line for line in text.splitlines()
                  if line.startswith('define ') and '@' + a.native_entry + '(' in line)
    view = re.search(r'!ebpfos.container.arguments (!\d+)', header).group(1)
    entry = re.search(r'^' + re.escape(view) + r' = !\{(!\d+)', text, re.M).group(1)
    line = re.search(r'^' + re.escape(entry) + r' = !\{i64 \d+, !\d+, i64 (\d+)\}$', text, re.M)
    assert line
    altered = line.group(0)[:line.start(1) - line.start()] + str(int(line.group(1)) + 1) + '}'
    stale = a.out / 'stale-view.ll'
    stale.write_text(text.replace(line.group(0), altered))
    before, _ = emit('stale-before', a.baseline, a.native_entry, stale, a.image_btf)
    after, new = emit('stale-after', a.driver, a.native_entry, stale, a.image_btf)
    run('stale-unchanged', ['llvm-diff-18', before, after])
    assert '@__wk_native_object_call' not in new
    summary = dict(originals=checked, instructions_preserved=True,
                   ordinary_entries_unchanged=True, legacy_image_unchanged=True,
                   stale_view_refused=True, kvm_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
