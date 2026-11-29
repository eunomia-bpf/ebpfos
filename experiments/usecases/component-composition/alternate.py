"""Build one holder's version from a neighbouring release's own implementation.

For every holder function whose definition differs in the neighbouring
release, the release's definition text is spliced into the image's own copy
of the holder's source file, at the definition's own span. Everything else in
the file stays the image's, so the version is compiled against the image's
headers: a definition that needs a field or helper the image does not have
fails to compile, which is the layout check.

The spliced file goes through the existing proposal path (runtime.link.
source_proposal, the tree's own Kbuild recipe and pass groups) and the
existing packaging step, so a version is ordinary prepared entries. No
wrapper, call site, annotation or admission rule is added.

usage: alternate.py --tree T --holder ID --release v7.2-rc7 --scope components-view --out DIR
"""
import argparse
import csv
import json
import os
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.aot.outputs import write_if_changed  # noqa: E402

NAME = re.compile(r'(?<![\w.>])([A-Za-z_]\w*)\s*\(')
NOT_A_DEFINITION = ('return', 'if', 'while', 'for', 'switch', 'case', 'sizeof')


def scan(text):
    """Definition spans of one C file, as (name, start, end) in the original text.

    Comments, literals and preprocessor lines are skipped in place, so the
    offsets index the file a reader sees. A name defined twice under #ifdef
    yields two spans in order.
    """
    code = list(text)
    index, end, masked = 0, len(text), []
    directives = []
    while index < end:
        two = text[index:index+2]
        if two == '/*':
            close = text.find('*/', index+2)
            close = end if close < 0 else close+2
            masked.append((index, close))
            index = close
        elif two == '//':
            close = text.find('\n', index)
            index = end if close < 0 else close
            masked.append((index-1, index))
        elif text[index] == '#' and (index == 0 or text[index-1] == '\n'):
            close = index
            while close < end and text[close] != '\n':
                close += 2 if text[close] == '\\' else 1
            masked.append((index, close))
            directives.append((index, close))
            index = close
        elif text[index] in '"\'':
            quote, close = text[index], index+1
            while close < end and text[close] != quote:
                close += 2 if text[close] == '\\' else 1
            close += 1
            masked.append((index, close))
            index = close
        else:
            index += 1
    for start, close in masked:
        for position in range(start, min(close, end)):
            if code[position] != '\n':
                code[position] = ' '
    code = ''.join(code)
    found, position = [], 0
    while True:
        match = NAME.search(code, position)
        if not match:
            break
        depth, index = 0, match.end()-1
        while index < end:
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
        head = max(code.rfind(';', 0, match.start()), code.rfind('}', 0, match.start()),
                   code.rfind('{', 0, match.start()))
        # With no preceding statement or brace, head is -1 and the span would
        # begin at the file's first byte, swallowing a licence header,
        # comments and includes. Start at the definition's own text instead:
        # the last blank line before the declarator.
        start_of_head = head + 1
        if head < 0:
            # Start at the newline before the declarator, so the span keeps
            # the blank line that separates it from the previous definition.
            blank = code.rfind('\n\n', 0, match.start())
            start_of_head = blank + 1 if blank >= 0 else 0
        # Directives between the previous body and this declaration belong
        # to the surrounding translation unit, not to the replaced body.
        start_of_head = max([start_of_head, *[close+1 for start, close in directives
            if start >= start_of_head and close < match.start()]])
        prefix = code[start_of_head:match.start()]
        if (';' in code[index:brace] or not prefix.strip()
                or any(word in prefix.split() for word in NOT_A_DEFINITION)
                or '=' in code[match.end():index]):
            position = match.end()
            continue
        depth, close = 0, brace
        while close < end:
            if code[close] == '{':
                depth += 1
            elif code[close] == '}':
                depth -= 1
                if not depth:
                    break
            close += 1
        found.append((match.group(1), start_of_head, close+1))
        position = close+1
    return found


def kernel_clone(kernel):
    """The git repository that carries the release tags.

    A queued job runs in a frozen snapshot whose `kernel` is a plain copy of
    the sources with no `.git`, so the tags are unreachable from there. The
    repository's own submodule clone is the same kernel upstream and is a git
    repository, so a directory without one resolves to it.
    """
    for candidate in (Path(kernel), ROOT/'kernel',
                      Path('/workspaces/repository/kernel')):
        if (candidate/'.git').exists():
            return candidate
    raise SystemExit(f'no git clone of the kernel below {kernel}')


def release_text(kernel, release, path):
    # Tagged releases are usually absent from the blob:none submodule, so an
    # unguarded show would lazy-fetch a pack just to read one file.
    result = subprocess.run(['git', '-C', str(kernel_clone(kernel)),
                             'show', release+':'+path],
                            capture_output=True, text=True,
                            env=dict(os.environ, GIT_NO_LAZY_FETCH='1'))
    if result.returncode:
        raise SystemExit(f'{release} does not carry {path}: {result.stderr.strip()}')
    return result.stdout


