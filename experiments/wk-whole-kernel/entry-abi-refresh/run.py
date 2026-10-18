#!/usr/bin/env python3
"""Recheck eight saved entry ABI refusals with the committed common auditor."""
from pathlib import Path
import argparse,csv,datetime,gzip,json,shlex,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/entry-abi-refresh-current.json'
OLD=ROOT/'results/wk-caller-inputs-20261018T001502Z';PREVIOUS=HERE.parent/'caller-input-replay'
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')

def pack(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(v if isinstance(v,bytes)else json.dumps(v).encode(),mtime=0))
def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000
def command(raw,label,argv):
 args=list(map(str,argv));q=subprocess.run(args,cwd=ROOT,capture_output=True)
 pack(raw/(label+'.json.gz'),json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr)
 if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2500:])

def prepare(resume=False):
 if resume:
  s=json.loads(STATE.read_text());build=Path(s['build']);raw=Path(s['raw']);pin=s['revision'];assert not(raw/'preparation').exists()
 else:
  if STATE.exists():raise RuntimeError('Preserve previous scope')
  build=ROOT/'.build/wk-entry-abi-refresh-current';build.mkdir()
  raw=ROOT/'results'/('wk-entry-abi-refresh-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));raw.mkdir()
  pin=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
  s=dict(build=str(build),raw=str(raw),revision=pin,image=str(IMAGE),phase='host preparation; no new KVM claims');STATE.write_text(json.dumps(s))
 previous=list(csv.DictReader((PREVIOUS/'entry-first-stops.csv').open()));names={r['function']for r in previous if r['cause']=='native entry: logical argument layout'};assert len(names)==8
 table('candidates',[r for r in previous if r['function']in names])
 (HERE/'analysis.md').write_text(f'''# Recheck the saved file-entry argument layouts\n\nRaw:`{raw.relative_to(ROOT)}/`. Preparation only;zero new KVM verdicts,links,execution witnesses or application gains. Eight real source bodies already admitted in the [caller study](../caller-input-replay/analysis.md),but its retained entry-ABI auditor refuses their logical argument layouts. This scope uses that exact source/runtime/tool recipe with only the ABI auditor rebuilt from committed common source {pin}. It grants no new type fact,body,context or verifier budget. The current unread-object argument rule may recover these stale tool refusals;each still needs actual native-entry verification,activation and rollback. No full census is restarted.\n\nCanonical images,BTF and whole-image IR remain in place. Only these eight affected units are re-prepared;their source lowering and previous verifier evidence are reused. All failures stay explicit. The separately requested pipe/exec per-process usefulness experiment remains blocked at real syscall caller/binding obligations;this scoped intake supplies no application claim.\n''')
 with zipfile.ZipFile(OLD/'entry/replay-inputs.zip')as z:
  for n in z.namelist():
   if n.startswith(('source/','tools/','link/','boundary/')):
    p=build/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
    if n.startswith('tools/'):p.chmod(0o755)
 offers=[r for r in csv.DictReader((PREVIOUS/'rt-admitted.csv').open())if r['function']in names]
 for r in offers:
  for k in ['unit','object','load_object','fields']:r[k]=str((ROOT/r[k]).resolve())
 with(build/'offers.csv').open('w')as f:w=csv.DictWriter(f,fieldnames=list(offers[0]),lineterminator='\n');w.writeheader();w.writerows(offers)
 sys.path.insert(0,str(build/'source/experiments/rt-live'));from ondemand_intake import intake_offers
 intake_offers([build/'offers.csv'],IMAGE/'vmlinux',build/'intake')
 # Retain the exact fresh compiler's relative local include closure.
 source=ROOT/'tools/componentizer/component_link/entry_abi.cpp'
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True))
 argv=['clang++-18','-O2',*flags,'-std=c++17',source,'-l:libbpf.so.1','-lelf','-lz','-o',build/'entry-abi-current']
 if resume and not(raw/'initial-missing-include.json.gz').exists():
  initial=list(map(str,[*argv[:-2],'-MM','-MT','output']));q=subprocess.run(initial,capture_output=True);assert q.returncode
  pack(raw/'initial-missing-include.json.gz',json.dumps(dict(argv=initial,rc=q.returncode,replayed_initial_dependency_scan=True)).encode()+b'\n'+q.stdout+q.stderr)
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07/kernel-source'
 argv[1:1]=['-I'+str(sdk/'tools/lib'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/include/uapi')]
 scan=list(map(str,[*argv[:-2],'-MM','-MT','output']));q=subprocess.run(scan,capture_output=True);pack(raw/'dependency-scan.json.gz',json.dumps(dict(argv=scan,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);assert q.returncode==0,q.stderr
 deps=shlex.split(q.stdout.decode().replace('\\\n',' ').split(':',1)[1])
 for name in deps:
  p=Path(name).resolve()
  if p.is_relative_to(ROOT):
   target=build/'compiler-source'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
 argv=[str(build/'compiler-source'/source.relative_to(ROOT))if x==source else str(x)for x in argv]
 sys.path.insert(0,str(HERE.parent));import run as runner
 from cache import Cache
 runner.CACHE=Cache(ROOT/'results/wk-cache',raw)
 runner.CACHE.context=dict(scope='existing entry auditor; unchanged ABI checks',image=str(IMAGE))
 dependencies={str(build/'compiler-source'/Path(n).resolve().relative_to(ROOT)):build/'compiler-source'/Path(n).resolve().relative_to(ROOT)for n in deps if Path(n).resolve().is_relative_to(ROOT)}
 rc,log=runner.cached_command('entry-abi/build',argv,raw/'build.json.gz',dependencies,{'tool':build/'entry-abi-current'},dependencies=[Path('/lib/x86_64-linux-gnu/libbpf.so.1')]);assert rc==0,log
 (build/'tools/entry-abi').rename(build/'tools/entry-abi-before');(build/'tools/entry-abi').symlink_to(build/'entry-abi-current')
 cmd=json.loads(gzip.decompress((OLD/'entry/prepare-command.json.gz').read_bytes()))
 cmd[1]=str(build/'source/experiments/rt-live/ondemand_prepare.py')
 changes={'--manifest':build/'intake/manifest.json.gz','--units':build/'intake/units','--native-set':build/'boundary/native.def','--source-authority':build/'boundary/fields.tsv','--tools':build/'tools','--native-pass':build/'tools/native-fixed.so','--storage-pass':build/'tools/wk-storage.so','--null-pass':build/'tools/null.so','--global-bounds-pass':build/'tools/global-bounds.so','--percpu-bounds-pass':build/'tools/percpu-bounds.so','--register-entry':build/'tools/register-entry-next','--compiled-imports':build/'tools/compiled-imports','--provider-manifest':build/'boundary/candidate-providers.json.gz','--work':build/'prepared','--out':raw/'preparation'}
 for key,value in changes.items():cmd[cmd.index(key)+1]=str(value)
 # Failed ABI inputs are evidence too; retain them for independent readback.
 cmd.remove('--discard-intermediates');pack(raw/'prepare-command.json.gz',cmd);command(raw,'prepare-result',cmd)
 rows=json.loads((build/'prepared/functions.json').read_text());table('preparation',[dict(function=r['function'],status=r['status'],stage=r.get('stage',''),reason=r.get('reason',''),diagnostic=json.dumps(r.get('diagnostic',{}),sort_keys=True))for r in rows]);ready=[r for r in rows if r['status']=='emitted'];(build/'ready.json').write_text(json.dumps(ready));(build/'baseline.json').write_text('[]')
 pack(raw/'prior-linked-functions.csv.gz',(HERE.parent/'linked-coverage/functions.csv').read_bytes())
 runner.CACHE.snapshot();s.update(phase='prepared; actual entry KVM pending',emitted=len(ready));STATE.write_text(json.dumps(s));print(json.dumps(s),flush=True)

def run(s,build,raw):
 if not s['emitted']:raise RuntimeError('No emitted entries; retain every refusal')
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07';source=build/'source/experiments/rt-live'
 (build/'runtime-inputs.json').write_text(json.dumps(dict(sdk=str(sdk/'kernel-source'),libbpf=str(sdk/'libbpf/libbpf.a'),authority=str(sdk/'tools/field_authority.o'),authority_load=str(sdk/'tools/field_authority_load.o'),source=str(source))))
 pack(raw/'runtime-failures.json.gz',list(csv.DictReader((ROOT/'experiments/rt-live/image-intake-data/runtime-failures.csv').open())))
 command(raw,'runtime-result',[sys.executable,source/'ondemand_run.py','--work',build/'runtime','--out',raw/'runtime','--native-image',IMAGE/'arch/x86/boot/bzImage','--image',IMAGE/'arch/x86/boot/bzImage','--scheduler-load',sdk/'scheduler-load','--build-inputs',build/'runtime-inputs.json','--snapshot',build/'ready.json','--batch-size',str(s['emitted']),'--sample-size','4','--sample-new','--count-only','--retire-staging','--runtime-failures',raw/'runtime-failures.json.gz'])
 s['phase']='three actual runtime arms complete; publication pending';STATE.write_text(json.dumps(s))

def repair_prepare(s,build,raw):
 # Preserve the measured zero-gain current-compiler check; retry only the
 # eight affected entries after the common unused-address rule changes.
 (raw/'preparation').rename(raw/'before-rule-preparation');(build/'prepared').rename(build/'before-rule-prepared')
 pack(raw/'before-rule-preparation.csv.gz',(HERE/'preparation.csv').read_bytes())
 cmd=json.loads(gzip.decompress((raw/'prepare-command.json.gz').read_bytes()));command(raw,'repair-prepare-result',cmd)
 rows=json.loads((build/'prepared/functions.json').read_text());table('preparation',[dict(function=r['function'],status=r['status'],stage=r.get('stage',''),reason=r.get('reason',''),diagnostic=json.dumps(r.get('diagnostic',{}),sort_keys=True))for r in rows]);ready=[r for r in rows if r['status']=='emitted'];(build/'ready.json').write_text(json.dumps(ready));s.update(phase='common rule re-prepared; actual KVM pending',emitted=len(ready));STATE.write_text(json.dumps(s));print(json.dumps(s),flush=True)

def collect(s,build,raw):
 (raw/'kvm').symlink_to('runtime',target_is_directory=True)
 with(build/'busybox.csv').open('w')as f:w=csv.writer(f,lineterminator='\n');w.writerow(['function']);w.writerows([r['function']]for r in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t'))
 command(raw,'collect-result',[sys.executable,build/'source/experiments/rt-live/ondemand_collect.py','--run',raw,'--out',HERE/'live','--baseline',build/'baseline.json','--prepared',build/'ready.json','--candidates',build/'intake/manifest.json.gz','--busybox',build/'busybox.csv'])
 s['phase']='checked receipts; publish and retire build';STATE.write_text(json.dumps(s))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['prepare','resume-host','repair-prepare','run','collect']);a=p.parse_args()
 if a.step in ['prepare','resume-host']:prepare(a.step=='resume-host')
 else:
  s=json.loads(STATE.read_text());{'run':run,'collect':collect,'repair-prepare':repair_prepare}[a.step](s,Path(s['build']),Path(s['raw']))
