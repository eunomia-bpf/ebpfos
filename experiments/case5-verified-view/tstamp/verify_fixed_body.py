"""Check the spliced definition against the upstream patch's own hunk.

The fixed body in `timestamp_truncate.c` is hand-written, so this reads the
patch the fix shipped (`55a0c9100064`) and asserts that every line it adds is
present in our definition and every line it removes is absent. One hunk, one
function, no assumptions about the rest of the file.

    verify_fixed_body.py --patch 55a0c910...patch --definition timestamp_truncate.c
"""
import argparse
import json
from pathlib import Path


def hunk_lines(patch_text):
    """Lines of the hunk body only: the diffstat above it also starts with a space."""
    added, removed, context = [], [], []
    in_hunk = False
    for line in patch_text.splitlines():
        if line.startswith('@@'):
            in_hunk = True
            continue
        if not in_hunk or line.startswith(('+++', '---')):
            continue
        if line.startswith('+'):
            added.append(line[1:])
        elif line.startswith('-'):
            removed.append(line[1:])
        elif line.startswith(' '):
            context.append(line[1:])
    return added, removed, context


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--patch', type=Path, required=True)
    parser.add_argument('--definition', type=Path, required=True)
    args = parser.parse_args()
    added, removed, context = hunk_lines(args.patch.read_text())
    body = [line.rstrip() for line in args.definition.read_text().splitlines()]
    statements = [line for line in body if line.strip() and not
                  line.strip().startswith(('/*', '*', '*/'))]
    missing = [line for line in added if line.strip() and line.rstrip() not in body]
    stale = [line for line in removed if line.strip() and line.rstrip() in body]
    unkept = [line for line in context if line.strip() and line.rstrip() not in body]
    record = dict(patch=args.patch.name, added=len([l for l in added if l.strip()]),
                  removed=len([l for l in removed if l.strip()]),
                  missing_from_definition=missing, stale_from_patch=stale,
                  context_lost=unkept, definition_lines=len(statements),
                  matches_upstream_hunk=not (missing or stale or unkept))
    print(json.dumps(record, indent=1))
    raise SystemExit(0 if record['matches_upstream_hunk'] else 1)


if __name__ == '__main__':
    main()