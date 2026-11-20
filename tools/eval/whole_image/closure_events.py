"""Inventory declared exception-entry obligations without inferring reachability."""
from tools.aot.elf import ELF, EHDR
from pathlib import Path
from collections import defaultdict
import argparse,csv,gzip,json,struct,sys
from tools.common import json_lines, thread_map, write_packed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from retention import retained_loads, load_records


def exception_names(obj):
    image=ELF(bytes(obj),relocatable=False,machine=None,load_symbols=False)
    targets=set();payloads=[]
    for section in image.sections:
        if section.name!='.ebpfos.exceptions':continue
        payload=section.data;payloads.append(payload.hex())
        targets.update(value.decode() for value in payload.replace(b'\0',b'\n').splitlines() if value)
    return dict(targets=sorted(targets),payloads=payloads)


def measure(source,audit,out):
    root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root));from runtime.measure.measurement import table,table_rows
    raw=source/'object-closure/cause-split/events';raw.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    selected=[r for r in table_rows(audit,'functions')if r['status']=='exception-entry dependency retained']
    inputs=retained_loads(source, (int(row['id']) for row in selected))
    def one(r):
        path,payload=inputs[int(r['id'])]
        object_path=path.parent.parent/'load-objects'/(str(r['id'])+'.o.gz')
        obj=gzip.decompress(object_path.read_bytes());facts=exception_names(obj)
        return dict(function=r['function'],id=r['id'],**facts)
    with thread_map(one, selected) as mapped_results:facts=list(mapped_results)
    names=defaultdict(set)
    for row in facts:
        for name in row['targets']:names[name].add(row['function'])
    source_rows={r['function']:r for r in json_lines(source/'per-function.jsonl.gz')}
    with(root/'experiments/m2-busybox-set/canonical-executed.tsv').open()as f:bb={r['function']for r in csv.DictReader(f,delimiter='\t')}
    table(out,'declared-event-targets',[dict(event_entry=name,objects_declaring_entry=len(roots),BusyBox_objects_declaring_entry=len(roots&bb),source_original_present=int(name in source_rows),source_original_compiled=int(source_rows.get(name,{}).get('compiled',False)),source_original_own_admitted=int(source_rows.get(name,{}).get('own_body_verdict')=='admitted'),scope='whole-object declarations,not proved root-reachable edges or independent event-entry admission')for name,roots in sorted(names.items(),key=lambda kv:(-len(kv[1]),kv[0]))])
    table(out,'declared-event-functions',[dict(function=r['function'],id=r['id'],BusyBox=int(r['function']in bb),declared_entries=';'.join(r['targets']),scope='whole-object metadata; no root reachability claim')for r in facts])
    table(out,'event-counts',[dict(objects_examined=len(facts),BusyBox_objects_examined=sum(r['function']in bb for r in facts),distinct_declared_event_entries=len(names),new_compiler_calls=0,new_KVM_calls=0,new_admissions=0,new_closures=0,new_links=0)])
    write_packed(raw/'facts.json.gz', facts, parents=False, mtime=0);(raw/'reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    return dict(objects=len(facts),event_entries=len(names),raw=str(raw))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('audit',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    print(json.dumps(measure(a.source,a.audit,a.out)),flush=True)
