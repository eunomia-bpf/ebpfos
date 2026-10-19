"""Run an unchanged packaged signing application through the common pipeline."""
from pathlib import Path
import gzip,hashlib,importlib.util,json,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import rows,table
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked
STATE=ROOT/'.build/wk-whole-kernel/minisign-current.json'

def packed(path,value):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_bytes(gzip.compress(value if isinstance(value,bytes)else json.dumps(value).encode(),mtime=0))

def main():
 state=json.loads(STATE.read_text());raw,work=Path(state['raw']),Path(state['build'])
 start=time.monotonic_ns()
 package=next(work.glob('minisign*.deb'))
 if not(work/'minisign').exists():(work/'minisign').write_bytes((work/'package/usr/bin/minisign').read_bytes());(work/'minisign').chmod(0o755)
 def host(args):
  p=subprocess.run([str(work/'ld-linux-x86-64.so.2'),'--library-path',str(work),str(work/'minisign'),*args],capture_output=True)
  packed(raw/('host-command-'+str(time.monotonic_ns())+'.json.gz'),dict(argv=args,rc=p.returncode,stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace')))
  p.check_returncode()
 if not(work/'secret.key').exists():host(['-G','-W','-p',str(work/'public.key'),'-s',str(work/'secret.key')])
 for name,size in [('small',64),('large',1048576)]:
  p=work/('payload-'+name)
  if not p.exists():p.write_bytes(bytes((i*17+19)%256 for i in range(size)))
  bad=bytearray(p.read_bytes());bad[len(bad)//2]^=1;(work/('tampered-'+name)).write_bytes(bad)
  signature=work/(name+'.minisig')
  if not signature.exists():host(['-S','-W','-q','-s',str(work/'secret.key'),'-m',str(p),'-x',str(signature),'-t','WK fixed payload fixture'])
  host(['-V','-q','-p',str(work/'public.key'),'-m',str(p),'-x',str(signature)])
 if not(work/'application').exists():
  args=['clang-18','-static','-O2','-Wall','-Wextra','-Werror',str(HERE/'client.c'),'-o',str(work/'application')]
  begin=time.monotonic_ns();p=subprocess.run(args,capture_output=True)
  packed(raw/'client-build.json.gz',json.dumps(dict(argv=args,rc=p.returncode,elapsed_ns=time.monotonic_ns()-begin)).encode()+b'\n'+p.stdout+p.stderr);p.check_returncode()
 plan=dict(functions=['is_mergeable_anon_vma'],clock='CLOCK_MONOTONIC',rounds=4,samples=4,warmups=1,reverse_rounds=True,resident_versions=True,phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],workloads=[dict(name=name,argv=['/application','@OUTPUT@',name])for name in ['sign-small','sign-large','verify-small','verify-large']])
 (work/'plan.json').write_text(json.dumps(plan));(HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 names=['v0.o','v1.o','fields-v0.tsv','fields-v1.tsv','catalog-v0.json','catalog-v1.json','sample-plan.json','plan.json','application','minisign','observer.o','function-link','manager.o','function-measure','libsodium.so.23','libc.so.6','ld-linux-x86-64.so.2','secret.key','public.key','payload-small','payload-large','tampered-small','tampered-large','small.minisig','large.minisig']
 files={n:work/n for n in names}
 table(HERE,'inputs',[dict(name=n,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for n,p in files.items()])
 table(HERE,'package',[dict(package='minisign',version='0.11-1',architecture='amd64',archive=package.name,archive_sha256=hashlib.sha256(package.read_bytes()).hexdigest(),binary_sha256=hashlib.sha256((work/'minisign').read_bytes()).hexdigest(),binary_unchanged=(work/'minisign').read_bytes()==(work/'package/usr/bin/minisign').read_bytes(),keys='generated disposable experimental Ed25519 key;normal -W unencrypted key mode',memory='unchanged application andlibrary defaults;no unlock override')])
 table(HERE,'preparation',[dict(elapsed_ns=time.monotonic_ns()-start,clock='CLOCK_MONOTONIC',scope='incremental package intake/test fixture/client preparation;not new policy compilation oragent-round charge',new_policy_proposals=0,new_linked_names=0)])
 with zipfile.ZipFile(raw/'consumed-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for n,p in files.items():z.write(p,'build/'+n)
  z.write(package,'package/'+package.name)
  for p in (work/'source').rglob('*'):
   if p.is_file():z.write(p,str(p.relative_to(work)))
  for p in [Path(__file__),HERE/'client.c']:z.write(p,'source/'+str(p.relative_to(ROOT)))
 with locked(ROOT)as phase:submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],note='WK tests the kept memory policy on unchanged packaged minisign0.11-1 signing/verification. Native/unchanged/proposal controls,actual child target counts,byte-for-byte verified payloads andtamper refusals;preparation only. No new policy proposal,keep decision,linked name orverifier/image/budget change.')
 spec=importlib.util.spec_from_file_location('minisign_frozen_transport',work/'source/runtime/pipeline.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
 for label,mode,counted in [('counted','resident',True),('native-before','native',False),('priced','resident',False),('native-after','native',False),('priced-2','resident',False),('priced-3','resident',False)]:
  target=raw/'kvm'/label
  if target.exists():assert gzip.decompress((target/'controller.rc.gz').read_bytes()).strip()==b'0';continue
  env='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/observer.o 'if counted else''
  launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n'+env+'/function-measure /function-link /catalog-v0.json /manager.o /output '+mode+' /plan.json > /output/client.log 2>&1\necho $? > /output/controller.rc\n'
  packed(raw/(label+'-launch.sh.gz'),launch.encode());begin=time.monotonic_ns()
  try:transport.guest(work/'guests',raw/'kvm',image,files,launch,label,memory_mib=4096,timeout_seconds=600,retire_staging=True)
  finally:packed(raw/(label+'-host.json.gz'),dict(elapsed_ns=time.monotonic_ns()-begin,clock='CLOCK_MONOTONIC'))
  rc=int(gzip.decompress((target/'controller.rc.gz').read_bytes()));assert rc==0,(label,rc)
  assert len(rows(target/'measurement-jobs.csv.gz'))==400
  state['phase']=label+' real KVM complete;readback pending';STATE.write_text(json.dumps(state));table(HERE,'progress',[dict(stage=state['phase'],boots=len(list((raw/'kvm').glob('*-command.json.gz'))),new_linked_names=0)]);print(state['phase'],flush=True)
 print(str(raw),flush=True)

if __name__=='__main__':main()
