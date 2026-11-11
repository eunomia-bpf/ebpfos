"""List eligible holders whose own function bodies differ in a neighbouring release.

The comparison is exact and name-free: each holder's recorded source file is
read from the image and from a neighbouring release, every function
definition in it is cut out once by one syntactic pass, comments and
whitespace are dropped, and the definitions of that holder's own functions
are compared. The image's component membership selects what is compared; no
diff hunk, line number or function list does.

The image's own source, not the release tag it derives from, is the
baseline: this kernel carries patches (an `.open` method added to
`zero_fops`, an operations-table resolve in `d_flags_for_inode`), so a
comparison against the tag hides a holder whose release body differs from
the code the image actually runs. `versions.py` splices into the image's
file for the same reason.

A candidate is only a candidate: its source must still compile against the
image's own headers, which is what establishes that its layout matches.

usage: relatives.py --tree T --scope components --releases v7.1.7 [v7.1 ...] --out DIR
"""
import argparse
import csv
import json
import re
import subprocess
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

CLASSES = (('/fs/', 'file_systems'), ('/net/', 'network'), ('/drivers/', 'drivers'),
           ('/kernel/sched/', 'scheduler'))
CALL = re.compile(r'(?<![\w.>])([A-Za-z_]\w*)\s*\(')
NOT_A_DEFINITION = ('return', 'if', 'while', 'for', 'switch', 'case', 'sizeof')


def strip(text):
    """Drop preprocessor lines, comments and literal contents, so only code remains."""
    # Preprocessor lines carry no definition text and would otherwise attach
    # their includes to whichever function follows them.
    text = re.sub(r'(?m)^\s*#.*$', '', text)
    out, index, end = [], 0, len(text)
    while index < end:
        two = text[index:index+2]
        if two == '/*':
            close = text.find('*/', index+2)
            index = end if close < 0 else close+2
            out.append(' ')
        elif two == '//':
            close = text.find('\n', index)
            index = end if close < 0 else close
        elif text[index] in '"\'':
            quote, index = text[index], index+1
            while index < end and text[index] != quote:
                index += 2 if text[index] == '\\' else 1
            index += 1
            out.append('""')
        else:
            out.append(text[index])
            index += 1
    return re.sub(r'\s+', ' ', ''.join(out))


def definitions(code):
    """Every function definition in already stripped code, in one pass."""
    found, position = {}, 0
    while True:
        match = CALL.search(code, position)
        if not match:
            break
        depth, index = 0, match.end()-1
        while index < len(code):
            if code[index] == '(':
                depth += 1
            elif code[index] == ')':
                depth -= 1
                if not depth:
                    break
            index += 1
        brace = code.find('{', index)
        if brace < 0:
            break
        # A call is not a definition; a definition's head holds no statement.
        head = max(code.rfind(';', 0, match.start()), code.rfind('}', 0, match.start()),
                   code.rfind('{', 0, match.start()))
        prefix = code[head+1:match.start()]
        if (';' in code[index:brace] or not prefix.strip()
                or any(word in prefix.split() for word in NOT_A_DEFINITION)):
            position = match.end()
            continue
        depth, end = 0, brace
        while end < len(code):
            if code[end] == '{':
                depth += 1
            elif code[end] == '}':
                depth -= 1
                if not depth:
                    break
            end += 1
        found.setdefault(match.group(1), []).append(code[head+1:end+1].strip())
        position = end+1
    return found


def holder_class(files):
    groups = {next((name for path, name in CLASSES if path in '/'+file), 'other') if file
              else 'unknown' for file in files}
    return groups.pop() if len(groups) == 1 else 'mixed'


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--scope', default='components')
    parser.add_argument('--image-release', default='v7.1.8',
                        help='the release the image derives from; used only for a file '
                             'the tree does not carry')
    parser.add_argument('--releases', nargs='+', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT/'kernel')
    parser.add_argument('--reach', type=Path,
                        help='reach.csv: compare only holders the application reached')
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    inputs = tree/'inputs'/args.scope
    sources = {row['function']: row['file'].replace('/ebpfos/source/', '')
               for row in csv.DictReader((inputs/'function-sources.csv').open())}
    eligible = [row for row in csv.DictReader((inputs/'components.csv').open())
                if row['replaceable'] == 'True']
    if args.reach:
        reached = {row['holder'] for row in csv.DictReader(open(args.reach))
                   if int(row['reached_entries'] or 0) > 0}
        eligible = [row for row in eligible if row['id'] in reached]
    by_file = {}
    for row in eligible:
        for name in json.loads(row['holder_functions']):
            if sources.get(name):
                by_file.setdefault(sources[name], set()).add(name)

    def show(release, path):
        result = subprocess.run(['git', '-C', str(args.kernel), 'show', release+':'+path],
                                capture_output=True, text=True)
        return strip(result.stdout) if result.returncode == 0 else None

    def image(path):
        """The source the image compiles: its own file, patched or not."""
        source = tree/'kernel'/path
        return strip(source.read_text()) if source.is_file() else show(args.image_release, path)

    baseline = {}
    for path in sorted(by_file):
        code = image(path)
        baseline[path] = (definitions(code) if code else {}, code)
    rows = []
    for release in args.releases:
        changed = {}
        for path in sorted(by_file):
            code = show(release, path)
            if code is None:
                continue
            before, after = baseline[path][0], definitions(code)
            for name in by_file[path]:
                old, new = before.get(name), after.get(name)
                # A definition only the release carries (or its twin has a
                # different number of #ifdef parts) is not a changed
                # implementation: it has no counterpart text to differ from.
                if old and new and old != new:
                    changed[name] = dict(definition_before=old, definition_after=new)
        for row in eligible:
            holders = json.loads(row['holder_functions'])
            hit = [name for name in holders if name in changed]
            if not hit:
                continue
            rows.append(dict(holder=row['id'], kind=row['kind'], release=release,
                             family=holder_class([sources.get(name, '') for name in holders]),
                             members=int(row['members']), entry_points=int(row['entry_points']),
                             changed=len(hit), holders=len(holders),
                             functions=';'.join(sorted(hit)),
                             files=';'.join(sorted({sources[name] for name in hit if sources.get(name)}))))
    rows.sort(key=lambda row: (row['family'], -row['changed'], -row['members'], row['holder']))
    with (out/'relatives.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else ['holder'])
        writer.writeheader()
        writer.writerows(rows)
    # Files whose image source carries a project patch, so the count records
    # why a comparison against the tag alone would have missed a holder.
    print(json.dumps(dict(image=args.image_release, releases=args.releases,
                          files=len(by_file), patched=sum(
                              image(path) != show(args.image_release, path) for path in by_file),
                          functions=sum(map(len, by_file.values())), rows=len(rows),
                          by_family={family: sum(row['family'] == family for row in rows)
                                     for family in sorted({row['family'] for row in rows})})))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