def splice(image_text, release_source, names, whole=False, preserve_lines=False):
    """Replace the image's definitions of these names with the release's own.

    Only definitions that actually differ are replaced, unless `whole` asks
    for the whole closure: then every definition the release carries is
    spliced in, so the version differs across the closure rather than at one
    definition (operator, 2026-11-12: a version must differ across the whole
    closure). A name whose image and release definitions are identical, or
    that only the image defines, keeps the image's text; one only the release
    defines is reported missing so no definition is ever invented.
    """
    spans = scan(image_text)
    other = scan(release_source)
    replaced, missing, edits = [], [], []
    for name in names:
        mine = [span for span in spans if span[0] == name]
        theirs = [span for span in other if span[0] == name]
        if not mine or not theirs:
            missing.append(name)
            continue
        if len(mine) != len(theirs):
            # Different numbers of #ifdef parts: pairing them in file order
            # would attach the wrong branch, so keep the image's text.
            missing.append(name)
            continue
        for (_, start, end), (_, begin, close) in zip(mine, theirs):
            if whole or image_text[start:end] != release_source[begin:close]:
                edits.append((start, end, release_source[begin:close]))
                replaced.append(name)
    for start, end, text in sorted(edits, reverse=True):
        if preserve_lines and text.count('\n') != image_text[start:end].count('\n'):
            # Kernel initcall names include __LINE__. A changed body must not
            # rename an unchanged macro-generated entry later in this file.
            text += '\n#line '+str(image_text.count('\n', 0, end)+1)+'\n'
        image_text = image_text[:start]+text+image_text[end:]
    return image_text, sorted(set(replaced)), sorted(set(missing))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--holder', required=True)
    parser.add_argument('--release', required=True)
    parser.add_argument('--scope', default='components-view')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT/'kernel')
    parser.add_argument('--whole-closure', action='store_true',
                        help='splice every definition of the closure, not only the differing ones')
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    inputs = tree/'inputs'/args.scope
    row = next(row for row in csv.DictReader((inputs/'components.csv').open())
               if row['id'] == args.holder)
    holders = json.loads(row['holder_functions'])
    sources = {line['function']: line['file'].replace('/ebpfos/source/', '')
               for line in csv.DictReader((inputs/'function-sources.csv').open())
               if line['function'] in holders}
    out.mkdir(parents=True, exist_ok=True)
    from runtime.link.source_proposal import prepare as compile_proposal
    from runtime.link.image import prepare as prepare_image
    from tools.aot.frames import frames

    rows, packages, scored = [], {}, []
    for path in sorted(set(sources.values())):
        names = sorted(name for name in holders if sources[name] == path)
        original = (tree/'kernel'/path).read_text()
        updated, replaced, missing = splice(original, release_text(args.kernel, args.release, path), names,
                                            whole=args.whole_closure)
        candidate = out/'source'/path
        candidate.parent.mkdir(parents=True, exist_ok=True)
        write_if_changed(candidate, updated)
        overlay = out/('overlay-'+Path(path).name+'.json')
        write_if_changed(overlay, json.dumps(dict(version=0, roots=[dict(type='file',
            name=str(tree/'kernel'/path), **{'external-contents': str(candidate)})])))
        recipe = Path(path).parent/('.'+Path(path).with_suffix('.o').name+'.cmd')
        work = out/Path(path).with_suffix('')
        entries = compile_proposal(tree, recipe, names, work, overlay=overlay)
        prepare_image([{**entry, 'tier': 'verified'} for entry in entries], work/'package')
        packages.update({Path(name).name: str(value) for name, value
                         in json.loads((work/'package/files.json').read_text()).items()})
        after_spans, before_spans = scan(updated), scan(original)
        for entry in entries:
            name = entry['function']
            after = [span for span in after_spans if span[0] == name]
            before = [span for span in before_spans if span[0] == name]
            changed = bool(after and before and updated[after[0][1]:after[0][2]]
                           != original[before[0][1]:before[0][2]])
            scored.append(dict(function=name, source_file=path, definition_changed=changed,
                                definition_bytes=sum(end-start for _, start, end in after),
                                image_definition_bytes=sum(end-start for _, start, end in before)))
            rows.append(dict(holder=args.holder, release=args.release, source_file=path,
                             function=entry['function'], unit=Path(entry['object']).parent.name,
                             tier=entry['tier'], replaced=';'.join(sorted(set(replaced))),
                             missing=';'.join(sorted(set(missing))),
                             object=str(entry['object']), package=str(work/'package')))
    with (out/'definitions.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(scored[0]))
        writer.writeheader()
        writer.writerows(scored)
    (out/'files.json').write_text(json.dumps(packages, indent=2)+chr(10))
    with (out/'versions.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = dict(holder=args.holder, release=args.release, scope=args.scope,
                   functions=[row['function'] for row in rows],
                   replaced=sorted({name for row in rows for name in row['replaced'].split(';') if name}),
                   missing=sorted({name for row in rows for name in row['missing'].split(';') if name}),
                   definitions_changed=sum(row['definition_changed'] for row in scored),
                   definitions=';'.join(row['function'] for row in scored if row['definition_changed']),
                   files=str(out/'files.json'), versions=str(out/'versions.csv'))
    (out/'alternate.json').write_text(json.dumps(summary, indent=2)+chr(10))
    print(json.dumps(summary))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
