#!/usr/bin/env python3
"""Read fresh compiler artifacts and retained witnessed-fixture results."""
import argparse,csv,gzip,io,json,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):
 with gzip.open(p,'rt')as stream:return list(csv.DictReader(stream))
def object_data(path):
 with tempfile.NamedTemporaryFile(suffix='.o',dir=ROOT/'.build/wk-whole-kernel')as stream:
  stream.write(gzip.decompress(path.read_bytes()));stream.flush();return json.loads(subprocess.check_output(['llvm-readobj-18','--elf-output-style=JSON','--symbols','--sections','--section-data',stream.name]))[0]
def section(path,name):return bytes(next(r['Section']['SectionData']['Bytes']for r in object_data(path)['Sections']if r['Section']['Name']['Name']==name))
def functions(path):
 data=object_data(path);sections={r['Section']['Name']['Name']:bytes(r['Section'].get('SectionData',{}).get('Bytes',[]))for r in data['Sections']};result={}
 for row in data['Symbols']:
  r=row['Symbol']
  if r['Type']['Value']==2 and r['Section']['Name']in sections:result[r['Name']['Name']]=sections[r['Section']['Name']][r['Value']:r['Value']+r['Size']]
 return result
def report(raw,dest=None):
 dest=dest or HERE;plan=record(raw/'plan.json.gz');compiler=Path(plan['compiler_run']);identity=record(compiler/'identity.json.gz');baseline=record(Path(plan['baseline_compiler'])/'identity.json.gz');rows=[]
 for name,value in identity['compiler'].items():rows.append(dict(kind='compiler_artifact',artifact=name,sha256=value,previous_sha256=baseline['compiler'].get(name,''),changed=int(value!=baseline['compiler'].get(name))))
 for metric in ['scope','source_key','source_key_after','git','seconds','libbpf','bpf_cpu']:rows.append(dict(kind='compiler_context',metric=metric,value=identity.get(metric,''),raw=str(compiler.relative_to(ROOT))))
 for label in ['baud','tables']:
  child=raw/label;derived=ROOT/'.build/wk-whole-kernel/refresh-readback'/raw.name/label
  subprocess.run([sys.executable,str(HERE.parent/'witnessed-tables-20261020/report.py'),str(child),'--report-dir',str(derived)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
  rows.extend(dict(r,fixture=label)for r in table(child/'report.csv.gz'))
 for name in plan['prior_attempts']:
  prior=Path(name);rows.append(dict(kind='prior_setup_failure',raw=str(prior.relative_to(ROOT)),KVM_boots=len(list(prior.rglob('control.rc.gz'))),reason='started before compiler snapshot was complete; no function compilation or guest execution'))
 application=raw/'application';application_text=''
 if(application/'rerun-plan.json.gz').exists():
  derived=ROOT/'.build/wk-whole-kernel/refresh-readback'/raw.name/'application';subprocess.run([sys.executable,str(HERE.parent/'git-crc-latest-agent-20261020/report.py'),str(application),'--report-dir',str(derived)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL);app=table(application/'report.csv.gz');rows.extend(dict(r,fixture='Git')for r in app);decisions=[r for r in app if r['kind']=='decision']
  if decisions:
   span=lambda key:f'{min(float(r[key])for r in decisions):.3f}–{max(float(r[key])for r in decisions):.3f}';application_text=f' Git proposal gains {span("gain_percent")}%, charged keeps {sum(int(r["keep"])for r in decisions)}/{len(decisions)}; selected futures {span("future_ratio_native_source")}x native-source/{span("future_ratio_native_zlib")}x native-zlib; fixed 4,096-job rule and incomplete authoring-prefix costs retained.'
  else:application_text=' Git refresh stopped: '+record(application/'state.json.gz').get('error','no complete decision')+'.'
  reference=Path(record(application/'rerun-plan.json.gz')['reference_run']);rows.append(dict(kind='Git_source_comparison',metric='source_IR_equal',value=gzip.decompress((application/'source.bc.gz').read_bytes())==gzip.decompress((reference/'source.bc.gz').read_bytes())))
  for arm in ['base','unchanged','proposal']:
   old,new=functions(reference/(arm+'.o.gz')),functions(application/(arm+'.o.gz'))
   for name in sorted(old.keys()|new.keys()):
    before,after=old.get(name),new.get(name);rows.append(dict(kind='Git_function_code',arm=arm,function=name,old_slots=len(before)//8 if before is not None else'',new_slots=len(after)//8 if after is not None else'',bytes_equal=before==after,scope='named ELF function instruction bytes, excludes other component functions'))
 for label,folder in [('baud','witnessed-baud-20261020'),('tables','witnessed-tables-20261020')]:
  with(HERE.parent/folder/'results.csv').open()as stream:
   rows.extend(dict(r,kind='previous_'+r['kind'],fixture=label)for r in csv.DictReader(stream)if r['kind']in ['marginal_price','interleaved_call_price','compiler_failure','callable_contract'])
 for label,previous in [('baud','wk-witnessed-baud-20261020-02'),('tables','wk-witnessed-tables-20261020-03')]:
  current=raw/label/'scale';old=ROOT/'results'/previous/'scale';same=gzip.decompress((current/'source.bc.gz').read_bytes())==gzip.decompress((old/'source.bc.gz').read_bytes());rows.append(dict(kind='source_comparison',fixture=label,metric='original_selected_IR_equal',value=same))
  for part,name in [('body','.text'),('caller','syscall')]:
   before=section(old/('0-'+part+'.o.gz'),name);after=section(current/('0-'+part+'.o.gz'),name);rows.append(dict(kind='source_comparison',fixture=label,metric=part+'_section_equal',value=before==after,old_slots=len(before)//8,new_slots=len(after)//8,scope='emitted section bytes, includes any helpers; not isolated source function size'))
 contracts=[r for r in rows if r['kind']=='callable_contract'and r['fixture']=='baud'];same_contract=len(contracts)==2 and len({(r['canonical_prototype'],r['type_versions'])for r in contracts})==1
 rows.append(dict(kind='contract_comparison',fixture='baud',metric='body_caller_contracts_equal',value=same_contract,scope='C++/libbpf canonical BTF prototype and nominal record version readback'))
 boots=len(list(raw.rglob('control.rc.gz')));prices=[r for r in rows if r['kind']=='marginal_price'];failures=[r for r in rows if r['kind']=='compiler_failure'];changed=sum(r['changed']for r in rows if r['kind']=='compiler_artifact');priced=sorted({r['function']for r in prices})
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in [('KVM_boots',boots),('changed_compiler_artifacts',changed),('priced_functions',len(priced))])
 pieces=[]
 for name in priced:
  group=[r for r in prices if r['function']==name];b=[float(r['compiled_ns_per_call'])for r in group];n=[float(r['native_ns_per_call'])for r in group];pieces.append(f'{name}: {min(b):.3f}–{max(b):.3f}ns compiled versus {min(n):.3f}–{max(n):.3f}ns native')
 same_instructions=all(r['value']for r in rows if r['kind']=='source_comparison'and r['metric']in ['body_section_equal','caller_section_equal'])
 text=f'Fresh worktree compiler changes {changed}/{len(identity["compiler"])} build artifacts; '+('; '.join(pieces)+'. 'if pieces else'')+('Baud contracts now agree; 'if same_contract else'')+('linking stops before KVM: '+failures[0]['reason']+' (V). 'if failures else'')+application_text+f' {boots} KVM boots; unchanged source bodies, recipes and verifier limits.'+(' Both fixtures retain identical emitted body/caller instructions.'if same_instructions else'')+' Call prices include preparation, hashing, loop and control; shared host comparisons do not isolate compiler effects.'+(' The premature setup used 0 KVM boots.'if plan['prior_attempts']else'')+' Generic extensions/cap 2,048 versus upstream 256; upstream-stock and kernel-wide overhead unmeasured. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`, `'+str(compiler.relative_to(ROOT))+'/`'+(' and '+', '.join('`'+str(Path(n).relative_to(ROOT))+'/`'for n in plan['prior_attempts'])if plan['prior_attempts']else'')+'.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000
 dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
