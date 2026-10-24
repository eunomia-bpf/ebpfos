from pathlib import Path
import csv,gzip,json,re
r=Path('/workspaces/repository');raw=r/'results/p-multidigit-source-counters-20261023';out=r/'experiments/p-asm-files/multidigit-source-counters-20261023'
m=json.load(open(raw/'frontier-measurement-summary.json'));metrics=m['metrics'];pair={a:{x['function']:x for x in json.load(open(raw/b/'verdicts.json'))}for a,b in [('before','frontier-before'),('after','frontier')]};rows=[]
metrics['before']=metrics['frontier-before'];metrics['after']=metrics['frontier']
columns=['kind','item','before','after','delta','detail']
def add(kind,item,before='',after='',detail=''):
 rows.append(dict(zip(columns,[kind,item,before,after,after-before if isinstance(before,int)and isinstance(after,int)else'',detail])))
for item,k in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
 add('whole_image',item,metrics['retained'][k],metrics['after'][k],'installed bank versus candidate')
 add('isolated_rule',item,metrics['before'][k],metrics['after'][k],'matched current-source baseline versus candidate')
add('whole_image','compiled_original_units',15341,15341,'20965 original image functions; no newly available source bodies')
changes=transitions=loadgains=loadlosses=0
message=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('load_verifier_note','')
for name,b in sorted(pair['before'].items()):
 a=pair['after'][name];p=[raw/('frontier-before'if arm=='before'else'frontier')/'load-objects'/(str(a['id'])+'.o.gz')for arm in ['before','after']];different=all(x.exists()for x in p)and gzip.decompress(p[0].read_bytes())!=gzip.decompress(p[1].read_bytes());changes+=different;transitions+=message(b)!=message(a);loadgains+=a.get('rc')==0 and b.get('rc')!=0;loadlosses+=b.get('rc')==0 and a.get('rc')!=0
 detail=dict(id=a['id'],ELF_changed=different,before_rc=b.get('rc'),after_rc=a.get('rc'),before_failure=message(b),after_failure=message(a),before_class=b.get('load_verifier_class')or b.get('verifier_class'),after_class=a.get('load_verifier_class')or a.get('verifier_class'),before_own_body=b.get('own_body_verdict'),after_own_body=a.get('own_body_verdict'),before_instructions=b.get('load_instructions'),after_instructions=a.get('load_instructions'))
 add('paired_root',name,b.get('rc','setup_refusal'),a.get('rc','setup_refusal'),json.dumps(detail,separators=(',',':')))
for a in ['before','after']:
 for k in ['roots','candidates','program_loads','closed_program_loads']:add('cohort_'+a,k,'',metrics[a][k])
add('cohort','changed_ELFs','',changes);add('cohort','changed_first_failures','',transitions);add('cohort','program_load_gains','',loadgains);add('cohort','program_load_losses','',loadlosses)
for kind,key in [('new_complete_closure','whole_image_gains'),('lost_complete_closure','whole_image_losses'),('new_admitted_body','body_gains'),('lost_admitted_body','body_losses')]:
 for n in m[key]:add(kind,n,0 if kind.startswith('new')else 1,1 if kind.startswith('new')else 0)
for arm in ['before','after']:
 for barrier,count in sorted(metrics[arm]['stops'].items()):add('next_barriers_'+arm,barrier,'',count,'full paired-root stop census; per-root raw failures retained above')
summary=json.load(open(raw/'all-compile-summary.json'));add('withheld_broad_C++_source_census','affine_candidate_owners','',912,'621 compiled; every 226 source-closed owner selected, including 107 already admitted')
add('withheld_broad_source_recompile','successes',sum(x['before']['stage']=='compiled'for x in summary.values()),sum(x['after']['stage']=='compiled'for x in summary.values()))
add('withheld_broad_source_recompile','ZSTD_buildSeqTable','stack arguments unsupported','stack arguments unsupported','same earlier codegen refusal; installed unit retained')
add('installed_source_recompile','owners','',len(json.load(open(raw/'frontier-names.json'))),'source-derived modular affine recurrences; no function-name conditions')
assert 'MULTIDIGIT_HOST_PASS pairs=81920'in(raw/'leaf-controls.log').read_text();assert 'MULTIDIGIT_CARRY_BOUNDARIES_PASS pairs=40'in(raw/'leaf-controls.log').read_text();assert 'COMPLETED,61,errors,0'in(raw/'leaf-regressions.log').read_text()
add('host_controls','modular_affine_pairs','',81920,'five source functions, 4096 inputs, digit widths 3/7/11/23; 8/16/32/64-bit source state')
add('host_controls','default_carry_boundary_pairs','',40,'counts 8388607 through 8388610, digit widths 11/23, all outputs and buffer bytes equal')
add('host_controls','existing_loop_cases','',61)
execution=json.load(open(raw/'graph-hid-summary.json'));assert len(execution)==2 and all(x['cases']==4096 and x['return_and_all_bytes_equal']for x in execution)
for x in execution:add('KVM_differential','zlib_adler32_'+x['arm'],'',x['cases'],'native Linux runs separately on #10; eBPF executes on #6, built from unbound source against matching #6 BTF; returns and all 256 buffer bytes equal; candidate actually uses two-digit reconstruction')
for arm,file in [('frontier-before','verify-frontier.log'),('frontier','verify-frontier.log')]:
 text=(raw/file).read_text();q=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',text,re.M);assert q;add('fresh_KVM_load_requests',arm,'',int(q[3]),q[2]+' exact full-ELF/field-authority reuses or checkpoints; retries below');add('KVM_transport_retries',arm,'',text.count('guest boot/transport incomplete'),'raw serial retained; only missing loads retried')
