"""Read retained per-root JIT/BTF membership; never load or accept a version."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

from runtime.measure.native_trace import serial_json_record


ROOTS = ('ext4_alloc_inode', 'ext4_destroy_inode')


def source_name(name):
    # Producer spelling: tools/componentizer/whole_kernel/btf_function_names.h.
    return bytes.fromhex(name[9:]).decode() if name.startswith('__wk_btf_') else name


def table(path, rows, fields):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, default=Path.cwd())
    parser.add_argument('--out', type=Path, default=Path(__file__).parent)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    repo = args.repository.resolve()
    census = repo / 'experiments/obligations/loader-side/callback-release-20261124/ir-use-census-20261130/full-2519'
    modules = list(csv.DictReader((census / 'ir-modules.csv').open()))
    module = next(row for row in modules if ROOTS[0] in row['targets'].split(';'))
    source = census / f"ir-{int(module['module']):04d}-uses.jsonl.gz"
    applications = repo / 'experiments/final-real-applications/component-within-boot-20261123'
    inputs = [census / 'ir-modules.csv', source]
    arms = []
    for image, job in [('native', 2520), ('aot', 2523)]:
        base = applications / f'ext4-{image}-{job}'
        serial = base / f'{image}-guest-serial.log.gz'
        retention = base / f'{image}-candidate-retention.csv'
        inputs.extend([serial, retention])
        arms.append((image, job, serial, retention))
    if args.dry_run:
        print(json.dumps(dict(inputs=[str(p.relative_to(repo)) for p in inputs],
                              present=sum(p.is_file() for p in inputs),
                              guest=False, compilation=False, report_only=True)))
        return

    args.out.mkdir(parents=True, exist_ok=True)
    edges = [json.loads(line) for line in gzip.open(source, 'rt')]
    transported = [dict(source_edge=i, **edge) for i, edge in enumerate(edges)
                   if edge['storing_function']]
    snapshots, functions, joins, original_records, observations = [], [], [], [], []
    arm_summaries = []
    for image, job, serial, retention in arms:
        retained = {int(r['program_id']): r for r in csv.DictReader(retention.open())}
        records = []
        with gzip.open(serial, 'rt', errors='replace') as stream:
            for physical_line, line in enumerate(stream, 1):
                if 'LOADER_JIT_FUNCTIONS\t' not in line:
                    continue
                # Preserve complete metadata followed by a trace on the same line.
                value, suffix = serial_json_record(line, 'LOADER_JIT_FUNCTIONS\t')
                if value['program_name'] not in ROOTS:
                    continue
                original_records.append(dict(image=image, job=job, physical_line=physical_line,
                                             metadata=value, suffix=suffix))
                names = {}
                for item in value['functions']:
                    try:
                        name = source_name(item['function'])
                    except (ValueError, UnicodeError) as error:
                        observations.append(dict(image=image, physical_line=physical_line,
                                                 function=item['function'], error=str(error)))
                        name = item['function']
                    if name in names:
                        observations.append(dict(image=image, physical_line=physical_line,
                                                 duplicate_source_name=name))
                    names[name] = item
                    functions.append(dict(image=image, job=job, moment=value['moment'],
                                          root=value['program_name'], metadata_line=physical_line,
                                          source_name=name, **item))
                root = value['program_name']
                membership_edges = [edge for edge in transported
                                    if edge['storing_function'] in names]
                for edge in membership_edges:
                    callback = names.get(edge['callback'], {})
                    joins.append(dict(image=image, job=job, moment=value['moment'], root=root,
                                      program_id=value['program_id'], source_edge=edge['source_edge'],
                                      callback=edge['callback'], storer=edge['storing_function'],
                                      source_opcode=edge['opcode'],
                                      source_callback_declaration=edge['declaration'],
                                      callback_in_exported_names=bool(callback),
                                      callback_address=callback.get('address'),
                                      callback_kernel_symbol=callback.get('kernel_symbol'),
                                      storer_address=names[edge['storing_function']]['address'],
                                      source_reference='Native 2470 IR module '+module['module']))
                row = retained.get(value['program_id'], {})
                snapshots.append(dict(image=image, job=job, moment=value['moment'], root=root,
                                      metadata_line=physical_line, program_id=value['program_id'],
                                      exported_function_rows=len(value['functions']),
                                      exported_source_names=len(names),
                                      metadata_errors=len(value['errors']),
                                      missing_kernel_symbols=sum(not f.get('kernel_symbol') for f in names.values()),
                                      source_transport_name_joins=len(membership_edges),
                                      retained_inventory_present=bool(row),
                                      published=row.get('published'), observed_present=row.get('observed_present'),
                                      userspace_pids=row.get('userspace_pids')))
                records.append((value, names))
        comparisons = []
        for root in ROOTS:
            by_moment = {v['moment']: names for v, names in records if v['program_name'] == root}
            live, rollback = by_moment.get('live'), by_moment.get('rollback')
            comparisons.append(dict(root=root, live_present=live is not None,
                                    rollback_present=rollback is not None,
                                    identical_exported_rows=live == rollback if live is not None and rollback is not None else None))
        arm_summaries.append(dict(image=image, job=job, comparisons=comparisons))

    table(args.out / 'root-snapshots.csv', snapshots, list(snapshots[0]))
    table(args.out / 'exported-functions.csv', functions, list(functions[0]))
    table(args.out / 'source-transport-name-joins.csv', joins, list(joins[0]))
    table(args.out / 'module-transports.csv', [dict(source_edge=e['source_edge'],
          callback=e['callback'], declaration=e['declaration'], storer=e['storing_function'],
          opcode=e['opcode'], user_ir=e['user_ir']) for e in transported],
          ['source_edge', 'callback', 'declaration', 'storer', 'opcode', 'user_ir'])
    with gzip.open(args.out / 'original-metadata.jsonl.gz', 'wt') as stream:
        for record in original_records:
            stream.write(json.dumps(record)+'\n')
    summary = dict(source_module=module, source_noncallee_records=len(edges),
                   source_instruction_transport_edges=len(transported),
                   source_direct_stores=sum(e['opcode'] == 28 for e in transported),
                   snapshots=len(snapshots), exported_function_rows=len(functions),
                   transport_name_joins=len(joins), observations=observations, arms=arm_summaries,
                   scope='Exact source-name membership joins, not JIT instruction/store witnesses, dynamic reachability, complete escape analysis or lifetime proof. AOT membership uses a Native IR reference; its source bodies are not compared.',
                   new_guest=False, compilation=dict(CC=0, LD=0, AR=0))
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    (args.out / 'inputs.json').write_text(json.dumps([
        dict(path=str(p.relative_to(repo)), bytes=p.stat().st_size,
             sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in inputs], indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
