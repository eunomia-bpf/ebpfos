"""Read per-entry ELF relocation closures beside retained load observations."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[5]))
from tools.aot.elf import ELF, btf_extensions
from verifier.tools.componentizer.effects.bytecode import decode


def table(path, rows, fields=None):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fields or list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def root_closure(entry):
    """Explicit local-call/address relocation reachability, without loading."""
    result = dict(target=entry['target'], program=entry['program'], object=entry['object'],
                  logical_ir=entry['load_ir'], manifest_members=len(entry.get('members',[])),
                  nodes=[], edges=[], diagnostics=[], error='')
    try:
        path = Path(entry['object'])
        result['packed_object_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        image = ELF(path, machine=247)
        functions = list(image.functions())
        positions = defaultdict(list)
        for function in functions:
            positions[(function[2],function[3])].append(function)
        result['elf_function_symbols'] = len(functions)
        relocs, types = {}, {}
        for index,section in enumerate(image.sections):
            if section.header[1] in (4,9) and image.sections[section.header[7]].header[2]&4:
                for row in image.relocation_entries(index):
                    relocs[(section.header[7],row[0])] = row
        btf = next((s.data for s in image.sections if s.name=='.BTF'),b'')
        ext = next((s.data for s in image.sections if s.name=='.BTF.ext'),None)
        for kind,label,records in btf_extensions(ext,btf) or []:
            if kind=='func':
                section = bytes.fromhex(label).decode()
                for offset,type_id in records:
                    types[(section,offset)] = type_id
        roots = {(f[2],f[3]) for f in functions if f[1]==entry['program']}
        if len(roots)!=1:
            result['error'] = 'Entry symbol has '+str(len(roots))+' distinct code positions'
            return result
        pending,visited = list(roots),set()
        while pending:
            position = pending.pop()
            if position in visited:
                continue
            visited.add(position)
            aliases = positions[position]
            symbol_index,name,section,begin,size = aliases[0]
            if len({f[4] for f in aliases})>1:
                result['diagnostics'].append(dict(reason='symbol extents differ at shared position',position=position))
            node = dict(section=section,section_name=image.sections[section].name,offset=begin,
                        bytes=size,names=[f[1] for f in aliases],
                        type_id=types.get((image.sections[section].name,begin)))
            result['nodes'].append(node)
            for pc,insn in decode(image.sections[section].data[begin:begin+size]).items():
                call = insn.code==0x85 and insn.src==1
                if not (call or insn.code==0x18):
                    continue
                relocation = relocs.get((section,begin+pc*8))
                target = None
                if relocation:
                    index = relocation[1]>>32
                    symbol = image.symbols[index]
                    target_section = image.symbol_sections[index]
                    if not (0<target_section<len(image.sections) and image.sections[target_section].header[2]&4):
                        continue
                    if not call and symbol[1]&15!=2 and image.sections[target_section].name!='.text':
                        continue
                    offset = symbol[4]+((insn.imm+1)*8 if call else insn.imm)
                    target = (target_section,offset)
                elif call:
                    target = (section,begin+(pc+insn.imm+1)*8)
                elif insn.src==4:
                    result['diagnostics'].append(dict(reason='pseudo function address without relocation',
                                                      function=name,pc=pc))
                if target is None:
                    continue
                edge = dict(source_section=section,source_offset=begin,pc=pc,
                            kind='call' if call else 'function_address',
                            target_section=target[0],target_offset=target[1],
                            relocation_symbol=image.symbol_name(image.symbols[relocation[1]>>32]) if relocation else None,
                            relocation_type=(relocation[1]&0xffffffff) if relocation else None,
                            relocation_addend=relocation[2] if relocation and len(relocation)>2 else None)
                result['edges'].append(edge)
                if target not in positions:
                    result['diagnostics'].append(dict(reason='local reference has no exact function position',edge=edge))
                else:
                    pending.append(target)
        result['nodes'].sort(key=lambda r:(r['section'],r['offset']))
        result['edges'].sort(key=lambda r:(r['source_section'],r['source_offset'],r['pc']))
    except Exception as error:
        result['error'] = type(error).__name__+': '+str(error)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    repo = Path(__file__).resolve().parents[5]
    parser.add_argument('--entries',type=Path,default=Path('/workspaces/store/trees/edit-loop-native/raw/ext4-native-runtime-inputs-2470/entries.json'))
    run = repo/'experiments/final-real-applications/component-within-boot-20261123/ext4-native-2528'
    parser.add_argument('--transaction',type=Path,default=run/'native-tx-1-1.json.gz')
    parser.add_argument('--actual-functions',type=Path,default=run/'native-private-functions.csv')
    parser.add_argument('--target',action='append')
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    args = parser.parse_args()
    entries = json.loads(args.entries.read_text())
    if args.target:
        entries = [r for r in entries if r['target'] in args.target]
    if args.dry_run:
        print(json.dumps(dict(entries=len(entries),objects_present=sum(Path(r['object']).is_file() for r in entries),
                              transaction=args.transaction.is_file(),actual_functions=args.actual_functions.is_file(),
                              out=str(args.out),workers=args.workers,guest=False,compilation=False)))
        return
    args.out.mkdir(parents=True,exist_ok=True)
    with gzip.open(args.transaction,'rt') as stream:
        transaction = json.load(stream)
    loads, source_members, load_disagreements = {},defaultdict(set),[]
    for function in transaction['functions']:
        for copy in function['copies']:
            load = copy.get('load')
            if load is None:
                continue
            key = (load['object'],load['program'],load['target'])
            if key in loads and loads[key]!=load:
                load_disagreements.append(dict(key=key,function=function['function']))
            loads.setdefault(key,load)
            source_members[key].add(function['function'])
    observed = list(csv.DictReader(args.actual_functions.open()))
    summaries, comparisons = [],[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool, gzip.open(args.out/'root-closures.jsonl.gz','wt') as stream:
        for entry,result in zip(entries,pool.map(root_closure,entries)):
            key = (Path(entry['object']).name,entry['program'],entry['target'])
            load = loads.get(key,{})
            depths = re.findall(r'^stack depth ([0-9+]+)\s*$',load.get('verifier_log',''),re.M)
            depth_count = len(depths[-1].split('+')) if depths else None
            ids = {r['type_id'] for r in result['nodes'] if r['type_id'] is not None}
            result['load_observation'] = {k:load.get(k) for k in
                ('program_id','load_error','execution_tier','tier','publication','context')}
            result['verifier_stack_depths'] = depths
            result['transaction_member_names'] = sorted(source_members[key])
            stream.write(json.dumps(result,separators=(',',':'))+'\n')
            row = dict(target=entry['target'],program=entry['program'],object=Path(entry['object']).name,
                       program_id=load.get('program_id'),load_error=load.get('load_error'),
                       execution_tier=load.get('execution_tier'),manifest_tier=load.get('tier'),
                       published=(load.get('publication') or {}).get('published'),
                       manifest_members=result['manifest_members'],transaction_members=len(source_members[key]),
                       elf_function_symbols=result.get('elf_function_symbols'),
                       predicted_code_positions=len(result['nodes']),predicted_type_ids=len(ids),
                       nodes_missing_type_id=sum(r['type_id'] is None for r in result['nodes']),
                       stack_depth_records=len(depths),stack_depth_entries=depth_count,
                       count_agrees_with_stack_depth=depth_count==len(result['nodes']) if depth_count is not None else None,
                       reference_edges=len(result['edges']),diagnostics=len(result['diagnostics']),error=result['error'])
            summaries.append(row)
            actual = [r for r in observed if load.get('program_id') is not None and int(r['program_id'])==load['program_id']]
            for moment in sorted({r['moment'] for r in actual}):
                snapshot = [r for r in actual if r['moment']==moment]
                captured = {int(r['type_id']) for r in snapshot}
                comparisons.append(dict(target=entry['target'],program_id=load['program_id'],moment=moment,
                                        predicted=len(ids),captured=len(captured),type_ids_equal=ids==captured,
                                        predicted_only=json.dumps(sorted(ids-captured)),
                                        captured_only=json.dumps(sorted(captured-ids))))
    table(args.out/'roots.csv',summaries)
    table(args.out/'captured-type-id-comparisons.csv',comparisons,
          ['target','program_id','moment','predicted','captured','type_ids_equal','predicted_only','captured_only'])
    (args.out/'load-copy-disagreements.json').write_text(json.dumps(load_disagreements,indent=2)+'\n')
    summary = dict(entries=len(entries),entries_with_errors=sum(bool(r['error']) for r in summaries),
                   entries_with_reference_diagnostics=sum(bool(r['diagnostics']) for r in summaries),
                   load_copy_disagreements=len(load_disagreements),
                   entries_with_stack_depth=sum(r['stack_depth_entries'] is not None for r in summaries),
                   count_agrees_with_stack_depth=sum(r['count_agrees_with_stack_depth'] is True for r in summaries),
                   entries_with_missing_type_ids=sum(bool(r['nodes_missing_type_id']) for r in summaries),
                   actual_captured_snapshots=len(comparisons),
                   actual_captured_type_id_matches=sum(r['type_ids_equal'] for r in comparisons),
                   predicted_function_occurrences=sum(r['predicted_code_positions'] for r in summaries),
                   transaction_member_occurrences=sum(r['transaction_members'] for r in summaries),
                   legacy_transaction_function_counts=transaction['function_counts'],
                   report_only=True,new_guest=False,compilation=dict(CC=0,LD=0,AR=0),
                   scope='ELF local call/address reachability with retained load-count and selected captured type-ID comparisons; predictions are not full runtime inventories, execution, memory-alias, lease or physical reclamation proof')
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


if __name__=='__main__':
    main()