# Keep the broad, withheld replay visible beside the installed frontier batch.
broad=json.load(open(raw/'measurement-summary.json'))
for a in ['before','after']:
 for key in ['named','closure_complete','program_loads']:add('withheld_broad_'+a,key,'',broad['metrics'][a][key],'538 roots/533 loadable; this bank was not installed')
for phase,file in [('before','verify.log'),('after','verify-after.log')]:
 text=(raw/file).read_text();q=re.search(r'^'+phase+r' roots (\d+) reused (\d+) KVM (\d+)',text,re.M);assert q
 add('withheld_broad_fresh_KVM_requests',phase,'',int(q[3]),q[2]+' exact full-ELF/field-authority reuses; missing/incomplete transports retried')
 add('withheld_broad_transport_retries',phase,'',text.count('guest boot/transport incomplete'))
add('withheld_broad_controller','baseline_sequential_exit','',143,'baseline completed all 538 verdicts; controller intentionally stopped before redundant candidate phase; independent candidate controller completed with exit 0')
for key in ['body_gains','body_losses','whole_image_gains','whole_image_losses','isolated_body_gains','isolated_body_losses']:
 for name in broad[key]:add('withheld_broad_'+key,name,'',1)
for name in ['hidinput_count_leds','acpi_info_matches_ids','zlib_adler32']:
 x=next(x for x in json.load(open(raw/'leaf-controls-image/verdicts.json'))if x['function']==name)
 add('leaf_rule_KVM_control',name,'',x.get('rc'),json.dumps(dict(global_root_verified=x.get('global_root_verified'),own_body_verdict=x.get('own_body_verdict'),log_level=x.get('verifier_log_level'),failed_subprogram=x.get('failed_subprogram')),separators=(',',':')))
assert all(json.load(open(raw/'execution-leaf-artifact-equivalence.json')).values())
add('execution_reuse','leaf_vs_tested_checksum_artifacts','identical','identical','both full BPF ELFs, requests and layouts are byte-for-byte equal; no cross-image bindings reused')
add('new_body_execution','acpi_info_matches_ids',0,0,'own body admitted; whole closure still stops in strcmp; checksum is a differential compiler control, not execution of this function')
add('host_controls','nested_parent_refused','',4,'each digit-width run asserts parent loops are excluded and narrow affine backedges retain passthrough normalization')
add('compiler','identity','','LLVM 18.1.3; BPF v3','C++ source, LLVM analyses/IR transformation, normal pipeline/linker/codegen')
add('admission_kernel','identity','','Linux 7.1.8 #10','real KVM; legacy MAX_SUBPROGS=2048 versus upstream 256; approved generic typed-store/global-contract extensions; no verifier/budget changes')
add('source_build','distinct_tested_project_dependencies','',len(json.load(open(raw/'tested-dependencies.json'))))
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
body=metrics['after']['named']-metrics['retained']['named'];closed=metrics['after']['closure_complete']-metrics['retained']['closure_complete'];isolatedbody=metrics['after']['named']-metrics['before']['named'];isolatedclosed=metrics['after']['closure_complete']-metrics['before']['closure_complete']
(out/'analysis.md').write_text(f'**Whole-image gain: {body:+} admitted body/{closed:+} complete closures, now {metrics["after"]["named"]:,}/{metrics["after"]["closure_complete"]:,} (15,341/20,965 compiled).** Generic C++ lowering reconstructs modular affine counters from multiple numeric iterators in leaf loops and preserves narrow-word normalization. Eighteen frontier functions and 62 paired relinks add `acpi_info_matches_ids` body admission; its closure next stops in `strcmp`, so no execution of that function is claimed. There are no body or closure losses in this batch. The broad replay is withheld because recompiling existing units loses prior body evidence; excluding outer loops restores HID’s independent body check. Controls pass 81,920 modular comparisons, 40 carry-boundary comparisons, 61 existing cases and 4,096 separately run native/eBPF checksum inputs. KVM admission uses #10 with its legacy 2,048-subprogram limit; checksum execution uses matching-BTF #6. [CSV](comparison.csv); raw: `results/p-multidigit-source-counters-20261023/`. The existing Git index lock blocks commit/push.\n')
(raw/'paired-summary.json').write_text(json.dumps(dict(changed_ELFs=changes,changed_first_failures=transitions,load_gains=loadgains,load_losses=loadlosses,CSV_rows=len(rows)),indent=2));print('report',len(rows),'rows',body,closed,flush=True)
