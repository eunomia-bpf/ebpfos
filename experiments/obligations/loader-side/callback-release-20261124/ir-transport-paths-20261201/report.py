"""Summarize retained IR transport graphs and compare the earlier first uses."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil


def table(path, rows, fields=None):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields or list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def content(path):
    digest, size, rows = hashlib.sha256(), 0, 0
    with gzip.open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            digest.update(block)
            size += len(block)
            rows += block.count(b'\n')
    return dict(sha256=digest.hexdigest(), bytes=size, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    base = Path(__file__).resolve().parent
    parser.add_argument('--raw', type=Path, default=Path('/workspaces/store/trees/edit-loop-native/raw/ext4-ir-transports-20261201/full'))
    parser.add_argument('--baseline', type=Path, default=base.parent/'ir-use-census-20261130/full-2519')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    inventory = list(csv.DictReader((args.raw/'ir-modules.csv').open()))
    previous = {r['module']:r for r in csv.DictReader((args.baseline/'ir-modules.csv').open())}
    if args.dry_run:
        print(json.dumps(dict(modules=len(inventory), baseline_modules=len(previous),
                              graph_files=len(list(args.raw.glob('*-transports.jsonl.gz'))),
                              out=str(args.out), compilation=False, guest=False)))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    graphs = args.out/'graphs'
    graphs.mkdir(exist_ok=True)
    comparisons, terminals, derived, graph_rows, diagnostics = [], [], [], [], []
    global_counts, kind_counts, value_counts = Counter(), Counter(), Counter()
    direct_stores, path_stores = defaultdict(list), defaultdict(list)
    for module in inventory:
        ordinal = int(module['module'])
        prefix = f'ir-{ordinal:04d}'
        old = content(args.baseline/(prefix+'-uses.jsonl.gz'))
        new = content(args.raw/(prefix+'-uses.jsonl.gz'))
        changed = [k for k,v in previous[module['module']].items() if module.get(k)!=v]
        comparisons.append(dict(module=ordinal, logical_ir=module['logical_ir'],
                                old_rows=old['rows'], new_rows=new['rows'],
                                byte_identical=old==new, old_sha256=old['sha256'],
                                new_sha256=new['sha256'], decompressed_bytes=new['bytes'],
                                changed_inventory_fields=';'.join(changed)))
        source = args.raw/(prefix+'-transports.jsonl.gz')
        with gzip.open(source, 'rt') as stream:
            records = [json.loads(line) for line in stream]
        nodes = {r['node']:r for r in records if r['record']=='node'}
        edges = {(r['source'], r['user']) for r in records if r['record']=='edge'}
        per_module = Counter(r['record'] for r in records)
        for node in nodes.values():
            value_counts[node['value_kind']] += 1
        for r in records:
            if r['record']!='terminal':
                continue
            node = nodes[r['node']]
            kind_counts[r['terminal']] += 1
            path = r['path']
            if path[0]!=r['root'] or path[-1]!=r['node'] or any(
                    (a,b) not in edges for a,b in zip(path,path[1:])):
                diagnostics.append(dict(module=ordinal, terminal=r, reason='path differs from exported edges'))
            if r['terminal']=='global_initializer':
                global_counts[(node['name'],node.get('section',''),r['declaration'])] += 1
            else:
                row = dict(module=ordinal, callback=r['callback'], declaration=r['declaration'],
                           terminal=r['terminal'], containing_function=node['containing_function'],
                           opcode=node['opcode'], operand_indices=json.dumps(r['operand_indices']),
                           node=r['node'], path=json.dumps(path), user_ir=node.get('ir',''))
                terminals.append(row)
                if len(path)>2:
                    derived.append(dict(module=ordinal, **r, path_nodes=[nodes[n] for n in path]))
                if r['terminal']=='store_value':
                    key = (r['callback'],node['containing_function'])
                    path_stores[key].append(row)
                    if len(path)==2:
                        direct_stores[key].append(row)
        shutil.copyfile(source, graphs/source.name)
        graph_rows.append(dict(module=ordinal, logical_ir=module['logical_ir'],
                               **per_module, compressed_bytes=source.stat().st_size,
                               sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
    global_rows = [dict(global_name=key[0],section=key[1],callback_declaration=key[2],
                        callback_terminal_occurrences=count) for key,count in sorted(global_counts.items())]
    table(args.out/'globals.csv',global_rows)
    table(args.out/'terminal-kinds.csv',[dict(terminal=kind,occurrences=count) for kind,count in sorted(kind_counts.items())])
    table(args.out/'node-kinds.csv',[dict(llvm_value_kind=kind,nodes=count) for kind,count in sorted(value_counts.items())])
    table(args.out/'module-comparisons.csv',comparisons)
    table(args.out/'graph-manifest.csv',graph_rows)
    table(args.out/'instruction-terminals.csv',terminals)
    (args.out/'derived-instruction-paths.json').write_text(json.dumps(derived,indent=2)+'\n')
    (args.out/'path-diagnostics.json').write_text(json.dumps(diagnostics,indent=2)+'\n')
    store_rows = [dict(callback=key[0],containing_function=key[1],
                       direct_occurrences=len(direct_stores[key]),path_occurrences=len(rows),
                       derived_occurrences=sum(len(json.loads(r['path']))>2 for r in rows),
                       declared_occurrences=sum(r['declaration'] for r in rows))
                  for key,rows in sorted(path_stores.items())]
    table(args.out/'store-pairs.csv',store_rows)
    sites = list(csv.DictReader((args.baseline.parent/'elf-direct-store-joins.csv').open()))
    joins = []
    for site in sites:
        key = (site['callback'],site['storing_function'])
        joins.append(dict(site,explicit_path_store_occurrences=len(path_stores[key]),
                          path_modules=';'.join(map(str,sorted({r['module'] for r in path_stores[key]})))))
    table(args.out/'elf-store-path-joins.csv',joins)
    summary = dict(modules=len(inventory),modules_with_errors=sum(bool(r['error']) for r in inventory),
                   first_use_rows=sum(r['new_rows'] for r in comparisons),
                   first_use_modules_byte_identical=sum(r['byte_identical'] for r in comparisons),
                   modules_with_changed_inventory=sum(bool(r['changed_inventory_fields']) for r in comparisons),
                   graph_nodes=sum(r.get('node',0) for r in graph_rows),
                   graph_edges=sum(r.get('edge',0) for r in graph_rows),
                   terminal_kinds=dict(kind_counts),globals=global_rows,
                   instruction_terminals=len(terminals),derived_instruction_terminals=len(derived),
                   path_diagnostics=len(diagnostics),store_name_pairs=len(store_rows),
                   stored_callback_names=len({k[0] for k in path_stores}),
                   original_elf_sites=len(sites),elf_sites_with_explicit_store_path=sum(
                       bool(r['explicit_path_store_occurrences']) for r in joins),
                   compressed_graph_bytes=sum(r['compressed_bytes'] for r in graph_rows),
                   report_only=True,new_guest=False,compilation=dict(CC=0,LD=0,AR=0),
                   scope='Retained-module occurrences and explicit use paths; no memory-alias, object-lifetime, executed-store, callback-composition or physical reclamation proof')
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    table(args.out/'results.csv',[{k:v for k,v in summary.items() if not isinstance(v,(dict,list))}])
    shutil.copyfile(args.raw/'summary.json',args.out/'reader-summary.json')
    shutil.copyfile(args.raw/'ir-modules.csv',args.out/'ir-modules.csv')
    print(json.dumps(summary))


if __name__=='__main__':
    main()
