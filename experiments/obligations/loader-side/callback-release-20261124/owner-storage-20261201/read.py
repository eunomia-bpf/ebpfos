"""Observe existing owner-storage adapters and retained ext4 package metadata."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from tools.aot.elf import ELF

TREE = Path('/workspaces/store/trees/edit-loop-native')
ENTRIES = TREE/'raw/ext4-native-runtime-inputs-2470/entries.json'
PRIOR = Path(__file__).resolve().parent.parent/'async-binding-20261201/results-2540-2541'
GROUPS = {
    'livepatch_shadow': ('klp_shadow_get', 'klp_shadow_get_or_alloc', 'klp_shadow_free'),
    'plt_request_handoff': ('ebpfos_task_rule_request', 'ebpfos_task_rule_put',
                            'ebpfos_task_rule_enter', 'ebpfos_task_rule_leave'),
    'explicit_owner': ('ebpfos_task_rule_decision', 'ebpfos_rule_decision_get',
                       'ebpfos_rule_decision_put', 'ebpfos_rule_cache_init_member',
                       'ebpfos_rule_cache_resolve', 'ebpfos_rule_cache_quiescent_inherit',
                       'ebpfos_rule_cache_destroy', 'ebpfos_rule_bind_view',
                       'kthread_use_mm', 'kthread_unuse_mm'),
}
# Bounded source quotations, with full-file digests; these are observations,
# not copied build inputs, a new adapter, or a load/publication check.
EXCERPTS = {
    'runtime/link/object_side.h': [(10, 27), (80, 100), (186, 230)],
    'tools/componentizer/migrate/object_fields.cpp': [(17, 35), (60, 81),
                                                     (277, 294), (333, 350)],
    'runtime/link/component_version.py': [(182, 205)],
    'runtime/link/image_link.c': [(646, 655)],
    'runtime/link/component_version.c': [(240, 249)],
    'tools/componentizer/migrate/side_fields.cpp': [(1, 3), (30, 49)],
    'kernel/include/linux/ebpfos_task_rule.h': [(11, 23)],
    'kernel/include/linux/ebpfos_rule_cache.h': [(20, 42)],
    'kernel/kernel/ebpfos/rule_tasks.c': [(35, 46)],
    'kernel/kernel/ebpfos/operations.c': [(510, 517), (554, 584)],
    'kernel/kernel/ebpfos/kernel_rule.c': [(223, 235)],
    'kernel/kernel/ebpfos/ptview.c': [(145, 150), (312, 322), (342, 355)],
    'kernel/fs/ext4/page-io.c': [(248, 270), (273, 319)],
}


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            result.update(block)
    return result.hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


def table(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def storage_counts(rows):
    unique = list({r['object']: r for r in rows}.values())
    return [dict(population=label, records=len(population),
        with_map_sections=sum(bool(r['map_sections']) for r in population),
        with_side_object_maps=sum(bool(r['side_object_maps']) for r in population),
        with_side_scalar_sections=sum(bool(r['side_scalar_sections']) for r in population),
        with_default_side_lookup_names=sum(bool(r['generated_side_functions']) for r in population),
        errors=sum(bool(r['error']) for r in population))
        for label, population in [('entry_positions', rows), ('unique_object_paths', unique)]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    entries = json.loads(ENTRIES.read_text())
    if args.dry_run:
        print(json.dumps(dict(entries=len(entries), objects_present=sum(
            Path(e['object']).is_file() for e in entries), images_present=[
            (TREE/'inputs'/(name+'.vmlinux')).is_file() for name in ('native', 'aot')],
            out=str(args.out), host_only=True, compilation=False)))
        return
    started = time.monotonic()
    args.out.mkdir(parents=True, exist_ok=True)
    sources = []
    for logical, ranges in EXCERPTS.items():
        path = ROOT/logical
        lines = path.read_text().splitlines()
        sources.append(dict(path=logical, sha256=digest(path), excerpts=[dict(
            first=first, last=last, text='\n'.join(lines[first-1:last]))
            for first, last in ranges]))
    write_json(args.out/'source-evidence.json', sources)
    configs = []
    for path in (TREE/'inputs/kernel.config', TREE/'build/.config'):
        lines = path.read_text().splitlines()
        for key in ('CONFIG_HAVE_LIVEPATCH', 'CONFIG_LIVEPATCH', 'CONFIG_EBPFOS_PLT',
                    'CONFIG_EBPFOS_PTVIEW', 'CONFIG_EBPFOS_AUTOBIND'):
            matches = [dict(line=i, text=line) for i, line in enumerate(lines, 1)
                       if line.startswith(key+'=') or line == '# '+key+' is not set']
            configs.append(dict(path=str(path), sha256=digest(path), key=key,
                                records=matches, absent=not matches))
    write_json(args.out/'configs.json', configs)
    symbols, images = [], []
    for name in ('native', 'aot'):
        prior = json.loads((PRIOR/name/'inputs.json').read_text())
        path = Path(prior['image'])
        elf = ELF(path, relocatable=False, load_data=False)
        functions = list(elf.functions())
        image_sha = digest(path)
        images.append(dict(image=name, path=str(path), sha256=image_sha,
                           prior_sha256=prior['sha256'], same_as_2540_2541=image_sha == prior['sha256']))
        for group, names in GROUPS.items():
            for target in names:
                matches = [f for f in functions if f[1] == target]
                symbols.append(dict(image=name, group=group, function=target,
                    exact_func_symbols=len(matches), addresses=';'.join(hex(f[3]) for f in matches),
                    sizes=';'.join(str(f[4]) for f in matches)))
    table(args.out/'image-symbols.csv', symbols)
    write_json(args.out/'images.json', images)
    rows = []
    for entry in entries:
        row = dict(target=entry['target'], program=entry['program'], object=entry['object'],
                   packed_sha256='', map_sections='', map_symbols='', side_object_maps='',
                   side_scalar_sections='', generated_side_functions='', error='')
        try:
            path = Path(entry['object'])
            row['packed_sha256'] = digest(path)
            elf = ELF(path, machine=247, load_data=False)
            maps = {i for i, s in enumerate(elf.sections) if s.name in ('.maps', 'maps')}
            defined = [elf.symbol_name(s) for i, s in enumerate(elf.symbols)
                       if elf.symbol_sections[i] in maps and s[1] & 15 == 1]
            row.update(map_sections=';'.join(elf.sections[i].name for i in sorted(maps)),
                       map_symbols=';'.join(defined), side_object_maps=';'.join(
                           name for name in defined if name.startswith('__side_objects_')),
                       side_scalar_sections=';'.join(s.name for s in elf.sections
                                                    if s.name.startswith('.data.side.')),
                       generated_side_functions=';'.join(f[1] for f in elf.functions()
                                                        if f[1].startswith('__side_lookup_')))
        except Exception as error:
            row['error'] = type(error).__name__+': '+str(error)
        rows.append(row)
    table(args.out/'package-storage.csv', rows)
    table(args.out/'storage-counts.csv', storage_counts(rows))
    summary = dict(entries_manifest=str(ENTRIES), entries_sha256=digest(ENTRIES),
        entries=len(rows), errors=sum(bool(r['error']) for r in rows),
        unique_objects=len({r['object'] for r in rows}),
        storage_counts=storage_counts(rows),
        image_groups=[dict(image=name, group=group, requested=len(names),
            exact_func_symbols=sum(r['exact_func_symbols'] for r in symbols
                                   if r['image'] == name and r['group'] == group))
            for name in ('native', 'aot') for group, names in GROUPS.items()],
        images_match_prior=all(r['same_as_2540_2541'] for r in images),
        elapsed_seconds=time.monotonic()-started, host_only=True, new_guest=False,
        compilation=dict(CC=0, LD=0, AR=0),
        scope='Exact selected FUNC symbols and named ELF storage conventions, plus bounded source contracts. '
              'No callback execution, object ownership, indirect integration, publication or retirement proof.')
    write_json(args.out/'summary.json', summary)
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
