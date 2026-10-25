"""Read an exported native arm without crediting an unfinished paired price."""
from pathlib import Path
import csv,gzip,io,json,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'tools/eval/whole_image'),str(ROOT/'experiments/eval/agent-evolution-memory-20261018')]
from archive_replay import check_archive
from runtime.measure.measurement import table
from publication import locked,submit_locked

def main():
 s=json.loads((ROOT/'.build/wk-whole-kernel/sqlite-scan-heavy-agent-current.json').read_text());raw=Path(s['raw']);source=raw/'priced-2';archive=source/'native-output.tar.gz';assert archive.is_file()
 replay=check_archive(archive)
 def data(name):return gzip.decompress((source/'native'/(name+'.gz')).read_bytes())
 def rows(name):return list(csv.DictReader(io.StringIO(data(name+'.csv').decode())))
 assert data('launch.rc').strip()==b'0'
 assert data('database-before.sha256')==data('database-after.sha256')
 d=rows('decision');assert len(d)==1;d=d[0];assert d['compiled']==d['keep']==d['errors']=='0' and d['blocks']=='32' and d['future_pairs']=='10000'
 pairs=rows('pairs');assert len(pairs)==10170 and all(r['errors']=='0'for r in pairs)
 qualification=[r for r in pairs if r['stage']=='qualification'];future=[r for r in pairs if r['stage']=='future'];assert len(qualification)==160 and len(future)==10000 and{r['cell']for r in future}=={'native'}
 groups=[]
 for group,units in [(0,32),(1,100)]:
  apps=rows('applications-'+str(group));ordinary=rows('ordinary-'+str(group));api=rows('selection-'+str(group));checks=rows('checks-'+str(group))
  assert len(apps)==10160 and len(ordinary)==10 and len(api)==10170
  assert all(r['errors']=='0'and int(r['units'])==int(r['queries'])==units and r['version']=='0'for r in apps)
  assert all(r['errors']=='0'and r['units']==r['queries']=='128'and r['checksum']==str(128*83)and r['version']=='0'for r in ordinary)
  assert all(r['rc']=='0'for r in api) and all(r['errors']=='0'for r in checks)
  groups.append(dict(run='priced-2',arm='native',group=group,units_per_CLI_job=units,CLI_jobs=len(apps),queries=sum(int(r['queries'])for r in apps),future_CLI_jobs=len(future),ordinary_cycles=len(ordinary)*128,ordinary_syscalls=len(ordinary)*256,successful_control_API_requests=len(api),errors=0,source_version_in_all_jobs=0,paired_price_credit=0))
 windows=[]
 for cell in ['native','unchanged','eager','per-process','reverse']:
  values=sorted(int(r['makespan_ns'])for r in qualification if r['cell']==cell);assert len(values)==32
  windows.append(dict(run='priced-2',arm='native',cell_label=cell,actual_source_version='native in both groups',samples=len(values),upper_median_ns=values[len(values)//2],minimum_ns=min(values),maximum_ns=max(values),clock='CLOCK_MONOTONIC_RAW',scope='native-only control labels;no compiled gain,keep orpaired price'))
 with locked(ROOT)as phase:
  table(HERE,'unpaired-native-functional',groups);table(HERE,'unpaired-native-windows',windows)
  table(HERE,'unpaired-native-readback',[dict(run='priced-2',completed_native_KVM_exports=1,paired_prices_credited_by_this_reader=0,future_native_pairs=len(future),actual_native_CLI_jobs=sum(r['CLI_jobs']for r in groups),exact_checked_queries=sum(r['queries']for r in groups),database_hash_unchanged=1,packed_member_byte_readbacks=replay['actual_member_byte_readbacks'],new_compiler_calls=0,new_KVM_calls=0,scope='readback of already executed exported native arm only;paired prices are separate')])
  (raw/'unpaired-native-readback.json.gz').write_bytes(gzip.compress(json.dumps(dict(groups=groups,windows=windows,archive_replay=replay)).encode(),mtime=0))
  paragraph='<!-- UNPAIRED NATIVE BASELINE -->\nThe first surviving primary native arm (`priced-2`) completes **20,320 SQLite CLI jobs /1,341,120 checked queries**, including all 10,000 future native pairs. [Functional baseline](unpaired-native-functional.csv),[native-only windows](unpaired-native-windows.csv),[packed member readback](unpaired-native-readback.csv) retain the immutable database hash, zero application/control errors and actual source version0 in both groups. All five policy labels in this native guest are native controls. This native-only readback receives zero paired price, gain or keep credit; the study reports paired decisions separately. Raw:`'+str(source.relative_to(ROOT))+'/native-output.tar.gz` and`'+str(raw.relative_to(ROOT))+'/unpaired-native-readback.json.gz`. No new guest or compiler is started by this readback.\n<!-- END UNPAIRED NATIVE BASELINE -->'
  p=HERE/'analysis.md';text=p.read_text();a='<!-- UNPAIRED NATIVE BASELINE -->';b='<!-- END UNPAIRED NATIVE BASELINE -->'
  if a in text:i=text.index(a);j=text.index(b)+len(b);text=text[:i]+paragraph+text[j:]
  else:text=text.rstrip()+'\n\n'+paragraph+'\n'
  p.write_text(text);submit_locked(ROOT,phase,[p,*HERE.glob('unpaired-native-*.csv'),Path(__file__)],note='WK SQLite first surviving native primary export:20320 CLI jobs/1341120 exact queries,all10000 future pairs native,immutable DB andcontrols pass;packed member readback,0newKVM/compiler calls. Native-only readback has0paired price/gain/keep credit;paired decisions remain separate.')
 print(json.dumps(dict(groups=groups,windows=windows,replay=replay)),flush=True)

if __name__=='__main__':main()
