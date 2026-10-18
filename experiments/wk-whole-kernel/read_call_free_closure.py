"""Replay closure claims from captured LLVM views, without cache or ELF parser."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,re

def readback(raw,out):
    proofs=json.loads(gzip.decompress((raw/'proofs.json.gz').read_bytes()))
    claimed={r['function']for p in sorted(out.glob('functions*.csv'))for r in csv.DictReader(p.open())if r['closure_complete']=='1'}
    accepted={};receipts=[]
    for proof in proofs:
        if 'LLVM'not in proof:continue
        name=proof['function'];source=proof['source_facts'];view=proof['LLVM'];symbol=view['root']
        assert not source['internal_callees']and all(source[k]=='0'for k in ['donor_calls','indirect_calls','asm_sites'])
        dependencies=proof['source_dependencies']
        assert not dependencies['callees']and all(dependencies[k]=='0'for k in ['indirect','assembly'])
        assert proof['load']['rc']==0 and proof['load']['stage']=='load'
        assert proof['verifier_global_name']in [name,'__wk_btf_'+name.encode().hex()]
        assert ("('"+proof['verifier_global_name']+"') is safe for any args that match its prototype")in proof['verifier_global_line']
        recipe=proof['verdict_recipe'];identity=hashlib.sha256(json.dumps(recipe,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        assert identity==proof['verdict_cache_key']and recipe['object']==proof['load_object_SHA256']
        assert symbol['Name']['Name']==name and symbol['Type']['Value']==2
        assert not view['exception_bytes']and not any(r['function']or r['executable']for r in view['root_relocations'])
        code=bytearray()
        for line in view['disassembly'].splitlines():
            fields=line.split('\t')
            if len(fields)<3 or not re.fullmatch(r'\s*[0-9a-f]+:',fields[0]):continue
            octets=fields[1].strip().split()
            assert octets and all(re.fullmatch('[0-9a-f]{2}',s)for s in octets)
            code.extend(bytes.fromhex(''.join(octets)))
            assert not re.search(r'\bcall(?:x)?\s',' '.join(fields[2:]))
        assert len(code)==symbol['Size']and code.hex()==proof['shape']['code_hex']
        assert name not in accepted
        accepted[name]=proof
        receipts.append(dict(function=name,id=proof['id'],root_bytes=len(code),root_code_SHA256=hashlib.sha256(code).hexdigest(),result='independent LLVM view and exact global receipt agree',new_KVM_calls=0,new_compiler_calls=0))
    assert set(accepted)==claimed,(len(accepted),len(claimed))
    with(out/'independent-readback.csv').open('w',newline='')as f:
        w=csv.DictWriter(f,list(receipts[0]),lineterminator='\n');w.writeheader();w.writerows(receipts)
    assert(out/'independent-readback.csv').stat().st_size<=1000000
    return dict(closures=len(accepted),independent_rows=len(receipts),new_KVM_calls=0,new_compiler_calls=0)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('raw',type=Path);parser.add_argument('out',type=Path);args=parser.parse_args()
    print(json.dumps(readback(args.raw,args.out)),flush=True)
