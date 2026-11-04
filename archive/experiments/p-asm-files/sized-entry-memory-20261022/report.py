from pathlib import Path
import collections,csv,json
repo=Path(__file__).resolve().parents[3]
out=Path(__file__).resolve().parent
raw=repo/'results/p-sized-entry-memory-20261022'
summary=json.load(open(raw/'measurement-summary.json'))
paired={arm:{x['id']:x for x in json.load(open(raw/arm/'verdicts.json'))}for arm in ['before','after']}
rows=[]
def row(kind,name,before='',after='',detail='',evidence=''):
 rows.append(dict(kind=kind,name=name,before=before,after=after,detail=detail,evidence=evidence))
for key in ['closure_complete','named']:
 row('whole_image',key,summary['metrics']['before'][key],summary['metrics']['after'][key],'Original-function denominator 20965; compiled originals 15341; no losses','measurement-summary.json')
row('whole_image','compiled_originals',15341,15341,'No source units recompiled; identical retained units in both arms','plan.json')
row('coverage_scope','selected_entries',115,115,'Entry contracts only; private caller/provider ABIs unchanged','census-all.tsv')
row('coverage_scope','fresh_KVM_loads',74,92,'18 before verdicts reuse exact load ELF and field-authority receipts','verify.log')
row('coverage_scope','ready_load_objects',92,92,'23 other attempts stop at linking/codegen in each arm','measurement-summary.json')
row('compiler','LLVM','18.1.3','18.1.3','Same BPF code generator and plugins; linker and source footprint rule change','build-command.json')
row('verifier','coverage_image','Linux 7.1.8 #10','Linux 7.1.8 #10','Legacy MAX_SUBPROGS 2048 versus upstream 256; newer argument tags absent. Full upstream-stock admission remains open. No kernel/verifier/budget changes.','graph-canonical/serial.log')
row('execution','separate_execution_image','','Linux 7.1.8 #6','Native oracle runs separately on canonical image; SYSCALL TEST_RUN is unavailable on coverage image, so it supplies load-only evidence','graph-l1/serial.log; graph-native/serial.log')
retained=json.load(open(repo/'results/p-finite-recursion-reach-20261022/after-image-state.json'))
for pattern,reason in [('R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_','Needs real typed object producers/context; byte-buffer inference grants no pointer authority.'),('The sequence of 8193 jumps is too complex.','No guessed source iteration caps or verifier budget change.'),('reference type','Largest tractable prototype class inspected; scalar read footprints recover minimum byte contracts.')]:
 count=sum(pattern in x.get('verifier_message','')for x in retained)
 row('priority',pattern,count,'',reason,'../p-finite-recursion-reach-20261022/after-image-state.json')
left=0
for ident,b in sorted(paired['before'].items()):
 a=paired['after'][ident]
 bm=b.get('verifier_message')or b.get('load_verifier_message')or b.get('verification','')
 am=a.get('verifier_message')or a.get('load_verifier_message')or a.get('verification','')
 left+=int('reference type' in bm and 'reference type' not in am)
 row('paired_entry',b['function'],bm,am,'before_rc='+str(b.get('rc'))+'; after_rc='+str(a.get('rc'))+'; same retained unit','before/verdicts.json; after/verdicts.json')
row('barrier_transition','unsized_pointer_to_pointer_checks',19,left,'11 leave the class; eight still expose an unsized parameter, including one later parameter','before/verdicts.json; after/verdicts.json')
row('compiler_controls','source_footprints','',35,'Qualified void, mandatory/optional/NULL-sensitive, volatile, atomic, offsets, pointer-load/explicit-role/address-space exclusions; unchanged instructions; idempotence','reader-controls.log')
for file,scope in [('graph-summary.json','non-NULL'),('null-graph-summary.json','literal NULL')]:
 for x in json.load(open(raw/file)):
  row('KVM_control',x['function']+' '+scope+' '+x['mode'],'',x.get('cases',0),'rc='+str(x.get('rc'))+'; '+('load only'if x.get('load_only')else'return and all 16 fixture bytes equal to separate native run'),file)
row('KVM_negative','undersized actual buffer','8 bytes','rejected','Caller requires 16 existing bytes; raw failure: invalid access to map value, value_size=64 off=56 size=16. No invalid native call executed.','short-graph-canonical/read_pair-after.verifier')
row('scope','kernel_decompression_execution','','open','KVM differentials exercise compiler controls, not original Linux decompression functions','execution-source.c')
for x in json.load(open(raw/'unchanged-bodies.json')):
 row('IR_comparison',x['function'],'source body','unchanged','llvm-diff compares original BPF control body against linked body','unchanged-body-'+x['function']+'.log')
for x in json.load(open(raw/'installed-link-comparison.json')):
 row('integration',x['function'],'frozen compiler','identical bitcode','Installed live linker integration agrees with measured frozen linker','installed-link-comparison.json')
row('publication','commit_and_push','','blocked','Existing .git/index.lock inode 2360920, timestamp 2026-10-21 10:14:32 UTC; never removed or bypassed','publication.log')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=['kind','name','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
assert left==11 and not summary['gains'] and not summary['losses']
assert(out/'comparison.csv').stat().st_size<1_000_000
(out/'analysis.md').write_text('Ordinary scalar loads now retain checked byte-buffer extents, including qualified `void *`, at selected entries. **115 paired relinks and 166 fresh KVM loads** move **11 functions** from unsized-pointer prototype refusal to ordinary pointer checks; whole-image coverage remains **3,248/20,965 complete closures and 3,388 admitted bodies (+0; no losses)**. **35 compiler controls**, **8,192 separate native/eBPF KVM control comparisons**, and an undersized-buffer rejection pass. Linux decompression execution and upstream-stock admission remain open; the coverage kernel is Linux 7.1.8 #10 with its legacy raised subprogram limit. Raw: `results/p-sized-entry-memory-20261022/`. Commit/push remains blocked by the existing Git index lock. [CSV](comparison.csv).\n')
print(len(rows),'rows', (out/'comparison.csv').stat().st_size,'bytes')
