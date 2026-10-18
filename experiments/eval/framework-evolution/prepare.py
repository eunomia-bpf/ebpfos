from pathlib import Path
import gzip,hashlib,json,os,subprocess,sys,time,zipfile
R=Path(__file__).resolve().parents[3];H=Path(__file__).resolve().parent
assert not(R/'.build/wk-whole-kernel/framework-evolution-current.json').exists(),'preserve the first actual attempt'
from datetime import datetime,timezone
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=R/'results'/('wk-framework-evolution-'+stamp);build=R/'.build/wk-whole-kernel'/raw.name
raw.mkdir();build.mkdir();state=dict(raw=str(raw),build=str(build),phase='preparing shared named version measurement',revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip())
(R/'.build/wk-whole-kernel/framework-evolution-current.json').write_text(json.dumps(state))
image=R/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
assert hashlib.sha256(image.read_bytes()).hexdigest()=='e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f'
(H/'analysis.md').write_text('# Application evolution through the shared named interface\n\nRaw: `'+str(raw.relative_to(R))+'/`. Preparation/measurement in progress; execution results are not yet claimed. The exact retained Linux-derived memory original/proposal and unchanged libsodium client are reused; no source bodies recompiled. Image is read in place. This is global selection, not per-process compatibility.\n')
start=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
with zipfile.ZipFile(R/'results/wk-crypto-cost-aware-20261018T083725Z/replay-inputs.zip') as z:
 selected={'v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','site.json','crypto-client','observer.o','sample-plan.json'}
 for info in z.infolist():
  name=info.filename
  if name.startswith('build/sdk/') or name in {'build/'+n for n in selected} or name.startswith('build/inputs/'):
   p=build/name.removeprefix('build/');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name));p.chmod((info.external_attr>>16)&0o777 or 0o644)
site=json.loads((build/'site.json').read_text())['entries'][0]
for v in [0,1]:
 rows=[dict(function='is_mergeable_anon_vma',module='mm',status='emitted',object='/v'+str(v)+'.o',fields='/fields-v'+str(v)+'.tsv',site=site)]
 (build/('catalog-v'+str(v)+'.json')).write_text(json.dumps(rows))
plan=dict(functions=['is_mergeable_anon_vma'],clock='CLOCK_MONOTONIC_RAW',rounds=4,samples=12,warmups=1,reverse_rounds=True,phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],workloads=[dict(name='crypto',argv=['/ld-linux-x86-64.so.2','--library-path','/','/crypto-client','@OUTPUT@','unlocked'])],evolution=dict(proposal='proposal',reference='original',workload='crypto',future_jobs=100,minimum_gain=.05,minimum_win_fraction=.75,known_cost_file='/known-cost.ns'))
(build/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(H/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
sdk=build/'sdk';args=[sys.executable,'tools/rt.py','build','--sites',str(build/'catalog-v0.json'),'--sdk',str(sdk/'kernel-source'),'--libbpf',str(sdk/'libbpf/libbpf.a'),'--authority',str(sdk/'tools/field_authority.o'),'--authority-load',str(sdk/'tools/field_authority_load.o'),'--work',str(build/'runtime'),'--out',str(raw/'build'),'--independent']
for label,command in [('runtime-build',args),('measurement-build',[sys.executable,'tools/rt.py','measure','build','--work',str(build/'measure'),'--out',str(raw/'build')])]:
 p=subprocess.run(command,cwd=R,capture_output=True);(raw/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
 if p.returncode: print(p.stderr.decode());raise SystemExit(p.returncode)
elapsed=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-start;(build/'known-cost.ns').write_text(str(elapsed)+'\n')
(raw/'setup.json.gz').write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW',scope='complete current archive intake and shared runtime/client builds; source/client/image historical construction and current guest boot/preflight transport excluded')).encode(),mtime=0))
files={n:str(build/n)for n in ['v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','catalog-v0.json','catalog-v1.json','plan.json','known-cost.ns','crypto-client']}
files.update({n:str(build/'inputs'/n)for n in ['ld-linux-x86-64.so.2','libc.so.6','libsodium.so.23']})
files.update({'function-link':str(build/'runtime/controller'),'manager.o':str(build/'runtime/function_entries.bpf.o'),'function-measure':str(build/'measure/function-measure'),'observer.o':str(build/'observer.o'),'sample-plan.json':str(build/'sample-plan.json')})
session=dict(image=str(image),files=files,controller='function-link',manager='manager.o',catalog='catalog-v0.json',measurement='plan.json',count_environment={'RT_LINK_COUNT_PLAN':'/sample-plan.json','RT_LINK_COUNT_OBJECT':'/observer.o','RT_MEASURE_OBSERVED':'1'},memory_mib=2048,timeout_seconds=600)
(H/'session.json').write_text(json.dumps(session,indent=2)+'\n');state.update(phase='shared runtime/client built; KVM pending',setup_ns=elapsed,image=str(image));(R/'.build/wk-whole-kernel/framework-evolution-current.json').write_text(json.dumps(state))
print(json.dumps(state))
