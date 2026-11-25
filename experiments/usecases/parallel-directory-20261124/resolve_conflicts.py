import json
import pathlib
import sys

# Resolve a `git merge-file --diff3` output to its `series-head` side.
#
# `update_stream.py` runs `git merge-file --stdout --diff3 -L image
# -L series-base -L series-head <image> <ancestor> <series>`, which writes:
#
#   <<<<<<< image
#   ...image side...
#   ||||||| series-base
#   ...ancestor...
#   =======
#   ...series-head side...
#   >>>>>>> series-head
#
# `series-head` is the pdirops branch, and its own .c files were written
# against its own headers (two-argument d_alloc_parallel, DCACHE_LOCK_WAITERS,
# dget_alias_ilocked). So the head side is the one the branch's sources need.
DIFF3 = ('<<<<<<< ', '||||||| ', '=======', '>>>>>>> ')


def resolve(text):
    lines = text.splitlines(keepends=True)
    if not any(line.startswith(DIFF3[0]) for line in lines):
        return text, 0
    out, i, n = [], 0, 0
    while i < len(lines):
        if not lines[i].startswith(DIFF3[0]):
            out.append(lines[i])
            i += 1
            continue
        i += 1
        while i < len(lines) and not lines[i].startswith(DIFF3[1]):
            i += 1
        i += 1
        while i < len(lines) and not lines[i].startswith(DIFF3[2]):
            i += 1
        i += 1
        while i < len(lines) and not lines[i].startswith(DIFF3[3]):
            out.append(lines[i])
            i += 1
        i += 1
        n += 1
    return ''.join(out), n


def main():
    stage = pathlib.Path(sys.argv[1])
    projection = json.loads((stage / 'projection.json').read_text())
    changed = 0
    for record in projection['source_rebase']['records']:
        if record['status'] != 'merge_conflict':
            continue
        path = pathlib.Path(record['source'])
        text, n = resolve(path.read_bytes().decode('utf-8', 'surrogateescape'))
        if n:
            path.write_bytes(text.encode('utf-8', 'surrogateescape'))
            changed += 1
            print(f'{path.name}: {n} conflict(s) resolved to series-head')
    print(f'resolved {changed} of '
          f'{sum(r["status"] == "merge_conflict" for r in projection["source_rebase"]["records"])}')


if __name__ == '__main__':
    main()