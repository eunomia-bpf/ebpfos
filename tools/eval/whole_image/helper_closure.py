"""Collect saved emitted-body and load observations without a closure verdict."""
from pathlib import Path
import argparse,csv,gzip,json,subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from retention import retained_loads, load_records
from call_free_closure import elf_root,source_leaf,dependency_leaf


def instruction_words(code):
    """Yield byte offsets and complete BPF instructions, including lddw."""
    at=0
    while at<len(code):
        size=16 if code[at]==0x18 else 8
        yield at,code[at:at+size]
        at+=size


def call_offsets(code):
    result=[]
    for at,instruction in instruction_words(code):
        op,registers=instruction[:2]
        if op&0xf0==0x80 and op&7 in [5,6]:
            result.append(at)
    return result


def audit(obj,source,load,verifier):
    return audit_bodies(obj,source,load,verifier)


def audit_bodies(obj,source,load,verifier):
    """Collect available bodies, relocation edges and raw load observations.

    Missing bodies and absent positive messages remain observations. No local
    result establishes closure, source equivalence or admission.
    """
    meta=json.loads(subprocess.check_output(['llvm-readobj-18','--elf-output-style=JSON','--symbols','--sections','--relocations','-'],input=obj))[0]
    sections={s['Section']['Index']:s['Section']for s in meta['Sections']};symbols=[s['Symbol']for s in meta['Symbols']]
    funcs={s['Name']['Name']:s for s in symbols if s['Type']['Value']==2 and s['Size']and s['Section']['Value']in sections}
    queue=[source['function']];bodies={};data_queue=[];unavailable=[]
    while queue:
        name=queue.pop()
        if name in bodies:continue
        if name not in funcs:
            unavailable.append(name);continue
        symbol=funcs[name]
        spelling='__wk_btf_'+name.encode().hex();needle="('"+spelling+"') is safe for any args that match its prototype"
        matches=[line for line in verifier.splitlines()if needle in line]
        shape=elf_root(obj,name)
        start,size=symbol['Value'],symbol['Size'];section=symbol['Section']['Value']
        relocs=[]
        for group in meta['Relocations']:
            if sections[group['SectionIndex']]['Info']!=section:continue
            for wrapped in group['Relocs']:
                r=wrapped['Relocation']
                if start<=r['Offset']<start+size:relocs.append(r)
        calls=call_offsets(bytes.fromhex(shape['code_hex']));edges=[]
        for offset in calls:
            rs=[r for r in relocs if r['Offset']==start+offset and r['Type']['Value']==10]
            if not rs:edges.append(dict(offset=offset,target=None))
            for relocation in rs:
                target=symbols[relocation['Symbol']['Value']]['Name']['Name']
                edges.append(dict(offset=offset,target=target));queue.append(target)
        for r in relocs:
            target=symbols[r['Symbol']['Value']]
            flags=sections.get(target['Section']['Value'],{}).get('Flags',{}).get('Value',0)
            function_ref=target['Type']['Value']==2 or flags&4
            if flags&2 and not flags&4:data_queue.append(target['Section']['Value'])
        disassembly=subprocess.check_output(['llvm-objdump-18','-d','--section='+symbol['Section']['Name'],'--start-address='+str(start),'--stop-address='+str(start+size),'-'],input=obj).decode()
        bodies[name]=dict(symbol=symbol,shape=shape,edges=edges,positive_global_message='\n'.join(matches),disassembly=disassembly)
    # Walk code -> data -> data in the forward direction. Unwind metadata
    # refers back to code; it is not thereby reachable from a source root.
    data_seen=set()
    while data_queue:
        index=data_queue.pop()
        if index in data_seen:continue
        data_seen.add(index)
        for group in meta['Relocations']:
            if sections[group['SectionIndex']]['Info']!=index:continue
            for wrapped in group['Relocs']:
                target=symbols[wrapped['Relocation']['Symbol']['Value']]
                flags=sections.get(target['Section']['Value'],{}).get('Flags',{}).get('Value',0)
                if flags&2:data_queue.append(target['Section']['Value'])
    return dict(function=source['function'],source_facts=source['source_facts'],source_dependencies=source['source_dependencies'],load=load,bodies=bodies,reachable_data_sections=sorted(data_seen),unavailable_bodies=unavailable,independent_proof_performed=False,LLVM=meta)


def measure(source,out):
    root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root));from runtime.measure.measurement import table
    source=source.resolve();out.mkdir(parents=True,exist_ok=True);raw=source/'helper-closure';raw.mkdir(exist_ok=True)
    prior=json.loads(gzip.decompress((source/'call-free-closure/proofs.json.gz').read_bytes()))
    selected=[p for p in prior if p.get('shape')and p['shape']['call_instructions']and not p['shape']['exception_bytes']]
    proofs=[];records=[]
    for p in selected:
        row=dict(function=p['function'],id=p['id'],compiled=None,own_body_admitted=None,closure_complete=None,real_helper_bodies=0,status='not established')
        try:
            recipe=p['verdict_recipe']
            obj=gzip.decompress(Path(recipe['object']).read_bytes());row['compiled']=1
            payload=next(payload for index,payload in load_records(Path(recipe['archive']))
                         if index==p['id'])
            proof=audit(obj,p,json.loads(payload['json']),payload['verifier'].decode())
            proof.update(verdict_recipe=recipe,load_object=recipe['object'])
            proofs.append(proof);row.update(real_helper_bodies=max(0,len(proof['bodies'])-1),status='saved emitted-body observations; no closure proof performed')
        except(ValueError,KeyError,FileNotFoundError)as error:row['status']=str(error)
        records.append(row)
    table(out,'functions',records);table(out,'counts',[dict(examined_roots=len(records),compiled=sum(r['compiled']==1 for r in records),own_body_admitted=None,closure_complete=None,independent_proof_performed=False,real_helper_bodies=sum(r['real_helper_bodies']for r in records),new_original_compiles=0,new_KVM_calls=0,new_links=0)])
    (raw/'proofs.json.gz').write_bytes(gzip.compress(json.dumps(proofs).encode(),mtime=0));(raw/'reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    return records

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(measure(a.source,a.out)),flush=True)
