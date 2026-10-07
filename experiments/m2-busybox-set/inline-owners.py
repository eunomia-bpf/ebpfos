#!/usr/bin/env python3
"""Invoke a read-only LLVM scope census and report known containing functions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shlex
import subprocess
import os
from canonical import digest, selection

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / '.build/m2-idiom-census/inline-owners.so'


def build():
    PLUGIN.parent.mkdir(parents=True, exist_ok=True)
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
         '--libs', 'core', 'passes', 'support'], text=True))
    return ['clang++-18', '-shared', '-fPIC',
            str(ROOT/'tools/componentizer/idioms/inline_owners.cpp'),
            *flags, '-std=c++17', '-o', str(PLUGIN)]


def join(data, structure):
    # Metadata identities remain distinct even when two static names coincide.
    units = {f['function']: f['unit_file'] for f in structure['functions']}
    rows = []
    for source in data['sources']:
        groups = sorted({units.get(o['function'], '<unmapped>') for o in source['owners']})
        rows.append({**source, 'owner_groups': groups})
    owners = {o['function'] for s in rows for o in s['owners']}
    labels = Counter(s['linkage_name'] or s['name'] for s in rows)
    return {**data, 'sources': rows,
            'known_owner_functions': len(owners),
            'known_owner_groups': len({units.get(n, '<unmapped>') for n in owners}),
            'source_owner_pairs': sum(len(s['owners']) for s in rows),
            'sources_in_multiple_owners': sum(len(s['owners']) > 1 for s in rows),
            'sources_in_multiple_groups': sum(len(s['owner_groups']) > 1 for s in rows),
            'sources_without_same_scope_definition': sum(not s['scope_definition_functions'] for s in rows),
            'repeated_display_names': sorted(n for n, count in labels.items() if count > 1),
            'unmapped_owners': sorted(owners - units.keys())}


def markdown(data, raw):
    lines = ['# Known inlined function owners', '',
        'Read-only LLVM18 analysis of the original minimal BusyBox linked IR '
        '(`20261006-2d3e88d9f`). No code generation, execution or admission claim.', '',
        '## Observations', '',
        '| Quantity | Count |', '| --- | ---: |',
        f"| Defined containing functions | {len(data['functions']):,} |",
        f"| Non-debug IR instructions | {data['instructions']:,} |",
        f"| Instructions with an inline location chain | {data['with_inline_chain']:,} |",
        f"| Instructions without a debug location | {data['without_location']:,} |",
        f"| Inline source scope records | {len(data['sources']):,} |",
        f"| Known source / containing-function pairs | {data['source_owner_pairs']:,} |",
        f"| Containing functions / source groups | {data['known_owner_functions']:,} / {data['known_owner_groups']:,} |",
        f"| Source scopes in multiple functions / groups | {data['sources_in_multiple_owners']:,} / {data['sources_in_multiple_groups']:,} |",
        f"| Source scopes without a same-metadata standalone definition | {data['sources_without_same_scope_definition']:,} |",
        f"| Repeated display names | {len(data['repeated_display_names']):,} |",
        f"| Unnamed inline scope occurrences | {data['unnamed_inline_scopes']:,} |",
        f"| Instructions whose outer scope differs from the containing definition | {data['outer_scope_mismatch']:,} |",
        f"| Unmapped containing functions | {len(data['unmapped_owners']):,} |", '',
        'The pass visits every non-debug instruction and every level of its '
        '`DILocation::getInlinedAt()` chain. A containing function is counted once '
        'per source scope; an instruction is counted once for that source even '
        'when recursive inline scopes repeat. Depth ranges retain the recursion. '
        'Nested source scopes all belong to the final containing LLVM function.', '',
        'Identity is a distinct DISubprogram record, with file, line, compilation '
        'unit and optional linkage name preserved. Equal display names are not '
        'merged. A standalone definition is associated only by the same metadata '
        'record, never by an unqualified name match. Cloned or duplicated metadata '
        'may split one logical source function across rows. These rows must be '
        'resolved with compiler lineage before an update; neither a name nor a '
        'metadata record defines an ELF admission identity.', '',
        '## Widest observed inline attribution', '',
        '| Source scope (file:line; record) | Containing functions | Source groups | Attributed instructions |',
        '| --- | ---: | ---: | ---: |']
    for row in sorted(data['sources'], key=lambda s: (-len(s['owners']), s['file'], s['line'], s['id']))[:20]:
        label = row['linkage_name'] or row['name']
        lines.append(f"| `{label}` ({row['file']}:{row['line']}; {row['id']}) | "
                     f"{len(row['owners']):,} | {len(row['owner_groups']):,} | "
                     f"{sum(o['instructions'] for o in row['owners']):,} |")
    lines += ['', '## Tree and constructor observations', '',
        '| Source scope | Containing functions | Source groups | Same-scope standalone definitions |',
        '| --- | ---: | ---: | --- |']
    for row in data['sources']:
        label = row['linkage_name'] or row['name']
        if label in ('rb_first_postorder', 'rb_next_postorder', 'rb_parent', 'rb_left_deepest_node',
                     '__init_waitqueue_head', '__init_swait_queue_head'):
            definitions = ', '.join(f'`{n}`' for n in row['scope_definition_functions']) or 'None observed'
            lines.append(f"| `{label}` ({row['file']}:{row['line']}; {row['id']}) | "
                         f"{len(row['owners'])} | {len(row['owner_groups'])} | {definitions} |")
    lines += ['', 'The first-postorder scopes are observed in `__is_local_mountpoint`, '
        '`__reset_stat_session`, `bpf_rb_root_free` and `mount_too_revealing`; '
        'successor scopes occur in `__reset_stat_session` and `bpf_rb_root_free`. '
        'Queue-constructor owners include `alloc_pipe_info` and `alloc_tty_struct` '
        'for wait queues, plus wait/work/CPU/RCU helpers for swait queues. The raw '
        'inventory retains every name. These original owners are separate from '
        'the later pilot-driver inlining documented by U and V.']
    lines += ['', '## Switching obligation and limits', '',
        'A change to a source function requires replacement and drain of every '
        'compiled owner that contains its code. Patchable root entries and frames '
        'named after that source function do not cover its inlined copies. The '
        'type-update set must include those owners and their old continuations too. '
        'The observed owners are positive obligations, never a complete update set.', '',
        'Missing or optimized-away locations cannot prove absence. Even zero '
        'missing locations would not establish complete lineage, layout use, '
        'call paths, live frames or quiescence. This original-IR census does not '
        'include later BPF optimization/inlining. A future component build must '
        'retain compiler lineage through those transformations. The source-group '
        'join is the existing compilation-unit diagnostic, not a permission '
        'boundary. Instruction counts are static attribution counts, not executed '
        'calls; they cannot correct the recorded ftrace cross-group rate.', '',
        'No source body, handled idiom, complete subsystem or KVM switch is added. '
        '[STATUS.md](STATUS.md) retains the current admitted caller scopes. '
        'The actual switching test still requires a complete admitted subsystem '
        'and compiled migration/reference/drain/publication/handover closures.', '',
        f'Raw: `results/{raw.name}.tar.gz`. Every source/owner pair, depth range '
        'and containing-function omission count is retained in `inline-owners.json`. '
        'The structure join references the recorded source-object census; no '
        'overwritten vmlinux is used.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--structure', type=Path, required=True)
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    raw = args.out.resolve(); raw.mkdir(parents=True, exist_ok=True)
    manifest, _ = selection(); ir = Path(manifest['ir'])
    if digest(ir) != manifest['ir_sha256']:
        raise SystemExit('canonical IR changed; cannot measure its inline owners')
    commands = [build(), ['opt-18', '-load-pass-plugin='+str(PLUGIN),
        '-passes=ebpfos-inline-owner-census', '-disable-output', str(ir)]]
    (raw/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
    (raw/'canonical.json').write_text(json.dumps(manifest, indent=2)+'\n')
    (raw/'structure-input.json').write_text(json.dumps({
        'path': str(args.structure), 'sha256': digest(args.structure)}, indent=2)+'\n')
    for index, command in enumerate(commands):
        with (raw/('build.log' if index == 0 else 'census.log')).open('w') as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT,
                env={**os.environ, 'EBPFOS_INLINE_OWNERS_OUT':str(raw/'inline-scopes.json')})
    data = join(json.loads((raw/'inline-scopes.json').read_text()),
                json.loads(args.structure.read_text()))
    (raw/'inline-owners.json').write_text(json.dumps(data, indent=2)+'\n')
    report = markdown(data, raw)
    (raw/'INLINE-OWNERS.md').write_text(report)
    if args.publish: Path(__file__).with_name('INLINE-OWNERS.md').write_text(report)
    print(json.dumps({key: data[key] for key in (
        'instructions','without_location','with_inline_chain','source_owner_pairs',
        'known_owner_functions','sources_in_multiple_groups')}))


if __name__ == '__main__': main()
