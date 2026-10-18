"""Reuse checked bodies and shared binaries for a task-scoped crypto trial."""
from pathlib import Path
from datetime import datetime,timezone
import gzip,hashlib,json,subprocess,sys,time,zipfile

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/framework-task-crypto-current.json'
assert not STATE.exists(),'preserve the first actual attempt'
started=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
raw=ROOT/'results'/('wk-framework-task-crypto-'+stamp)
build=ROOT/'.build/wk-whole-kernel'/raw.name
raw.mkdir();build.mkdir()
state=dict(raw=str(raw),build=str(build),preparation_begin_ns=started,phase='preparing; zero guest claim',revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
STATE.write_text(json.dumps(state))
(HERE/'analysis.md').write_text('# Task-selected crypto policy, fixed finite horizon\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Preparation in progress;no new execution or benefit is claimed. The retained original/proposal and unchanged libsodium client use the public task-scoped measurement framework. The horizon is fixed at5,000 future jobs before KVM starts. Native peers remain unselected.\n')
intake=[]
def restore(archive,member,destination):
 with zipfile.ZipFile(archive)as z:data=z.read(member)
 path=build/destination;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
 if destination in ['function-link','function-measure','crypto-client']:path.chmod(0o755)
 intake.append(dict(archive=str(archive.relative_to(ROOT)),member=member,destination=destination,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
old=ROOT/'results/wk-framework-evolution-20261018T102848Z/replay-inputs.zip'
for name in ['v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','site.json','crypto-client','sample-plan.json']:
 restore(old,'build/'+name,name)
for name in ['ld-linux-x86-64.so.2','libc.so.6','libsodium.so.23']:
 restore(old,'build/inputs/'+name,name)
task=ROOT/'results/wk-framework-task-evolution-20261018T105901Z/consumed-inputs.zip'
for name in ['function-link','function-measure','manager.o','observer.o']:
 restore(task,'build/'+name,name)
site=json.loads((build/'site.json').read_text())['entries'][0]
for v in [0,1]:
 (build/f'catalog-v{v}.json').write_text(json.dumps([dict(function='is_mergeable_anon_vma',module='mm',status='emitted',object=f'/v{v}.o',fields=f'/fields-v{v}.tsv',site=site)]))
plan=dict(scope='task',native_peer=True,functions=['is_mergeable_anon_vma'],clock='CLOCK_MONOTONIC_RAW',rounds=4,samples=12,warmups=1,reverse_rounds=True,phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],workloads=[dict(name='crypto',argv=['/ld-linux-x86-64.so.2','--library-path','/','/crypto-client','@OUTPUT@','unlocked'])],evolution=dict(proposal='proposal',reference='original',workload='crypto',future_jobs=5000,minimum_gain=.05,minimum_win_fraction=.75,known_cost_file='/known-cost.ns'))
(build/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(HERE/'plan.json').write_bytes((build/'plan.json').read_bytes())
# Reused binaries still incurred a known construction cost in the prior global
# trial. Charge that measured preparation again, plus this actual intake wall.
with zipfile.ZipFile(old)as z:historical=json.loads(gzip.decompress(z.read('raw/setup.json.gz')))
elapsed=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-started
known=elapsed+int(historical['elapsed_ns']);(build/'known-cost.ns').write_text(str(known)+'\n')
setup=dict(current_preparation_ns=elapsed,charged_prior_preparation_ns=int(historical['elapsed_ns']),elapsed_ns=known,clock='CLOCK_MONOTONIC_RAW',scope='actual current archive intake plus charged prior global runtime/client preparation;historical source/image construction,current guest boot andcounted transport excluded')
(raw/'setup.json.gz').write_bytes(gzip.compress(json.dumps(setup).encode(),mtime=0))
(raw/'archive-intake.json.gz').write_bytes(gzip.compress(json.dumps(intake).encode(),mtime=0))
image=ROOT/'results/rt-task-sleeping-20261017-01/execution-image/bzImage'
assert hashlib.sha256(image.read_bytes()).hexdigest()=='e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f'
names=['v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','catalog-v0.json','catalog-v1.json','plan.json','known-cost.ns','crypto-client','ld-linux-x86-64.so.2','libc.so.6','libsodium.so.23','function-link','function-measure','manager.o','observer.o','sample-plan.json']
session=dict(image=str(image),files={n:str(build/n)for n in names},controller='function-link',manager='manager.o',catalog='catalog-v0.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=2048,timeout_seconds=900)
(HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
state.update(phase='prepared shared binaries; KVM pending',setup=setup,image=str(image));STATE.write_text(json.dumps(state))
print(json.dumps(state),flush=True)
