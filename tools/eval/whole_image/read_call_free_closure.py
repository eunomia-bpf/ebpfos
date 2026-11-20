"""Report captured closure claims and LLVM metadata without an admission verdict."""
from pathlib import Path
import argparse,csv,gzip,json,re
from tools.common import write_csv_stream


def readback(raw,out):
    proofs=json.loads(gzip.decompress((raw/'proofs.json.gz').read_bytes()))
    claimed={r['function'] for p in sorted(out.glob('functions*.csv'))
             for r in csv.DictReader(p.open()) if r['closure_complete']=='1'}
    seen=set();receipts=[]
    fields=['function','id','claimed','llvm_available','duplicate_observation','source_call_free',
            'source_dependencies_closed','load_rc','load_stage','receipt_name_matches','receipt_text_matches',
            'llvm_root_name_matches','llvm_root_type','has_exception_bytes','executable_relocations',
            'root_bytes','llvm_size','size_matches','bytes_match','call_instructions','result',
            'new_KVM_calls','new_compiler_calls']
    for proof in proofs:
        name=proof['function']
        row={key:None for key in fields}
        row.update(function=name,id=proof['id'],claimed=name in claimed,llvm_available='LLVM' in proof,
                   duplicate_observation=name in seen,result='saved observations; no independent proof performed',
                   new_KVM_calls=0,new_compiler_calls=0)
        if 'LLVM' in proof:
            source=proof['source_facts'];view=proof['LLVM'];symbol=view['root']
            dependencies=proof['source_dependencies'];global_name=proof['verifier_global_name']
            code=bytearray();calls=0
            for line in view['disassembly'].splitlines():
                parts=line.split('\t')
                if len(parts)<3 or not re.fullmatch(r'\s*[0-9a-f]+:',parts[0]):continue
                code.extend(bytes.fromhex(''.join(parts[1].strip().split())))
                calls+=bool(re.search(r'\bcall(?:x)?\s',' '.join(parts[2:])))
            row.update(source_call_free=not source['internal_callees'] and all(source[k]=='0' for k in ['donor_calls','indirect_calls','asm_sites']),
                source_dependencies_closed=not dependencies['callees'] and all(dependencies[k]=='0' for k in ['indirect','assembly']),
                load_rc=proof['load']['rc'],load_stage=proof['load']['stage'],
                receipt_name_matches=global_name in [name,'__wk_btf_'+name.encode().hex()],
                receipt_text_matches=("('"+global_name+"') is safe for any args that match its prototype") in proof['verifier_global_line'],
                llvm_root_name_matches=symbol['Name']['Name']==name,llvm_root_type=symbol['Type']['Value'],
                has_exception_bytes=bool(view['exception_bytes']),
                executable_relocations=sum(bool(r['function'] or r['executable']) for r in view['root_relocations']),
                root_bytes=len(code),llvm_size=symbol['Size'],size_matches=len(code)==symbol['Size'],
                bytes_match=code.hex()==proof['shape']['code_hex'],call_instructions=calls)
            seen.add(name)
        receipts.append(row)
    with(out/'independent-readback.csv').open('w',newline='')as stream:
        write_csv_stream(stream,receipts,fields)
    return dict(claimed_closures=len(claimed),observed_llvm_names=len(seen),observation_rows=len(receipts),
                unobserved_claims=sorted(claimed-seen),independent_proof_performed=False,new_KVM_calls=0,new_compiler_calls=0)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('raw',type=Path);parser.add_argument('out',type=Path);args=parser.parse_args()
    print(json.dumps(readback(args.raw,args.out)),flush=True)
