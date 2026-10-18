#!/usr/bin/env python3
"""Apply guarded scalar-load specialization to an already-linked file helper."""
from pathlib import Path
import argparse,csv,datetime,gzip,hashlib,io,json,os,shlex,subprocess,sys,tarfile,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/open-flags-agent-current.json'
IMAGE=ROOT/'results/rt-link-gap-20261018-01/reservations-fixed/execution-image/bzImage'
VMLINUX=ROOT/'results/rt-link-gap-20261018-01/reservations-fixed/execution-image/vmlinux'
SOURCE=ROOT/'results/rt-link-gap-20261018-01/reserved-01/artifacts/build_open_flags'
SOURCE_IMAGE=ROOT/'results/rt-link-gap-20261018-01/reservations-fixed/execution-image/vmlinux'
SDK_ARCHIVE=ROOT/'results/wk-helper-exit-costs-20261018T071434Z/replay-inputs.zip'
TOOLS_ARCHIVE=ROOT/'results/wk-entry-fresh-sites-20261018T072741Z/replay-inputs.zip'
def pack(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(x if isinstance(x,bytes)else json.dumps(x).encode(),mtime=0))
def table(name,a):
 with(HERE/(name+'.csv')).open('w')as f:o=csv.DictWriter(f,list(a[0]),lineterminator='\n');o.writeheader();o.writerows(a)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def command(raw,label,argv,env=None):
 argv=list(map(str,argv));begin=time.monotonic_ns();q=subprocess.run(argv,capture_output=True,env=env);pack(raw/(label+'.json.gz'),dict(argv=argv,rc=q.returncode,wall_ns=time.monotonic_ns()-begin,stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace')))
 if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-4000:])
 return q

def archive(s):
 w=Path(s['build']);raw=Path(s['raw'])
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for p in sorted(w.rglob('*')):
   if p.is_file()and'guests'not in p.parts and'__pycache__'not in p.parts:z.write(p,'build/'+str(p.relative_to(w)))
  for p in HERE.iterdir():
   if p.suffix in ['.py','.cpp','.csv']:z.write(p,'readers/'+p.name)
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:assert z.testzip()is None

