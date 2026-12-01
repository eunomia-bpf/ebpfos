"""Join retained source transport sites to per-entry ELF reference closures."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil


def table(path, rows, fields=None):
    with path.open('w',newline='') as stream:
        writer = csv.DictWriter(stream,fields or list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    base = Path(__file__).resolve().parent
    parser.add_argument('--raw',type=Path,default=Path('/workspaces/store/trees/edit-loop-native/raw/ext4-root-closures-20261201/full'))
    parser.add_argument('--transports',type=Path,default=base.parent/'ir-transport-paths-20261201/full-2538')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    args = parser.parse_args()
    inventory = {int(r['module']):r['logical_ir'] for r in csv.DictReader((args.transports/'ir-modules.csv').open())}
    sites = defaultdict(list)
    for number,site in enumerate(csv.DictReader((args.transports/'instruction-terminals.csv').open()),1):
        sites[inventory[int(site['module'])]].append(dict(site,source_csv_record=number))
    if args.dry_run:
        print(json.dumps(dict(source_modules=len(inventory),instruction_sites=sum(map(len,sites.values())),
                              roots=len(list(csv.DictReader((args.raw/'roots.csv').open()))),
                              out=str(args.out),guest=False,compilation=False)))
        return
    args.out.mkdir(parents=True,exist_ok=True)
    for name in ('root-closures.jsonl.gz','roots.csv','summary.json',
                 'captured-type-id-comparisons.csv','load-copy-disagreements.json'):
        shutil.copyfile(args.raw/name,args.out/name)
    rows,counts,callbacks,callback_roots = [],Counter(),Counter(),defaultdict(set)
    validation = dict(closure_records=0,node_count=0,reference_edges=0,
                      stack_count_disagreements=0,reference_edges_missing_nodes=0,
                      missing_ir_modules=[],source_defined_callback_absent_with_storer=0)
    with gzip.open(args.raw/'root-closures.jsonl.gz','rt') as stream:
        for line in stream:
            root = json.loads(line)
            validation['closure_records'] += 1
            validation['node_count'] += len(root['nodes'])
            validation['reference_edges'] += len(root['edges'])
            depths = root['verifier_stack_depths']
            validation['stack_count_disagreements'] += not depths or len(depths[-1].split('+'))!=len(root['nodes'])
            positions = {(n['section'],n['offset']) for n in root['nodes']}
            for edge in root['edges']:
                validation['reference_edges_missing_nodes'] += (
                    (edge['source_section'],edge['source_offset']) not in positions or
                    (edge['target_section'],edge['target_offset']) not in positions)
            names = defaultdict(set)
            for node in root['nodes']:
                for name in node['names']:
                    names[name].add(node['type_id'])
            load = root['load_observation']
            published = (load['publication'] or {}).get('published') is True
            if root['logical_ir'] not in inventory.values():
                validation['missing_ir_modules'].append(root['logical_ir'])
            for site in sites[root['logical_ir']]:
                storer = site['containing_function'] in names
                callback = site['callback'] in names
                declared = site['declaration']=='True'
                row = dict(target=root['target'],object=Path(root['object']).name,
                           program_id=load['program_id'],published=published,
                           source_module=site['module'],source_csv_record=site['source_csv_record'],
                           source_node=site['node'],terminal=site['terminal'],
                           containing_function=site['containing_function'],callback=site['callback'],
                           callback_source_declaration=declared,
                           containing_function_in_elf_closure=storer,callback_in_elf_closure=callback,
                           containing_type_ids=json.dumps(sorted(names.get(site['containing_function'],()))),
                           callback_type_ids=json.dumps(sorted(names.get(site['callback'],()))))
                rows.append(row)
                counts[(site['terminal'],storer,published)] += 1
                if storer and site['terminal']=='store_value':
                    key = (site['callback'],declared,callback)
                    callbacks[key] += 1
                    callback_roots[key].add(root['target'])
                validation['source_defined_callback_absent_with_storer'] += storer and not declared and not callback
    table(args.out/'source-site-membership.csv',rows)
    table(args.out/'source-membership-counts.csv',[
        dict(terminal=k[0],containing_function_in_elf_closure=k[1],published=k[2],root_site_pairs=v)
        for k,v in sorted(counts.items())])
    table(args.out/'stored-callbacks-by-source.csv',[
        dict(callback=k[0],source_declaration=k[1],callback_in_elf_closure=k[2],
             root_store_occurrences=v,roots=len(callback_roots[k])) for k,v in sorted(callbacks.items())])
    reader = json.loads((args.raw/'summary.json').read_text())
    aggregate = dict(source_instruction_sites=sum(map(len,sites.values())),root_site_pairs=len(rows),
                     containing_function_in_closure=sum(r['containing_function_in_elf_closure'] for r in rows),
                     containing_function_not_in_closure=sum(not r['containing_function_in_elf_closure'] for r in rows),
                     store_pairs_with_containing_function=sum(r['terminal']=='store_value' and r['containing_function_in_elf_closure'] for r in rows),
                     stored_source_definitions=sum(v for k,v in callbacks.items() if not k[1]),
                     stored_source_declarations=sum(v for k,v in callbacks.items() if k[1]),
                     validation=validation,
                     interpretation='Exact source-name membership in predicted per-entry ELF closures. Absence is not execution absence; source declarations are not silently assigned a private code owner. Actual complete type-ID capture remains limited to the two selected roots.')
    (args.out/'source-join-summary.json').write_text(json.dumps(aggregate,indent=2)+'\n')
    inputs = []
    for path in (args.raw/'root-closures.jsonl.gz',args.raw/'roots.csv',
                 args.transports/'instruction-terminals.csv',args.transports/'ir-modules.csv'):
        inputs.append(dict(path=str(path),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    (args.out/'source-join-inputs.json').write_text(json.dumps(inputs,indent=2)+'\n')
    table(args.out/'results.csv',[{k:v for k,v in reader.items() if not isinstance(v,dict)}|{
        k:v for k,v in aggregate.items() if not isinstance(v,(dict,list))}])
    print(json.dumps(aggregate))


if __name__=='__main__':
    main()
