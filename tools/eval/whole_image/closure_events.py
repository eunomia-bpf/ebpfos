"""Inventory declared exception-entry obligations without inferring reachability."""
from tools.aot.elf import ELF, EHDR
from pathlib import Path
from collections import defaultdict
import argparse,csv,gzip,hashlib,json,struct,sys
from tools.common import thread_map
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cache import Cache


def exception_names(obj):
    if obj[:6]!=b'\x7fELF\x02\x01' or struct.unpack_from('<H',obj,18)[0]!=247:raise ValueError('expected little-endian ELF64 BPF object')
    header=EHDR.unpack_from(obj);size,count,names=header[11:14]
    if size!=64 or not count or names>=count:raise ValueError('unsupported section layout')
    image=ELF(obj,relocatable=False,machine=None,load_symbols=False)
    sections=[section.header for section in image.sections]
    def data(s):
        if s[4]+s[5]>len(obj):raise ValueError('truncated section')
        return obj[s[4]:s[4]+s[5]]
    strings=data(sections[names]);payloads=[];targets=set()
    for section in sections:
        if section[0]>=len(strings):raise ValueError('invalid section name')
        if strings[section[0]:].split(b'\0',1)[0]!=b'.ebpfos.exceptions':continue
        payload=data(section);payloads.append(payload.hex())
        if not payload or payload[-1]!=0:raise ValueError('unterminated exception entries')
        named=False
        for record in payload.split(b'\0'):
            if not record:continue
            if not record.endswith(b'\n'):raise ValueError('partial exception entry')
            for name in record[:-1].split(b'\n'):
                if not name or any(c in name for c in [b'\t',b'\r',b',']):raise ValueError('invalid exception entry name')
                targets.add(name.decode());named=True
        if not named:raise ValueError('empty exception entries')
    return dict(targets=sorted(targets),payloads=payloads)


def _legacy_exception_names(obj):
    if obj[:6]!=b'\x7fELF\x02\x01' or struct.unpack_from('<H',obj,18)[0]!=247:raise ValueError('expected little-endian ELF64 BPF object')
    offset=struct.unpack_from('<Q',obj,40)[0];size,count,names=struct.unpack_from('<HHH',obj,58)
    if size!=64 or not count or names>=count:raise ValueError('unsupported section layout')
    sections=[struct.unpack_from('<IIQQQQIIQQ',obj,offset+i*size)for i in range(count)]
    def data(s):
        if s[4]+s[5]>len(obj):raise ValueError('truncated section')
        return obj[s[4]:s[4]+s[5]]
    strings=data(sections[names]);payloads=[];targets=set()
    for section in sections:
        if section[0]>=len(strings):raise ValueError('invalid section name')
        if strings[section[0]:].split(b'\0',1)[0]!=b'.ebpfos.exceptions':continue
        payload=data(section);payloads.append(payload.hex())
        if not payload or payload[-1]!=0:raise ValueError('unterminated exception entries')
        named=False
        for record in payload.split(b'\0'):
            if not record:continue
            if not record.endswith(b'\n'):raise ValueError('partial exception entry')
            for name in record[:-1].split(b'\n'):
                if not name or any(c in name for c in [b'\t',b'\r',b',']):raise ValueError('invalid exception entry name')
                targets.add(name.decode());named=True
        if not named:raise ValueError('empty exception entries')
    return dict(targets=sorted(targets),payloads=payloads)


def measure(source,audit,out):
    root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root));from runtime.measure.measurement import table,table_rows
    raw=source/'object-closure/cause-split/events';raw.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    selected=[r for r in table_rows(audit,'functions')if r['status']=='exception-entry dependency retained']
    inputs={}
    for p in source.glob('batches/*/verdict-cache-inputs.json.gz'):
        context=json.loads(gzip.decompress(p.read_bytes()));inputs.update(context['objects'])
    cache=Cache(root/'results/wk-cache',raw)
    def one(r):
        identity=inputs[str(r['id'])];obj=cache.read_blob(identity);facts=exception_names(obj)
        if not facts['targets']:raise ValueError('claimed exception stop has no declared targets')
        return dict(function=r['function'],id=r['id'],object_SHA256=identity,**facts)
    with thread_map(one, selected) as mapped_results:facts=list(mapped_results)
    names=defaultdict(set)
    for row in facts:
        for name in row['targets']:names[name].add(row['function'])
    with gzip.open(source/'per-function.jsonl.gz','rt')as f:source_rows={r['function']:r for r in map(json.loads,f)}
    with(root/'experiments/m2-busybox-set/canonical-executed.tsv').open()as f:bb={r['function']for r in csv.DictReader(f,delimiter='\t')}
    table(out,'declared-event-targets',[dict(event_entry=name,objects_declaring_entry=len(roots),BusyBox_objects_declaring_entry=len(roots&bb),source_original_present=int(name in source_rows),source_original_compiled=int(source_rows.get(name,{}).get('compiled',False)),source_original_own_admitted=int(source_rows.get(name,{}).get('own_body_verdict')=='admitted'),scope='whole-object declarations,not proved root-reachable edges or independent event-entry admission')for name,roots in sorted(names.items(),key=lambda kv:(-len(kv[1]),kv[0]))])
    table(out,'declared-event-functions',[dict(function=r['function'],id=r['id'],BusyBox=int(r['function']in bb),declared_entries=';'.join(r['targets']),object_SHA256=r['object_SHA256'],scope='whole-object metadata; no root reachability claim')for r in facts])
    table(out,'event-counts',[dict(objects_examined=len(facts),BusyBox_objects_examined=sum(r['function']in bb for r in facts),distinct_declared_event_entries=len(names),new_compiler_calls=0,new_KVM_calls=0,new_admissions=0,new_closures=0,new_links=0)])
    (raw/'facts.json.gz').write_bytes(gzip.compress(json.dumps(facts).encode(),mtime=0));(raw/'reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    return dict(objects=len(facts),event_entries=len(names),raw=str(raw))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('audit',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    print(json.dumps(measure(a.source,a.audit,a.out)),flush=True)