def prepare():
 assert not STATE.exists(),'preserve prior attempt'
 tag='wk-open-flags-agent-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/tag;w=ROOT/'.build/wk-whole-kernel/scoped'/tag;raw.mkdir();w.mkdir(parents=True)
 pin=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();s=dict(raw=str(raw),build=str(w),revision=pin,image=str(IMAGE),phase='host preparation; zero KVM claims');STATE.write_text(json.dumps(s))
 with zipfile.ZipFile(SDK_ARCHIVE)as z:
  for n in z.namelist():
   if n.startswith('build/sdk/'):
    p=w/n.removeprefix('build/');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
 paths=subprocess.check_output(['git','ls-tree','-r','--name-only',pin,'--','experiments/rt-live','tools/kvm_guest.py','tools/componentizer/idioms/field_authority.h'],text=True).splitlines()
 for n in paths:
  if Path(n).suffix in ['.c','.cpp','.h','.sh','.py']:
   p=w/'source'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','show',pin+':'+n]))
 with zipfile.ZipFile(TOOLS_ARCHIVE)as z:
  for name,member in [('entry-abi','build/entry/tools/entry-abi'),('image-link','build/entry/tools/image-link-allocated'),('field-relocate','build/entry/tools/field-relocate-allocated')]:
   p=w/name;p.write_bytes(z.read(member));p.chmod(0o755)
 for n in ['component-final.bc','fields.tsv']:(w/('source-'+n)).write_bytes((SOURCE/n).read_bytes())
 source=w/'source/experiments/rt-live';sdk=w/'sdk';includes=['-I'+str(sdk/'kernel-source'/p)for p in ['include/uapi','tools/include','tools/lib']];defines=['-DRT_ENTRY_CAPACITY=16','-DRT_INDEPENDENT_OBJECTS']
 (w/'controller.cpp').write_bytes((HERE/'controller.cpp').read_bytes());libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 for name,c in [('manager','function_entries.bpf.c'),('observer','entry_counts.bpf.c')]:command(raw,name+'-build',['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*defines,*includes,'-I/usr/include/x86_64-linux-gnu','-c',source/c,'-o',w/(name+'.o')])
 for counted in [False,True]:command(raw,('counted-'if counted else'')+'controller-build',['clang++-18','-static','-O2','-std=c++17',*(['-DWK_APPLICATION_COUNTS']if counted else[]),*defines,*includes,'-I/usr/lib/llvm-18/include','-I'+str(source),w/'controller.cpp',sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd','-o',w/('controller-counted'if counted else'controller')])
 (w/'specialize.cpp').write_bytes(subprocess.check_output(['git','show',pin+':tools/componentizer/component_link/guarded_specialize.cpp']));flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
 command(raw,'specializer-build',['clang++-18','-O1',*flags,'-std=c++17',w/'specialize.cpp','-o',w/'specialize'])
 command(raw,'compiler-controls',['python3',ROOT/'tools/componentizer/component_link/test_guarded_specialize.py'],dict(os.environ,GUARDED_SPECIALIZE_TOOL=str(w/'specialize')))
 site_tool(s)
 finish(s)

def site_tool(s):
 w=Path(s['build']);raw=Path(s['raw']);dest=w/'compiler-source';dest.mkdir(exist_ok=True)
 data=subprocess.check_output(['git','archive',s['revision'],'tools/componentizer'])
 with tarfile.open(fileobj=io.BytesIO(data))as archive:archive.extractall(dest,filter='data')
 s['kernel_header_pin']=subprocess.check_output(['git','-C',ROOT/'kernel','rev-parse','HEAD'],text=True).strip()
 p=dest/'kernel/kernel/ebpfos/entry_slot_instruction.h';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','-C',ROOT/'kernel','show',s['kernel_header_pin']+':kernel/ebpfos/entry_slot_instruction.h']))
 sdk=w/'sdk';flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','support'],text=True))
 command(raw,'entry-site-build',['clang++-18','-O1',*flags,'-std=c++17','-fexceptions','-I'+str(sdk/'kernel-source/tools/lib'),'-I'+str(sdk/'kernel-source/tools/include'),dest/'tools/componentizer/component_link/entry_points.cpp',sdk/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'entry-points'])

def finish(s):
 w=Path(s['build']);raw=Path(s['raw']);s['initial_image']=s.get('initial_image',s['image']);s['image']=str(IMAGE)
 command(raw,'image-link',[w/'image-link',w/'source-component-final.bc',SOURCE_IMAGE,VMLINUX,w/'original.bc'])
 command(raw,'fields',[w/'field-relocate',SOURCE_IMAGE,VMLINUX,w/'source-fields.tsv',w/'fields.tsv',w/'field-types.csv'])
 command(raw,'compose',[w/'specialize',w/'original.bc','build_open_flags','load:0','32768',w/'proposal.bc',w/'composition.json'])
 (w/'members').write_text('build_open_flags\n')
 for v,unit in [(0,w/'original.bc'),(1,w/'proposal.bc')]:
  command(raw,'opt-'+str(v),['opt-18','-passes=default<O2>',unit,'-o',w/f'v{v}.bc']);command(raw,'emit-'+str(v),['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',w/f'v{v}.bc','-o',w/f'v{v}.o']);command(raw,'entry-abi-'+str(v),[w/'entry-abi',w/f'v{v}.bc',VMLINUX,w/'members',w/f'abi-v{v}.json'])
 q=command(raw,'entry-site',[w/'entry-points',VMLINUX,w/'abi-v0.json',w/'v0.o']);site=json.loads(q.stdout);assert len(site['entries'])==1 and not site['refused'],site;(w/'site.json').write_bytes(q.stdout)
 (w/'sample-plan.json').write_text(json.dumps([dict(function='build_open_flags',slot=0,result_bits=32,scalar_differential=False)]));table('inputs',[dict(role=role,path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size)for role,p in [('image',IMAGE),('source_image',SOURCE_IMAGE),('source_IR',SOURCE/'component-final.bc'),('controller',w/'controller'),('original',w/'v0.o'),('proposal',w/'v1.o'),('compiler',w/'specialize')]])
 table('preparation',[dict(function='build_open_flags',already_linked=True,selector='load:0',constant=32768,original_C_source_recompilations=0,derived_emissions=2,KVM_calls=0,canonical_copies=0)])
 s['phase']='prepared; counted preflight required';STATE.write_text(json.dumps(s));archive(s)
 with(HERE/'analysis.md').open('a')as f:f.write('\nRaw:`'+str(raw.relative_to(ROOT))+'/`. [Actual inputs](inputs.csv),[preparation](preparation.csv). The source andactual execution use RT’s existing reserved-entry image;ordinary image andfield tools preserve/check its bindings without copying a canonical image.\n')
 print(json.dumps(s),flush=True)

def run(arm):
 s=json.loads(STATE.read_text());raw=Path(s['raw']);w=Path(s['build']);label='open-'+arm;assert not(raw/'kvm'/label).exists(),'retain actual attempt'
 if arm in ['forward','reverse']:
  b=raw/'kvm/open-counted';assert int(gzip.decompress((b/'controller.rc.gz').read_bytes()))==0
  a=list(csv.DictReader(gzip.decompress((b/'timed-application-counts.csv.gz').read_bytes()).decode().splitlines()))
  for version,key in [(1,'original_calls'),(2,'proposed_calls')]:assert all(int(r[key])>0 for r in a if int(r['active_version'])==version)
 sys.path.insert(0,str(w/'source/experiments/rt-live'));from component_run import guest
 files={n:w/n for n in ['controller','manager.o','observer.o','v0.o','v1.o','fields.tsv','site.json','sample-plan.json']}
 if arm=='counted':files['controller']=w/'controller-counted'
 launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n/controller open '+('native'if arm=='native'else'counted'if arm=='counted'else'active')+' '+('reverse'if arm=='reverse'else'forward')+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n';pack(raw/(label+'-launch.sh.gz'),launch.encode());begin=time.monotonic_ns();guest(w/'guests'/label,raw/'kvm',IMAGE,files,launch,label,retire_staging=True,timeout_seconds=600)
 p=raw/'kvm'/label/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes()))if p.exists()else None;pack(raw/(label+'-attempt.json.gz'),dict(controller_rc=rc,host_guest_wall_ns=time.monotonic_ns()-begin));print(label,rc,flush=True)
 if rc!=0:raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['prepare','resume-host','counted','native','forward','reverse','archive']);a=p.parse_args()
 if a.step=='prepare':prepare()
 elif a.step=='resume-host':finish(json.loads(STATE.read_text()))
 elif a.step=='archive':archive(json.loads(STATE.read_text()))
 else:run(a.step)
