"""Replay real-helper closure evidence from LLVM output; no cache/ELF parser."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,re


def replay(proof):
    source=proof['source_facts'];deps=proof['source_dependencies']
    assert not source['internal_callees']and all(source[k]=='0'for k in ['donor_calls','indirect_calls','asm_sites'])
    assert not deps['callees']and deps['indirect']==deps['assembly']=='0'
    return replay_bodies(proof)


def replay_bodies(proof):
    """Independently replay emitted-body closure, without source-leaf claims."""
    assert proof['load']['rc']==0 and proof['load']['stage']=='load'
    recipe=proof['verdict_recipe'];assert recipe['object']==proof['load_object_SHA256']
    assert hashlib.sha256(json.dumps(recipe,sort_keys=True,separators=(',',':')).encode()).hexdigest()==proof['verdict_cache_key']
    meta=proof['LLVM'];sections={s['Section']['Index']:s['Section']for s in meta['Sections']};symbols=[s['Symbol']for s in meta['Symbols']]
    assert not any(s['Name']['Name']=='.ebpfos.exceptions'and s['Size']for s in sections.values())
    actual={s['Name']['Name']:s for s in symbols if s['Type']['Value']==2}
    todo=[proof['function']];seen=set();data_todo=[]
    while todo:
        name=todo.pop()
        if name in seen:continue
        assert name in proof['bodies'],'dependency not compiled: '+name
        seen.add(name);body=proof['bodies'][name];symbol=actual[name]
        assert body['symbol']==symbol and symbol['Binding']['Value']==1 and symbol['Size']>0
        line="('__wk_btf_"+name.encode().hex()+"') is safe for any args that match its prototype"
        assert line in body['positive_global_message'],'positive global-body verdict missing'
        code=bytearray()
        for line in body['disassembly'].splitlines():
            f=line.split('\t')
            if len(f)>=3 and re.fullmatch(r'\s*[0-9a-f]+:',f[0]):code.extend(bytes.fromhex(f[1]))
        assert len(code)==symbol['Size']and code.hex()==body['shape']['code_hex']
        relocs=[w['Relocation']for g in meta['Relocations']if sections[g['SectionIndex']]['Info']==symbol['Section']['Value']for w in g['Relocs']if symbol['Value']<=w['Relocation']['Offset']<symbol['Value']+symbol['Size']]
        edges=[];pos=0;start=symbol['Value']
        while pos<len(code):
            op,regs=code[pos:pos+2]
            assert not(op&7==0 and op&0xe0 in [0x20,0x40])
            if op&0xf0==0x80 and op&7 in [5,6]:
                assert op==0x85 and regs>>4==1,'native/indirect call retained'
                matches=[r for r in relocs if r['Offset']==start+pos and r['Type']['Value']==10]
                assert len(matches)==1
                target=symbols[matches[0]['Symbol']['Value']]['Name']['Name']
                assert target in actual and target in proof['bodies'],'dependency not compiled: '+target
                edges.append(dict(offset=pos,target=target));todo.append(target)
            if op==0x18:
                assert regs>>4!=4 and pos+16<=len(code)and code[pos+8]==0
                pos+=16
            else:pos+=8
        assert edges==body['edges']
        for r in relocs:
            target=symbols[r['Symbol']['Value']];flags=sections.get(target['Section']['Value'],{}).get('Flags',{}).get('Value',0)
            if target['Type']['Value']==2 or flags&4:assert any(r['Offset']==start+e['offset']and r['Type']['Value']==10 for e in edges)
            if flags&2 and not flags&4:data_todo.append(target['Section']['Value'])
    data_seen=set()
    while data_todo:
        index=data_todo.pop()
        if index in data_seen:continue
        data_seen.add(index)
        for g in meta['Relocations']:
            if sections[g['SectionIndex']]['Info']!=index:continue
            for w in g['Relocs']:
                target=symbols[w['Relocation']['Symbol']['Value']];flags=sections.get(target['Section']['Value'],{}).get('Flags',{}).get('Value',0)
                assert target['Type']['Value']!=2 and not flags&4,'function reference in reachable data'
                if flags&2:data_todo.append(target['Section']['Value'])
    assert seen==set(proof['bodies'])and sorted(data_seen)==proof['reachable_data_sections']
    return dict(function=proof['function'],closed_bodies=len(seen),real_helpers=len(seen)-1,result='full LLVM extents,call targets,data reach andpositive global verdicts agree',new_compiler_calls=0,new_KVM_calls=0)


def readback(raw,out):
    proofs=json.loads(gzip.decompress((raw/'proofs.json.gz').read_bytes()));rows=[replay(p)for p in proofs]
    claimed={r['function']for r in csv.DictReader((out/'functions.csv').open())if r['closure_complete']=='1'}
    assert {r['function']for r in rows}==claimed
    with(out/'independent-readback.csv').open('w',newline='')as f:w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(readback(a.raw,a.out)),flush=True)
