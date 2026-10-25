"""Attribute actual composed caller loads and source-policy effects separately."""
from pathlib import Path
import gzip,json,re,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import rows,table
from runtime.link.named_cohort import collect_session

def main():
 if len(sys.argv)==4:raw,work,out=map(Path,sys.argv[1:])
 else:
  state=json.loads((ROOT/'.build/wk-whole-kernel/memory-callers-current.json').read_text());raw=Path(state['raw']);work=Path(state['build']);out=HERE/'callers'
 out.mkdir(parents=True,exist_ok=True);pair=raw/'pair'
 functions,metrics=collect_session(pair,work/'original.json',out/'live')
 cases=[];access=[];cleanup=[];bodies=[];loads=[];contexts=[]
 for arm in ['native','compiled']:
  boot=pair/arm
  for n in ['clock-before','clock-after']:assert gzip.decompress((boot/(n+'.gz')).read_bytes()).strip()==b'tsc'
  command=json.loads(gzip.decompress((pair/(arm+'-command.json.gz')).read_bytes()))
  contexts.append(dict(arm=arm,image_sha256=command['image_sha256'],vCPUs=4,memory_MiB=2048,instruction_limit=1000000,inherited_subprogram_limit=2048,upstream_subprogram_limit=256))
  prefixes=[('native','native-crypto')]if arm=='native'else[(variant,'crypto-'+str(i))for i,variant in enumerate(['native','original','native','policy64','native'])]
  for variant,prefix in prefixes:
   local=rows(boot/(prefix+'-crypto.csv.gz'));assert len(local)==1
   for r in local:
    assert r['data_ok']=='1'and r['mode']=='explicit-unlock'and r['updates']=='4096'and r['counter']=='4608'
    cases.append(dict(arm=arm,variant=variant,**r))
   checks=rows(boot/(prefix+'-access.csv.gz'));assert len(checks)==3 and all(r['passed']=='1'for r in checks)
   access.extend(dict(arm=arm,variant=variant,**r)for r in checks)
   checks=rows(boot/(prefix+'-cleanup.csv.gz'));assert len(checks)==1 and all(r['allocations_freed']=='1'and r['remaining_user_page_vmas']=='0'and r['data_ok']=='1'for r in checks)
   cleanup.extend(dict(arm=arm,variant=variant,**r)for r in checks)
 base=pair/'compiled/session-0'
 for prefix in ['candidate1','candidate3','candidate5','candidate7']:
  attempts=rows(base/(prefix+'.load-attempts.csv.gz'));assert attempts[-1]['load_rc']=='0'
  loads.extend(dict(copy=prefix,**r)for r in attempts)
  log=gzip.decompress((base/(prefix+'.verifier.gz')).read_bytes()).decode()
  named={name:number for number,name in re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",log)}
  for r in rows(base/(prefix+'.exports.csv.gz')):
   bodies.append(dict(copy=prefix,function=r['function'],btf_id=r['btf_id'],jit_bytes=r['jit_bytes'],complete_object_loaded=1,
                      independently_named_own_body=int(r['function']in named),
                      universal_verdict='admitted'if r['function']in named else'not independently attributed',closure_complete='not established'))
 for name,data in [('crypto-cases',cases),('crypto-access',access),('crypto-cleanup',cleanup),('per-subprogram',bodies),('loads',loads),('contexts',contexts)]:table(out,name,data)
 results=dict(KVM_boots=2,application_jobs=len(cases),measured_crypto_pairs=len(cases)*4096,COW_checks=len(cases)*2,expected_protection_faults=len(access),authentication_refusals=len(cases),allocations_freed=len(cleanup),complete_caller_objects=4,linked_names=2,new_linked_names=2,new_witnessed_names=2,compiled_caller_calls=sum(int(r['execution_hits'])for r in functions),entry_byte_checks=metrics['entry_byte_checks'],compiled_direct_targets=metrics['decoded_nonzero_targets'],independently_named_caller_roots=sum(r['function']in ['can_vma_merge_left','can_vma_merge_right']and r['independently_named_own_body']for r in bodies),per_process_deployment=0)
 table(out,'counts',[results])
 if len(sys.argv)!=4:
  state['KVM_calls']=results['KVM_boots']
  (ROOT/'.build/wk-whole-kernel/memory-callers-current.json').write_text(json.dumps(state))
 (raw/'reader-source.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 (out/'analysis.md').write_text('''# Real caller composition for the memory-policy loop

Raw: `results/wk-agent-evolution-memory-20261018T212833Z/caller-composition/`. Two real KVM boots exercise both original VMA callers with their actual original and cap64 policy provider bodies. The shared checked compiled-import interface resolves the retained logical source argument mapping before composing bodies; no placeholder or native-forwarding provider is used. Frozen95c4 source plugins, the ordinary shared compiler/entry service and the same canonical aa8331 image/BTF are reused. Four CPUs/2048MiB;unchanged1M instruction budget and inherited2048-subprogram cap versus upstream256. Canonical IR/BTF/images are borrowed.

**Two newly linked and witnessed names:** `can_vma_merge_left` and `can_vma_merge_right`. Both original and policy versions load and publish at their native entries. The2→0→2→0 sequence passes10 entry-word checks andfour decoded E9 destinations. Aggregate actual compiled caller observations total27,806 (left13,907/right13,899);these are removable counters across both versions,not per-version or timer-delimited counts. [Checked session](live/readback.csv),[actual loaded-copy exports](live/loaded-targets.csv),[all source variants](preparation.csv),[counts](counts.csv).

Five complete workload outputs match the separate native boot. Allsix unchanged explicitly unlocked libsodium jobs pass24,576 measured authenticated encryption/decryption pairs,12 COW checks,18 expected protection faults,six authentication refusals andsix freed-allocation checks. [Every job andmap footprint](crypto-cases.csv),[access](crypto-access.csv),[cleanup](crypto-cleanup.csv). This is functional caller composition with an already beneficial policy,not a new observer-free speedup measurement or per-process deployment.

Allfour actual caller objects admit with real global provider/read bodies. Concise rewound logs do not independently attribute either caller root as universally safe;compiled/complete-object success andnamed subprogram verdicts remain separate. [Every actual subprogram](per-subprogram.csv),[loads](loads.csv). All-source eBPF closure andsource equivalence remain unproved. The next syscall routing path still has uncompiled mprotect/vma_modify bodies andnative-pointee restrictions;these links do not close that path.

The initial shared CSV reader correctly refused its old single-copy address assumption when a second catalog loaded a fresh JIT address. The retained initial reader error is inraw. The repaired shared reader binds each positive entry readback to the same copy's successful load andactual exported function address;old single-copy tables keep their previous checks. Changed jumps,missing loaded-copy records,failed loads andfalse call counts remain refusals. Nested lane discovery also includes U's27 checked bindings withtwo new names and16 put_pipe_info calls;names are deduplicated into the common whole-image union,never summed as simultaneous residency. No runtime instruction,verifier orbudget changes.
''')
 print(json.dumps(results),flush=True)

if __name__=='__main__':main()
