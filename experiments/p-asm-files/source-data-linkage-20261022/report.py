from pathlib import Path
import csv,json,collections
repo=Path(__file__).resolve().parents[3];out=Path(__file__).resolve().parent;raw=repo/'results/p-source-data-linkage-20261022'
summary=json.load(open(raw/'measurement-summary.json'));arms={a:{x['id']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','after']};roots=set(json.load(open(raw/'duplicate-closed-roots.json')));rows=[]
def row(kind,name,before='',after='',detail='',evidence=''):
 rows.append(dict(kind=kind,name=name,before=before,after=after,detail=detail,evidence=evidence))
for key in ['closure_complete','named']:
 row('whole_image',key,summary['metrics']['before'][key],summary['metrics']['after'][key],'Original denominator 20965; no losses','measurement-summary.json')
row('whole_image','compiled_originals',15341,15341,'62 paired source recompilations; same prepared source image','compile-summary.json')
row('scope','paired_roots',71,71,'Includes all structurally closed parents of changed source units','plan.json')
row('scope','fresh_KVM_loads',33,34,'3 exact prior loads reused before; 36 exact loads reused after; ELF and field-authority receipts match','verify.log')
row('scope','ready_load_objects',36,70,'All 34 selected duplicate-state refusals leave that barrier','before/preparation.json; after/preparation.json')
row('scope','duplicate_state_originals',171,137,'Selected 34 structurally closed roots contain 62 source functions; open closures remain open','duplicate-closed-roots.json; after-image-state.json')
row('compiler','LLVM','18.1.3','18.1.3','Extraction marks split source definitions weak_odr; component linker preserves their binding and compares mapped types and initializers','build-units-command.json; build-linker-command.json')
row('verifier','coverage_kernel','Linux 7.1.8 #10','Linux 7.1.8 #10','Legacy MAX_SUBPROGS 2048 versus upstream 256; newer argument tags absent. No kernel/verifier/budget change; full upstream-stock admission remains open.','graph-canonical/serial.log')
row('execution','oracle and BPF guests','Linux 7.1.8 #10 native','Linux 7.1.8 #6 eBPF','Separate guests; canonical SYSCALL TEST_RUN is unavailable, so canonical eBPF receipt is load only','graph-native/serial.log; graph-l1/serial.log; graph-summary.json')
for n,x in sorted(json.load(open(raw/'compile-summary.json')).items()):
 row('source_unit',n,x['before']['stage'],x['after']['stage'],'Same source function; only extraction data linkage and compatible definition coalescing differ','compile-'+n+'.json')
for ident,b in sorted(arms['before'].items()):
 a=arms['after'][ident];bm=b.get('verifier_message')or b.get('load_verifier_message')or b.get('verification','');am=a.get('verifier_message')or a.get('load_verifier_message')or a.get('verification','')
 row('paired_entry',b['function'],bm,am,'before_rc='+str(b.get('rc'))+'; after_rc='+str(a.get('rc'))+('; selected duplicate-state root'if b['function']in roots else''),'before/verdicts.json; after/verdicts.json')
for n in summary['gains']:row('closure_gain',n,'incomplete','complete','No original function removed from denominator','measurement-summary.json')
for x in json.load(open(raw/'host-controls/summary.json')):row('compiler_control',x['control'],'',x['verdict'],'Single source allocation and mutations; self/interior addresses; conflicting types, initializers, GEP offsets, symbols and strong definitions','host-controls/summary.json')
row('host_differential','existing helper/private-identity controls','',2049,'Independent strong mutable definitions remain refused; default mode unchanged','legacy-helper-controls.log')
for x in json.load(open(raw/'graph-summary.json')):
 row('KVM_differential',x['function']+' '+x['mode'],'',x['cases'],'rc='+str(x['rc'])+'; '+('load only'if x.get('load_only')else'unmodified do_timer and calc_global_load; all 64 fixture bytes equal to separate native run'),'graph-summary.json')
row('KVM_scope','controlled original state','','48 bytes','jiffies_64, calc_load_update, calc_load_tasks, avenrun; observe entire 64-byte fixture. Timestamp wrap neighborhoods, missed update intervals, active counts and tick increments. This is direct function execution, not a boot or interrupt test.','execution/do_timer/schema.json; execution/do_timer/requests')
row('native_alias','jiffies / jiffies_64','ffffffff81a07a40 / ffffffff81a07a40','5d6180 / 5d6180','Actual canonical linker alias retained by native oracle --defsym; no native body rewrite','native-data-alias.txt; native-oracle-alias.txt')
for n in ['do_timer','calc_global_load']:row('native_IR_identity',n,'canonical original','unchanged','llvm-diff succeeds for both original function bodies','execution/do_timer/native-unchanged-'+n+'.log')
row('integration','installed source extraction','62 frozen units','62 identical units','Installed tools replay all host controls and emit byte-identical selected kernel units','installed-host-controls/summary.json; installed-extract-comparison.json')
row('integration','installed do_timer link','frozen bitcode','identical bitcode','Same KVM-tested module','installed-link-comparison.json')
row('publication','commit and push','','blocked','Existing .git/index.lock inode 2360920, timestamp 2026-10-21 10:14:32 UTC; never removed or bypassed','publication.log')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=['kind','name','before','after','detail','evidence']);writer.writeheader();writer.writerows(rows)
assert len(summary['gains'])==16 and not summary['losses'];assert(out/'comparison.csv').stat().st_size<1_000_000
(out/'analysis.md').write_text('Per-function extraction now preserves shared source-data definitions with LLVM ODR linkage; linking retains one allocation and rejects conflicting types or initializers. **71 paired relinks and 67 fresh KVM loads** move **34 closed entries** past duplicate-state refusal and gain **16 complete closures: 3,264/20,965**, with **3,403 admitted bodies** and no losses. **6,145 host pairs** and **4,096 separate native/eBPF KVM comparisons of unchanged Linux `do_timer`/`calc_global_load` bodies and shared counter updates** pass; installed tools emit identical units and the tested module. Boot and upstream-stock admission remain open; coverage uses Linux 7.1.8 #10 with its legacy raised subprogram limit. Raw: `results/p-source-data-linkage-20261022/`. Commit/push remains blocked by the existing Git index lock. [CSV](comparison.csv).\n')
print(len(rows),'rows', (out/'comparison.csv').stat().st_size,'bytes')
