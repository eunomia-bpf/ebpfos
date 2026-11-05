"""Read-only closure audit of actual globally admitted roots and real helpers."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cache import Cache,verdict_key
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
            if op!=0x85 or registers>>4!=1:raise ValueError('non-subprogram call retained')
            result.append(at)
    return result


def audit(obj,source,load,verifier):
    if not source_leaf(source['source_facts'])or not dependency_leaf(source['source_dependencies']):raise ValueError('source dependency retained')
    return audit_bodies(obj,source,load,verifier)


def audit_bodies(obj,source,load,verifier):
    """Close the actual emitted graph; original source edges stay separate.

    Inlining may remove calls present in the original source inventory. This
    checks the resulting artifact, not independent admission of those source
    callees, source equivalence, or a linked artifact from another recipe.
    """
    if load.get('rc')!=0 or load.get('stage')!='load':raise ValueError('complete load not admitted')
    meta=json.loads(subprocess.check_output(['llvm-readobj-18','--elf-output-style=JSON','--symbols','--sections','--relocations','-'],input=obj))[0]
    sections={s['Section']['Index']:s['Section']for s in meta['Sections']};symbols=[s['Symbol']for s in meta['Symbols']]
    funcs={s['Name']['Name']:s for s in symbols if s['Type']['Value']==2 and s['Size']and s['Section']['Value']in sections}
    queue=[source['function']];bodies={};data_queue=[]
    while queue:
        name=queue.pop()
        if name in bodies:continue
        if name not in funcs:raise ValueError('callee body not compiled: '+name)
        symbol=funcs[name]
        if symbol['Binding']['Value']!=1:raise ValueError('callee not a global subprogram: '+name)
        spelling='__wk_btf_'+name.encode().hex();needle="('"+spelling+"') is safe for any args that match its prototype"
        matches=[line for line in verifier.splitlines()if needle in line]
        if len(matches)!=1:raise ValueError('positive global-body verdict missing: '+name)
        shape=elf_root(obj,name)
        if shape['exception_bytes']:raise ValueError('exception-entry dependency retained')
        if shape['function_values']:raise ValueError('function-valued immediate retained')
        if shape['implicit_packet_loads']:raise ValueError('implicit packet load retained')
        start,size=symbol['Value'],symbol['Size'];section=symbol['Section']['Value']
        if(start,size)!=(shape['root_start'],shape['root_bytes']):raise ValueError('independent symbol extent mismatch')
        relocs=[]
        for group in meta['Relocations']:
            if sections[group['SectionIndex']]['Info']!=section:continue
            for wrapped in group['Relocs']:
                r=wrapped['Relocation']
                if start<=r['Offset']<start+size:relocs.append(r)
        calls=call_offsets(bytes.fromhex(shape['code_hex']));edges=[]
        for offset in calls:
            rs=[r for r in relocs if r['Offset']==start+offset and r['Type']['Value']==10]
            if len(rs)!=1:raise ValueError('call target not established by an actual relocation')
            target=symbols[rs[0]['Symbol']['Value']]['Name']['Name']
            if target not in funcs:raise ValueError('callee body not compiled: '+target)
            edges.append(dict(offset=offset,target=target));queue.append(target)
        for r in relocs:
            target=symbols[r['Symbol']['Value']]
            flags=sections.get(target['Section']['Value'],{}).get('Flags',{}).get('Value',0)
            function_ref=target['Type']['Value']==2 or flags&4
            if function_ref and not any(r['Offset']==start+e['offset']and r['Type']['Value']==10 for e in edges):raise ValueError('non-call function reference retained')
            if flags&2 and not flags&4:data_queue.append(target['Section']['Value'])
        disassembly=subprocess.check_output(['llvm-objdump-18','-d','--section='+symbol['Section']['Name'],'--start-address='+str(start),'--stop-address='+str(start+size),'-'],input=obj).decode()
        bodies[name]=dict(symbol=symbol,shape=shape,edges=edges,positive_global_message=matches[0],disassembly=disassembly)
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
                if target['Type']['Value']==2 or flags&4:raise ValueError('function reference in reachable allocated data')
                if flags&2:data_queue.append(target['Section']['Value'])
    return dict(function=source['function'],source_facts=source['source_facts'],source_dependencies=source['source_dependencies'],load=load,bodies=bodies,reachable_data_sections=sorted(data_seen),LLVM=meta)


def measure(source,out):
    root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root));from runtime.measure.measurement import table
    source=source.resolve();out.mkdir(parents=True,exist_ok=True);raw=source/'helper-closure';raw.mkdir(exist_ok=True)
    prior=json.loads(gzip.decompress((source/'call-free-closure/proofs.json.gz').read_bytes()))
    selected=[p for p in prior if p.get('shape')and p['shape']['call_instructions']and not p['shape']['exception_bytes']]
    cache=Cache(root/'results/wk-cache',raw);proofs=[];records=[]
    for p in selected:
        row=dict(function=p['function'],id=p['id'],compiled=1,own_body_admitted=1,closure_complete=0,real_helper_bodies=0,status='not established')
        try:
            obj=cache.read_blob(p['load_object_SHA256']);recipe=p['verdict_recipe']
            key=verdict_key(obj,recipe['image'],recipe['btf'],recipe['loader'],recipe['protocol'])
            if key!=p['verdict_cache_key']:raise ValueError('actual loaded-object recipe mismatch')
            saved=cache.read(key)
            if saved is None:raise ValueError('actual verifier receipt unavailable')
            payload=saved[1];proof=audit(obj,p,json.loads(payload['json']),payload['verifier'].decode())
            proof.update(load_object_SHA256=p['load_object_SHA256'],verdict_cache_key=key,verdict_recipe=recipe,verifier_SHA256=hashlib.sha256(payload['verifier']).hexdigest())
            proofs.append(proof);row.update(closure_complete=1,real_helper_bodies=len(proof['bodies'])-1,status='real global callees closed in the exact admitted object')
        except(ValueError,KeyError,FileNotFoundError)as error:row['status']=str(error)
        records.append(row)
    table(out,'functions',records);table(out,'counts',[dict(examined_roots=len(records),compiled=len(records),own_body_admitted=len(records),closure_complete=sum(r['closure_complete']for r in records),real_helper_bodies=sum(r['real_helper_bodies']for r in records),new_original_compiles=0,new_KVM_calls=0,new_links=0)])
    (raw/'proofs.json.gz').write_bytes(gzip.compress(json.dumps(proofs).encode(),mtime=0));(raw/'reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    return records

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(measure(a.source,a.out)),flush=True)
