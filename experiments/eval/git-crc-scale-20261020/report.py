#!/usr/bin/env python3
"""Extract whole-job scale measurements, including unchanged-copy controls."""
import argparse,csv,gzip,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def table(path):
 with gzip.open(path,'rt')as stream:return list(csv.DictReader(stream))
def report(raw,destination=None):
 destination=Path(destination)if destination else HERE;plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));state=json.loads(gzip.decompress((raw/'state.json.gz').read_bytes()));rows=[];jobs=checks=0;prices={}
 for size in plan['sizes']:
  fixture=json.loads(gzip.decompress((raw/f'fixture-{size}.json.gz').read_bytes()))if(raw/f'fixture-{size}.json.gz').exists()else{}
  for repeat in [1,2]:
   for mode in ['native','compiled']:
    label=f'{size}-{mode}-{repeat}';folder=raw/label
    if not(folder/'control.rc.gz').exists():continue
    rc=gzip.decompress((folder/'control.rc.gz').read_bytes()).strip().decode();identity=json.loads(gzip.decompress((raw/(label+'-command.json.gz')).read_bytes()));rows.append(dict(kind='boot',size=size,copy=repeat,mode=mode,result=rc,image_sha256=identity['image_sha256'],source=str(folder.relative_to(ROOT))))
    actual=table(folder/'jobs.csv.gz')if(folder/'jobs.csv.gz').exists()else[];boundary=table(folder/'checks.csv.gz')if(folder/'checks.csv.gz').exists()else[]
    if any(r['index_match']!='1'or r['hash']!=fixture['expected_hash']or int(r['index_bytes'])!=fixture['index_bytes']for r in actual):raise ValueError('Git output mismatch')
    if any(r['expected']!=r['result']for r in boundary):raise ValueError('CRC boundary mismatch')
    jobs+=len(actual);checks+=len(boundary)
    for phase in ['base','unchanged','proposal']if mode=='compiled'else['base','builtin']:
     subset=[r for r in actual if r['phase']==phase]
     if not subset:continue
     if phase!='builtin'and any(int(r[k])<=0 for r in subset for k in ['calls','bytes','commands']):raise ValueError('CRC did not execute')
     if state['complete']and(len(subset)!=12 or {int(r['block'])for r in subset}!=set(range(12))):raise ValueError('missing whole jobs')
     if any(r['compiled']!=str(int(mode=='compiled'))or int(r['version'])!=({'base':1,'unchanged':2,'proposal':3}.get(phase,1))for r in subset):raise ValueError('wrong compiled treatment')
     values=[int(r['job_ns'])for r in subset];median=statistics.median(values);prices[size,repeat,mode,phase]=dict(median=median,blocks={int(r['block']):int(r['job_ns'])for r in subset})
     rows.append(dict(kind='whole_job_price',size=size,copy=repeat,mode=mode,phase=phase,jobs=len(subset),pack_bytes=fixture['pack_bytes'],median_ns=median,q25_ns=statistics.quantiles(values,n=4)[0]if len(values)>1 else median,q75_ns=statistics.quantiles(values,n=4)[2]if len(values)>1 else median,CRC_calls_min=min(int(r['calls'])for r in subset),CRC_calls_max=max(int(r['calls'])for r in subset),CRC_bytes_min=min(int(r['bytes'])for r in subset),CRC_bytes_max=max(int(r['bytes'])for r in subset),test_commands_min=min(int(r['commands'])for r in subset),test_commands_max=max(int(r['commands'])for r in subset)))
    if state['complete']:
     expected=36 if mode=='compiled'else 24
     if rc!='0'or len(actual)!=expected or len(boundary)!=(120 if mode=='compiled'else 0):raise ValueError('incomplete KVM experiment')
     decision=table(folder/'decision.csv.gz')[0]
     if decision['keep']!='0'or decision['future_jobs']!='0'or decision['blocks']!='12':raise ValueError('scale study changed selection protocol')
   if state['complete']:
    base=prices[size,repeat,'compiled','base'];unchanged=prices[size,repeat,'compiled','unchanged'];proposal=prices[size,repeat,'compiled','proposal'];source=prices[size,repeat,'native','base']['median'];builtin=prices[size,repeat,'native','builtin']['median']
    rows.append(dict(kind='comparison',size=size,copy=repeat,pack_bytes=fixture['pack_bytes'],original_ratio_native_source=base['median']/source,original_ratio_native_zlib=base['median']/builtin,unchanged_ratio_original=unchanged['median']/base['median'],proposal_ratio_original=proposal['median']/base['median'],proposal_ratio_unchanged=proposal['median']/unchanged['median'],paired_unchanged_ratio_original=statistics.median(unchanged['blocks'][i]/base['blocks'][i]for i in range(12)),paired_proposal_ratio_original=statistics.median(proposal['blocks'][i]/base['blocks'][i]for i in range(12))))
 context=json.loads(gzip.decompress((raw/'source-context.json.gz').read_bytes()))
 for metric,value in [('compiler_source_key',context['compiler_identity']['source_key']),('source_run',plan['source_run']),('orders',plan['orders']),('scope',plan['scope'])]:rows.append(dict(kind='protocol',metric=metric,value=value))
 for metric,value in [('KVM_boots',state['KVM_boots']),('complete',int(state['complete'])),('checked_Git_jobs',jobs),('checked_CRC_boundaries',checks),('future_jobs',0),('new_agent_decisions',0),('source_subprogram_cap',2048),('upstream_subprogram_cap',256)]:rows.append(dict(kind='count',metric=metric,value=value))
 control=raw/'host-failure-exit.json.gz'
 if control.exists():
  result=json.loads(gzip.decompress(control.read_bytes()));rows.append(dict(kind='host_control',metric='failed_preparation_returns_nonzero',value=int(result['returncode']!=0 and not result['complete']),KVM_boots=result['KVM_boots'],source=str(control.relative_to(ROOT)),message='Injected host preparation failure; diagnostic only. Earlier real CRC preparation/qualification failures returned zero from the runner.'))
 if state.get('error'):rows.append(dict(kind='stopped',message=state['error']))
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1 MB')
 comparison=[r for r in rows if r['kind']=='comparison'];spans=[]
 for size in plan['sizes']:
  group=[r for r in comparison if r['size']==size]
  if group:spans.append(f'{32*size//1024}KiB: {min(r["original_ratio_native_source"]for r in group):.3f}–{max(r["original_ratio_native_source"]for r in group):.3f}x source / {min(r["original_ratio_native_zlib"]for r in group):.3f}–{max(r["original_ratio_native_zlib"]for r in group):.3f}x zlib')
 outcome='; '.join(spans)if state['complete']else 'Incomplete: '+state.get('error','measurement still running')
 copy_effect=(f' Unchanged replacement costs {min(r["unchanged_ratio_original"]for r in comparison):.3f}–{max(r["unchanged_ratio_original"]for r in comparison):.3f}x original; the proposal costs {min(r["proposal_ratio_original"]for r in comparison):.3f}–{max(r["proposal_ratio_original"]for r in comparison):.3f}x original.'if comparison else'')
 text=f'Git CRC whole-job ratios ({outcome}).{copy_effect} {state["KVM_boots"]} KVM boots check {jobs} pack hashes/index files and {checks} CRC boundaries; 32 objects per pack, 12 blocks, two copies with reversed orders. Programs/controller match the [agent trial](../git-crc-agent-20261020/analysis.md). Compiled/native-source arms preload a public-zlib API adapter; native zlib runs separately. Timings include startup, I/O, shared-map copies and BPF test-API commands. Shared-host noise and copy effects remain unisolated; these are descriptive whole-job costs, with no new keep or benefit claim. Image/recipe identities are in CSV; generic extensions/cap2048 versus upstream256 remain, limits unchanged. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 destination.mkdir(parents=True,exist_ok=True);(destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
