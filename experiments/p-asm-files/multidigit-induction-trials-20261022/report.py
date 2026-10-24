from pathlib import Path
import collections,csv,gzip,json,re

r=Path('/workspaces/repository')
raw=r/'results/p-multidigit-induction-20261022'
out=Path(__file__).resolve().parent
m=json.load(open(raw/'measurement-summary.json'))
assert not m['gains'] and not m['losses'],m
assert m['metrics']['before']['named']==3398 and m['metrics']['after']['named']==3399
assert m['metrics']['before']['closure_complete']==m['metrics']['after']['closure_complete']==3232
columns=['kind','item','before','after','delta','detail'];rows=[]
def add(kind,item,before='',after='',detail=''):
    rows.append(dict(zip(columns,[kind,item,before,after,after-before if isinstance(before,int) and isinstance(after,int) else '',detail])))
for key in ['roots','candidates','program_loads','named','closure_complete']:
    add('paired_19_owner_bank',key,m['metrics']['before'][key],m['metrics']['after'][key])
add('installed_whole_image','compiled_originals',15341,15341,'20965 original image functions; candidate remains outside product')
add('installed_whole_image','admitted_original_bodies',3399,3399)
add('installed_whole_image','complete_original_closures',3232,3232)
add('fresh_comparison','new_admitted_body','',1,'acpi_info_matches_ids: admitted body evidence at load 16157; the complete load still fails')
add('fresh_comparison','unreproduced_retained_admission','',1,'zone_absent_pages_in_node: both fresh arms refuse duplicate memblock state at component linking; old retained bank is unchanged')
pair={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','after']}
changed=0;transitions=collections.Counter()
for name,b in sorted(pair['before'].items()):
    a=pair['after'][name]
    def stop(x):return x.get('load_verifier_message')or x.get('verifier_message','')
    before,after=stop(b),stop(a)
    if before!=after:transitions[before,after]+=1
    files=[raw/arm/'load-objects'/(str(b['id'])+'.o.gz')for arm in ['before','after']]
    different=all(p.exists()for p in files)and gzip.decompress(files[0].read_bytes())!=gzip.decompress(files[1].read_bytes())
    changed+=different
    detail=dict(before_rc=b.get('rc'),after_rc=a.get('rc'),before_instructions=b.get('load_instructions'),after_instructions=a.get('load_instructions'),before_failure_instruction=b.get('verifier_instruction'),after_failure_instruction=a.get('verifier_instruction'),ELF_changed=bool(different))
    add('paired_root',name,before,after,json.dumps(detail,separators=(',',':')))
add('paired_cohort','changed_ELFs','',changed)
for (before,after),count in sorted(transitions.items()):add('first_failure_transition',str(count),before,after,'root count; no completed closure gained')
for arm in ['before','after']:
    p=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(raw/'verify.log').read_text(),re.M)
    assert p;add('fresh_KVM_loads',arm,'',int(p[3]),'exact full-ELF and field-authority reuses '+p[2])
sources=json.load(open(raw/'sources.json'));candidates=json.load(open(raw/'candidate-names.json'));markers=json.load(open(raw/'source-markers.json'))
add('census','retained_loop_and_verifier_limit_roots','',len(sources),'C++ analysis of extracted original source; this is the tested frontier, not the entire possible compiler footprint')
add('census','candidate_owners',len(candidates),len(markers),'19 source replays in each arm; induction reconstruction is emitted in 17')
for name,lines in sorted(markers.items()):add('transformed_owner',name,'',len(lines),' ; '.join(lines))
whole={line.split(',')[0]for line in(raw/'whole-source-census.csv').read_text().splitlines()}
state={x['function']:x for x in json.load(open(r/'results/p-shift-loop-progress-20261022/retained-image-state.json'))}
closed=set(json.load(open(r/'results/p-source-address-arithmetic-20261022/actual-source-closed.json')))
add('uninstalled_footprint','possible_source_owners','',len(whole),'C++ whole-source census; not all candidates have been recompiled or measured')
add('uninstalled_footprint','compiled_possible_owners','',sum(state.get(n,{}).get('compiled',False)for n in whole))
add('uninstalled_footprint','source_closed_possible_owners','',len(whole&closed))
h=json.load(open(raw/'controls/summary.json'));assert h['equal']and h['host_pairs']==49152
add('host_comparison','ordinary_inputs','',h['host_pairs'],'three original-C/transformed-IR functions; digit widths 3/7/11/23; returns and modified bytes equal; no KVM execution credit')
h=json.load(open(raw/'controls/boundary-summary.json'));assert h['equal']and h['pairs']==24
add('host_comparison','carry_boundaries','',h['pairs'],'counts 8388607..8388610; widths 11/23; source unsigned wrap, returns and modified bytes equal')
assert 'COMPLETED,61,errors,0'in(raw/'regressions.log').read_text()
add('host_compiler_controls','existing_loop_controls',61,61)
add('KVM_execution','completed_native_eBPF_pairs',0,0,'admission only; no original-kernel differential execution was performed; candidate withheld')
add('toolchain','compiler','','LLVM 18.1.3; BPF v3','frozen compiler; unchanged verifier semantics and budgets')
add('kernel','admission','','Linux 7.1.8 #10','legacy MAX_SUBPROGS=2048 versus upstream 256; upstream-stock complete admission remains open')
add('publication','existing_index_lock','','blocked','inode 2360920 since 2026-10-21 10:14:32 UTC; no lock removed')
with(out/'comparison.csv').open('w',newline='')as f:
    writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Net whole-image gain: 0 bodies/0 complete closures**; the installed bank remains **15,341/20,965 compiled units, 3,399 admitted bodies and 3,232 complete closures**. In 61 paired relinks, multi-digit iterator counter reconstruction changes '+str(changed)+' ELFs and admits `acpi_info_matches_ids` over the fresh baseline (3,398 to 3,399 bodies), with no closure gain. Both fresh arms fail to reproduce `zone_absent_pages_in_node` because linking refuses duplicate `memblock` state. '+str(sum(transitions.values()))+' roots change their first diagnostic. All 49,176 host comparison pairs and 61 controls pass; KVM checks admission only. The candidate is withheld: its wider footprint and execution behavior remain unmeasured. [CSV](comparison.csv) lists paired roots and next barriers. Raw: `results/p-multidigit-induction-20261022/`. The existing Git index lock blocks commit/push.\n')
print('unchanged installed coverage; paired ELFs changed',changed,'first diagnostics changed',sum(transitions.values()),'CSV rows',len(rows))
