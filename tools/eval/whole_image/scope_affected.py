"""Find changed load inputs from real ELF imports, retaining source closure.

Unchanged compiled units and all of their imported providers reuse the
baseline's independent body verdict. Source-graph closure stays separate.
"""
from tools.aot.elf import ELF, EHDR
import argparse
import csv
import gzip
import json
from pathlib import Path
import struct
from native_dependencies import ebpf_callees
from tools.common import thread_map


def closed_functions(inventory, compiled):
    """Roots whose complete source graph can take the census source-link path."""
    graph={r['function']:r for r in inventory}
    reverse={name:set()for name in graph};bad=set()
    for name,row in graph.items():
        if not compiled[name]or int(row['indirect']):bad.add(name)
        for target in ebpf_callees(row):
            if target in graph:reverse[target].add(name)
            else:bad.add(name)
    pending=list(bad)
    while pending:
        for caller in reverse[pending.pop()]-bad:bad.add(caller);pending.append(caller)
    return set(graph)-bad


def undefined(data):
    header=EHDR.unpack_from(data)
    if data[:6]!=b'\x7fELF\x02\x01' or header[1:3]!=(1,247) or header[11]!=64:
        raise ValueError('expected relocatable BPF ELF64')
    image=ELF(data,relocatable=False,machine=None,load_symbols=False)
    sections=[section.header for section in image.sections]
    strings=sections[header[13]];section_names=data[strings[4]:strings[4]+strings[5]]
    names=set()
    for index,table in enumerate(sections):
        section_name=section_names[table[0]:].split(b'\0',1)[0]
        if section_name==b'.ebpfos.exceptions':
            payload=data[table[4]:table[4]+table[5]]
            for value in payload.replace(b'\0',b'\n').splitlines():
                if value:names.add(value.decode())
        if table[1]!=2:continue
        if table[9]!=24:raise ValueError('unexpected symbol table stride')
        strings=sections[table[6]];text=data[strings[4]:strings[4]+strings[5]]
        for name,_,_,section,_,_ in image.symbol_entries(index):
            if name and not section:names.add(text[name:text.index(b'\0',name)].decode())
    return names


def _legacy_undefined(data):
    header=struct.unpack_from('<16sHHIQQQIHHHHHH',data)
    if data[:6]!=b'\x7fELF\x02\x01' or header[1:3]!=(1,247) or header[11]!=64:
        raise ValueError('expected relocatable BPF ELF64')
    sections=[struct.unpack_from('<IIQQQQIIQQ',data,header[6]+n*64)for n in range(header[12])]
    strings=sections[header[13]];section_names=data[strings[4]:strings[4]+strings[5]]
    names=set()
    for table in sections:
        section_name=section_names[table[0]:].split(b'\0',1)[0]
        if section_name==b'.ebpfos.exceptions':
            payload=data[table[4]:table[4]+table[5]]
            for value in payload.replace(b'\0',b'\n').splitlines():
                if value:names.add(value.decode())
        if table[1]!=2:continue
        if table[9]!=24:raise ValueError('unexpected symbol table stride')
        strings=sections[table[6]];text=data[strings[4]:strings[4]+strings[5]]
        for at in range(table[4],table[4]+table[5],24):
            name,_,_,section,_,_=struct.unpack_from('<IBBHQQ',data,at)
            if name and not section:names.add(text[name:text.index(b'\0',name)].decode())
    return names


def affected(baseline,objects,inputs,option,jobs=4):
    with gzip.open(baseline/'functions.tsv.gz','rt')as stream:inventory=list(csv.DictReader(stream,delimiter='\t'))
    names={r['function']for r in inventory};by_id={r['id']:r['function']for r in inventory}
    with inputs.open()as stream:manifest=list(csv.DictReader(stream))
    changed={r['function']for r in manifest if r['before_SHA256']!=r[option+'_SHA256']}
    with gzip.open(baseline/'compilation-only.jsonl.gz','rt')as stream:
        required={str(row['id'])for line in stream if(row:=json.loads(line))['compiled']and row['function']not in changed}
    # Event entries have no ordinary call relocation. Keep those actual
    # emitted dependencies too; callbacks are retained by undefined symbols.
    events={}
    with gzip.open(baseline/'compiled-calls.tsv.gz','rt')as stream:
        for row in csv.DictReader(stream,delimiter='\t'):
            events[by_id[row['id']]]=set(filter(None,row['callees'].split(',')))&names
    def read(row):
        path=objects/(row['id']+'.o.gz')
        if not path.is_file():
            if row['id']in required:raise ValueError('unchanged compiled object unavailable: '+str(path))
            return row['function'],set()
        symbols=undefined(gzip.decompress(path.read_bytes()))&names
        return row['function'],symbols|events.get(row['function'],set())
    with thread_map(read, inventory, jobs=jobs) as mapped_results:graph=dict(mapped_results)
    reverse={name:set()for name in names}
    for name,targets in graph.items():
        for target in targets:reverse[target].add(name)
    selected=set(changed);pending=list(changed)
    while pending:
        for caller in reverse[pending.pop()]-selected:selected.add(caller);pending.append(caller)
    return selected,graph,changed


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['baseline','objects','inputs','raw']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--option',choices=['A','B','C'],required=True)
    a=p.parse_args();selected,graph,changed=affected(a.baseline,a.objects,a.inputs,a.option)
    result=dict(option=a.option,changed_units=len(changed),affected_units=len(selected),
        affected=sorted(selected),dependencies={name:sorted(targets)for name,targets in graph.items()},
        source_closure_redefined=False,new_verifier_runs=0)
    a.raw.mkdir(parents=True,exist_ok=True)
    (a.raw/'affected.json.gz').write_bytes(gzip.compress(json.dumps(result).encode(),mtime=0))
    print(json.dumps({k:result[k]for k in ['option','changed_units','affected_units']}),flush=True)
