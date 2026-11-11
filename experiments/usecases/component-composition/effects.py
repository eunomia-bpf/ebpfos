"""Do a component's two bodies write the same fields of the objects they share?

The claim requires co-running versions of one component to agree on a shared
object's field meaning. A cheap, exact part of that obligation is the set of
fields each body writes: if one version stores a field the other leaves
alone, the objects the two versions touch can disagree at run time.

The check is static and name-free. For each component in a `pair.json`, it
reads both version sources as compiled, cuts the holder's own definition out
with the same scan the splice uses, and compares the fields each definition
stores through `->`. A field the release body writes and the image's does not
(or the reverse) is reported with which side writes it.

This is not a proof of effect equivalence: two bodies can write the same
fields with different values. It catches the one failure the composition
claim is most exposed to, an uninitialized or stale shared field, and it says
so rather than claiming the full obligation.

usage: effects.py --pair DIR/pair.json [--out DIR]
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from alternate import scan  # noqa: E402

# A store through a pointer: `x->field =`, or a compound assignment. The
# lookahead keeps `==` and `<=` out.
STORE = re.compile(r'->\s*(\w+)\s*(?:[-+*/%|&^]?=)(?!=)')


def definition(label, holder):
    """The holder's own definition text in one compiled version."""
    source = label/'source'
    for path in sorted(source.rglob('*.c')) if source.is_dir() else ():
        text = path.read_text(errors='replace')
        spans = [span for span in scan(text) if span[0] == holder]
        if spans:
            return '\n'.join(text[start:end] for _, start, end in spans)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--pair', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    pair = json.loads(args.pair.read_text())
    components = pair.get('components') or [pair]
    rows, differing = [], 0
    for component in components:
        holder = component['holder'].split(':', 1)[1]
        written = {}
        for version in component['versions']:
            text = definition(Path(version['candidate']), holder)
            written[version['release']] = (set(STORE.findall(text)) if text else None)
        missing = [name for name, fields in written.items() if fields is None]
        if missing:
            rows.append(dict(holder=component['holder'], agree='', fields='',
                             only_in='', missing=';'.join(missing)))
            continue
        names = list(written)
        union = set().union(*written.values())
        # Which side writes each field; a field every side writes agrees.
        only = {field: [name for name in names if field in written[name]]
                for field in sorted(union)
                if len([name for name in names if field in written[name]]) != len(names)}
        if only:
            differing += 1
        rows.append(dict(holder=component['holder'], agree=str(not only).lower(),
                         fields=';'.join(sorted(union)),
                         only_in=';'.join(f'{field}@{",".join(who)}'
                                          for field, who in only.items()),
                         missing=''))
    result = dict(pair=str(args.pair), components=len(components), differing=differing,
                  rows=rows)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out/'effects.json').write_text(json.dumps(result, indent=2)+chr(10))
    print(json.dumps(dict(components=len(components), differing=differing,
                          rows=[row for row in rows if row['agree'] != 'true'])))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())