"""Count Source units whose bytes change when only a header's debug metadata changes.

The tree's linked IR is modified the way NOHASH's kernel commit e07129776
changed include/linux/bpf.h for debug metadata: debug nodes declared there
after line 1099 move up 15 lines, and every bpf_prog_aux definition loses its
last member. Each units tool extracts every unit from the original and the
modified IR, and the units whose bytes differ are counted (operator,
2026-11-07: "13038 个单元变化这个要先修").

usage: python3 experiments/edit-loop/unit_churn.py TREE OUT TOOL...
A TOOL may carry options after its path, as one argument: 'units --debug-type-depth=3'.
"""
import argparse
import filecmp
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.aot.lower_stage import runner


def modify(original, modified):
    text = modified.with_suffix('.ll')
    subprocess.run(['llvm-dis-18', str(original), '-o', str(text)], check=True)
    lines = text.read_text().splitlines(keepends=True)
    files = {match.group(1) for line in lines
             if (match := re.match(r'(![0-9]+) = !DIFile\(filename: "[^"]*linux/bpf\.h"', line))}
    records, moved = set(), 0
    for number, line in enumerate(lines):
        match = re.search(r'file: (![0-9]+), line: ([0-9]+)', line)
        if match and match.group(1) in files and int(match.group(2)) > 1099:
            lines[number] = line[:match.start(2)] + str(int(match.group(2)) - 15) + line[match.end(2):]
            moved += 1
        if 'name: "bpf_prog_aux"' in line and 'elements: !' in line:
            records.add(re.search(r'elements: (![0-9]+)', line).group(1))
    for number, line in enumerate(lines):
        head = line.split(' = ', 1)[0]
        if head in records:
            members = re.findall(r'![0-9]+', line.split(' = ', 1)[1])
            lines[number] = head + ' = !{' + ', '.join(members[:-1]) + '}\n'
    text.write_text(''.join(lines))
    subprocess.run(['llvm-as-18', str(text), '-o', str(modified)], check=True)
    text.unlink()
    return dict(bpf_h_files=len(files), moved_lines=moved, bpf_prog_aux_records=len(records))


def extract(tool, module, out, environment, jobs):
    out.mkdir(parents=True, exist_ok=True)
    with (out/'extract.log').open('w') as log:
        subprocess.run([*str(tool).split(), '--input', str(module), '--out', str(out), '--native-pointer-results',
                        '--jobs', str(jobs), '--source-module-index', '0'],
                       stdout=subprocess.DEVNULL, stderr=log, env=environment, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('tools', nargs='+')
    parser.add_argument('--jobs', type=int, default=8)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    original = args.tree/'inputs/linked-ir.bc'
    modified = args.out/'linked-ir.modified.bc'
    report = dict(modification=modify(original, modified))
    environment = runner(args.tree, args.tree/'inputs/native.vmlinux').environment()
    for number, tool in enumerate(args.tools):
        label = f'tool{number}'
        for name, module in (('original', original), ('modified', modified)):
            extract(tool, module, args.out/label/name, environment, args.jobs)
        before, after = args.out/label/'original', args.out/label/'modified'
        units = sorted(path.name for path in before.glob('*.bc'))
        changed = [name for name in units
                   if not (after/name).is_file() or not filecmp.cmp(before/name, after/name, shallow=False)]
        report[label] = dict(tool=str(tool), units=len(units), changed=len(changed), sample=changed[:20])
        print(json.dumps({label: report[label]}), flush=True)
    (args.out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report['modification']))


if __name__ == '__main__':
    main()
