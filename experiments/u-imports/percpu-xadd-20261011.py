#!/usr/bin/env python3
"""Focused GS XADD control; WK alone measures whole-image admission."""
import csv,gzip,hashlib,importlib.util,io,json,re,shlex,subprocess,sys,tarfile
from pathlib import Path
R=Path(__file__).resolve().parents[2];B=R/'.build/u-gs-xadd';T=B/'tools';K=B/'kernel'
C=Path('/workspaces/canonical/20261006-2d3e88d9f');RAW=R/'results/u-percpu-xadd-20261011'
P=R/'experiments/u-imports/percpu-xadd-20261011'
def pack(name,data):
 p=RAW/(name+'.gz');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data))
def run(name,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True)
 pack(name+'.log',json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr)
 print(name,p.returncode,flush=True);p.check_returncode();return p.stdout
def table(kind,rows):
 with Path(str(P)+'-'+kind+'.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def compile():
 RAW.mkdir(exist_ok=True)
 sys.path.insert(0,str(R/'experiments/wk-whole-kernel'))
 s=importlib.util.spec_from_file_location('wk',R/'experiments/wk-whole-kernel/run.py');w=importlib.util.module_from_spec(s);sys.modules[s.name]=w;s.loader.exec_module(w);w.KERNEL_BUILD=K
 run('source',['clang-18','-O2','-g','-DXADD_CONTROL','-emit-llvm','-c',R/'tests/typed-kernel-memory/percpu_store_source.c','-o',B/'source.bc'])
 rows=[]
 selected=list(csv.DictReader((B/'selected/functions-0.tsv').open(),delimiter='\t'))
 for label,src,entry in [('source',B/'source.bc','store_test')]+[(r['id'],B/'selected'/(r['id']+'.bc'),r['function']) for r in selected]:
  prepared=B/('prepared-'+label);work=B/('compile-'+label);work.mkdir(exist_ok=True)
  run(label+'-prepare',[T/'units','--input',src,'--out',prepared,'--prepare'])
  stage,diag,obj=w.lower(T,prepared/'linked.bc',work,RAW/('compile-'+label))
  rows.append(dict(function=entry,stage=stage,diagnostic=w.message(diag) if diag else '',raw=str(RAW.relative_to(R))))
  table('compile',rows);print(entry,stage,diag[-1800:],flush=True)
  if obj is None:continue
  run(label+'-driver',[T/'driver','--input',work/'types.bc','--entry',entry,'--btf',K/'vmlinux','--out',B/(label+'-driver.bc')])
  code=B/(label+'-driver.bc')
  if label=='source':
   run('source-context',[B/'context-driver',code,B/'source-context.bc']);code=B/'source-context.bc'
  run(label+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',code,'-o',B/(label+'.o')])
  run(label+'-fields',[T/'field-tool','--input',code,'--btf',K/'vmlinux','--table',B/(label+'.scalar.tsv'),'--load-table',B/(label+'.fields'),'--report',B/(label+'.sites')])
  run(label+'-ir',['llvm-dis-18',code,'-o',B/(label+'.ll')])
  for p in [code,B/(label+'.o'),B/(label+'.fields'),B/(label+'.sites'),B/(label+'.ll')]:pack('artifacts/'+p.name,p.read_bytes())
 (B/'compiled.json').write_text(json.dumps(rows))
def binaries():
 run('libbpf-build',['make','-C',B/'kernel-source/tools/lib/bpf','-j2'])
 include=['-I',R/'kernel/tools/lib','-I',R/'kernel/tools/include','-I',R/'kernel/tools/include/uapi']
 common=['clang++-18','-O2','-static','-std=c++17',*include];libs=[B/'kernel-source/tools/lib/bpf/libbpf.a','-lelf','-lz','-lzstd']
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','--system-libs'],text=True))
 run('context-driver-build',['clang++-18','-O2',R/'tests/typed-kernel-memory/percpu_store_driver.cpp',*flags,'-std=c++17','-o',B/'context-driver'])
 for name in ['field_authority','field_authority_load']:
  run(name+'-build',['clang-18','-O2',*include,'-c',R/'tools/componentizer/idioms'/(name+'.c'),'-o',B/(name+'.o')])
 run('matrix-build',[*common,'-DXADD_CONTROL',R/'tests/typed-kernel-memory/percpu_arithmetic.cpp',*libs,'-o',B/'matrix'])
 run('bpf-build',[*common,'-DXADD_CONTROL',R/'tests/typed-kernel-memory/percpu_store_execute.cpp',B/'field_authority.o',B/'field_authority_load.o',*libs,'-o',B/'bpf'])
def guests():
 run('native-object',['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',B/'source.bc','-o',B/'native-source.o'])
 run('native-build',['clang++-18','-O2','-std=c++17','-static','-DXADD_CONTROL','-DNATIVE_ORACLE',R/'tests/typed-kernel-memory/percpu_store_execute.cpp',B/'native-source.o','-o',B/'native'])
 s=importlib.util.spec_from_file_location('guest',R/'experiments/u-imports/atomic-retry-20261011.py');h=importlib.util.module_from_spec(s);s.loader.exec_module(h);h.BUILD=B;h.RAW=RAW
 compiled=json.loads((B/'compiled.json').read_text());selected=[r for r in compiled if r['function']!='store_test' and r['stage']=='compiled']
 files=[(B/n,n) for n in ['matrix','bpf','source.o','source.fields']]+[(T/'loader','loader')]
 commands='/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n/matrix > matrix.log 2>&1\necho $? > matrix.rc\n/bpf /source.o /source.fields > effects.csv 2> execution.log\necho $? > execution.rc\n'
 byname={r['function']:r['id'] for r in csv.DictReader((B/'selected/functions-0.tsv').open(),delimiter='\t')}
 for r in selected:
  n=byname[r['function']];files.extend((B/(n+s),n+s) for s in ['.o','.fields'])
  commands+=f'/loader /{n}.o /output/{n} /{n}.fields > /output/{n}.libbpf 2>&1\necho $? > /output/{n}.rc\n'
 out=h.guest('candidate',K/'arch/x86/boot/bzImage',commands,files)
 for n,d in out.items():pack('candidate/'+n,d)
 print(out['matrix.log'].decode(),flush=True);print(out['execution.log'].decode()[-3000:],flush=True)
 rows=[]
 for name,admit,error in re.findall(r'ARITH_CASE name=(\S+) admitted=(\d+) errno=(\d+)',out['matrix.log'].decode()):
  log=out[name+'.verifier'].decode();messages='; '.join(l for l in log.splitlines() if any(x in l for x in ['processed ','invalid ','authority','pointer store:','permission','not a BTF','outside','R1 type=','expected=','prohibited','unbounded','off=','unsupported','cannot ','disallowed']))
  if not log.strip():messages='empty verifier log; load errno '+error
  rows.append(dict(scope='load-only matrix',function=name,stage='verifier',admitted=int(admit),errno=int(error),executed=0,message=messages,raw=str(RAW.relative_to(R))))
 for r in selected:
  n=byname[r['function']];v=json.loads(out[n+'.json']);log=out[n+'.verifier'].decode();messages='; '.join(l for l in log.splitlines() if any(x in l for x in ['processed ','invalid ','authority','pointer store:','not registered','safe for any','unbounded']))
  if v['stage']!='load':messages=out[n+'.libbpf'].decode().strip().splitlines()[-1]
  names=[bytes.fromhex(name[9:]).decode() if name.startswith('__wk_btf_') else name for name in re.findall(r"^Func#\d+ \('([^']+)'\) is safe for any args that match its prototype",log,re.M)]
  own=r['function'] in names
  rows.append(dict(scope='canonical focused named body',function=r['function'],stage=v['stage'],admitted=int(own),errno=v.get('errno',0),executed=0,message=messages,raw=str(RAW.relative_to(R))))
 log=out['source.verifier'].decode()
 messages='; '.join(l for l in log.splitlines() if 'safe for any args' in l or 'processed ' in l)
 rows.append(dict(scope='original instruction-family source global',function='store_test',stage='verifier',admitted=int(out['execution.rc'].strip()==b'0'),errno=0,executed=int(out['execution.rc'].strip()==b'0'),message=messages,raw=str(RAW.relative_to(R))))
 table('verdicts',rows)
 assert out['matrix.rc'].strip()==b'0' and out['execution.rc'].strip()==b'0',(out['matrix.log'],out['execution.log'])
 native=h.guest('native',C/'image.bzImage','/native > /output/effects.csv 2> /output/execution.log\necho $? > /output/execution.rc',[(B/'native','native')])
 assert native['execution.rc'].strip()==b'0',native['execution.log']
 actual=list(csv.DictReader(io.StringIO(out['effects.csv'].decode())));oracle=list(csv.DictReader(io.StringIO(native['effects.csv'].decode())))
 assert len(actual)==len(oracle)==1024 and actual==oracle and all(r['errors']=='0' for r in actual)
 table('differential',[dict(rule='unlocked GS XADD32/64',pairs=1024,cpus=4,bytes_compared=64,old_values_checked=2,differences=0,annotations_added=0,raw=str(RAW.relative_to(R)))])
 (B/'source.jit').write_bytes(out['source.jit'])
 finalize()
def finalize():
 # Recheck saved guest records without repeating execution after a host-report failure.
 actual=list(csv.DictReader(io.StringIO(gzip.open(RAW/'candidate/effects.csv.gz','rt').read())))
 with tarfile.open(RAW/'native-outputs.tar.gz') as archive:
  oracle=list(csv.DictReader(io.StringIO(archive.extractfile('./effects.csv').read().decode())))
 assert len(actual)==len(oracle)==1024 and actual==oracle and all(r['errors']=='0' for r in actual)
 run('jit-object',['objcopy','-I','binary','-O','elf64-x86-64','-B','i386:x86-64',B/'source.jit',B/'jit.o'])
 machine=run('jit-disassembly',['objdump','-D',B/'jit.o']).decode()
 xadds=[l for l in machine.splitlines() if re.search(r'\txadd\s',l)]
 assert len(xadds)==2 and all('%gs:' in l and 'lock' not in l for l in xadds),xadds
 table('machine',[dict(operation='native GS XADD',instructions=len(xadds),locked=0,source_widths='32;64',raw=str(RAW.relative_to(R)))])
 print('DIFFERENTIAL 1024 pairs, zero differences',flush=True)
 paths=[K/'arch/x86/boot/bzImage',K/'vmlinux',K/'.config',C/'image.bzImage',T/'kop-bindings.so',T/'assembly.so',T/'field-tool',B/'source.bc',B/'source.o',B/'source.fields',B/'matrix',B/'bpf',B/'native',B/'kernel-source/tools/lib/bpf/libbpf.a']
 table('identities',[dict(path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()) for p in paths])
 for p in [Path(__file__),R/'kernel/kernel/ebpfos/percpu_xadd.c',B/'build-kernel.py',B/'build-tools.py',B/'kernel-commands.json',B/'tools-commands.json',B/'kernel-complete.json']:
  pack('recipe/'+p.name,p.read_bytes())
 for n in ['kernel-build','config']:pack('recipe/'+n+'.log',gzip.open(B/(n+'.log.gz')).read())
 for n in ['kernel-registration-rebuild.log.gz','kernel-rebuild.json','assembly-cfg-build.log']:
  p=B/n
  pack('recipe/'+n.removesuffix('.gz'),gzip.open(p).read() if n.endswith('.gz') else p.read_bytes())
 table('host',json.loads((B/'host-last/summary.json').read_text()))
 for p in (B/'host-last').rglob('*'):
  if p.is_file():pack('host-final/'+str(p.relative_to(B/'host-last')),p.read_bytes())
if __name__=='__main__':
 RAW.mkdir(exist_ok=True)
 if sys.argv[1]=='binaries':binaries()
 elif sys.argv[1]=='compile':compile()
 elif sys.argv[1]=='guests':guests()
 elif sys.argv[1]=='finalize':finalize()
