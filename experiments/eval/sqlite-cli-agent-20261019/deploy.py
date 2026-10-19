"""Freeze packaged CLI inputs and the cost-aware trial before any pricing."""
from pathlib import Path
import gzip,hashlib,json,shlex,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import table
from runtime.measurement_build import build_measurement
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked
STATE=ROOT/'.build/wk-whole-kernel/sqlite-cli-current.json'

def main():
 s=json.loads(STATE.read_text());w=Path(s['build']);r=Path(s['raw']);assert not(w/'plan.json').exists(),'retain fixed plan'
 begin=time.monotonic_ns();costs=[]
 def command(label,args,**kwargs):
  args=list(map(str,args));b=time.monotonic_ns();p=subprocess.run(args,capture_output=True,**kwargs);elapsed=time.monotonic_ns()-b
  (r/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode,elapsed_ns=elapsed)).encode()+b'\n'+p.stdout+p.stderr,mtime=0));costs.append(dict(stage=label,elapsed_ns=elapsed));p.check_returncode();return p
 entry=json.loads(gzip.decompress((r/'original-aa8331/prepared.json.gz').read_bytes()));assert len(entry)==1 and entry[0]['status']=='emitted'
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
 command('composer-build',['clang++-18','-O1',*flags,'-std=c++17',ROOT/'tools/componentizer/component_link/call_argument_policy.cpp','-o',w/'composer'])
 command('composer-controls',['python3',ROOT/'tools/componentizer/component_link/test_call_argument_policy.py',w/'composer'])
 command('policy',['clang-18','-target','bpf','-O1','-emit-llvm','-c',ROOT/'experiments/rt-live/policy-conflict/policies.c','-o',w/'policy.bc'])
 base=w/'original-aa8331/entry/1/component/component-final.bc'
 command('compose',[w/'composer',base,w/'policy.bc','__x64_sys_mmap','__ebpfos_native_packet_ksys_mmap_pgoff','3',w/'proposal.bc',w/'composition.json','readonly_shared_prefault','--or-mask=32768'])
 files={}
 for i,ir in enumerate([base,w/'proposal.bc']):
  command('matched-opt-'+str(i),['opt-18','-passes=default<O2>',ir,'-o',w/f'v{i}.bc'])
  command('emit-'+str(i),['llc-18','-mtriple=bpf','-mcpu=v4','-O2','-filetype=obj',w/f'v{i}.bc','-o',w/f'v{i}.o'])
  files[f'v{i}.o']=str(w/f'v{i}.o');files[f'fields-v{i}.tsv']=entry[0]['fields']
  row=dict(entry[0],object=f'/v{i}.o',fields=f'/fields-v{i}.tsv');p=w/f'catalog-v{i}.json';p.write_text(json.dumps([row]));files[p.name]=str(p)
 sqlite=w/'sqlite/usr/bin/sqlite3';lib=w/'sqlite/usr/lib/x86_64-linux-gnu/libsqlite3.so.0.8.6'
 assert sqlite.exists()and lib.exists()
 db=w/'shared.db';sql='PRAGMA journal_mode=OFF;CREATE TABLE records(id INTEGER PRIMARY KEY,value INTEGER,payload BLOB);WITH RECURSIVE x(i) AS(VALUES(0) UNION ALL SELECT i+1 FROM x WHERE i<16383) INSERT INTO records SELECT i,i*17+3,zeroblob(3500) FROM x;'
 command('database-create',[sqlite,db,sql],env={'LD_LIBRARY_PATH':str(lib.parent)})
 expected=17*16384*16383//2+3*16384;uri='file:/shared.db?immutable=1&vfs=unix-none'
 scan=''.join(f'.open "{uri}"\nPRAGMA mmap_size=1073741824;PRAGMA cache_size=-64;SELECT sum(value),sum(length(payload)) FROM records;\n'for _ in range(8))
 lookup=f'.open "{uri}"\nPRAGMA mmap_size=1073741824;PRAGMA cache_size=-64;'+''.join(f'SELECT value,length(payload) FROM records WHERE id={(i*7919+37)%16384};\n'for i in range(100))
 for name,text in [('scan.sql',scan),('lookup.sql',lookup)]:
  p=w/name;p.write_text(text);files[name]=str(p)
 expected_scan=('1073741824\n'+str(expected)+'|57344000\n')*8
 expected_lookup='1073741824\n'+''.join(str(((i*7919+37)%16384)*17+3)+'|3500\n'for i in range(100))
 for name,text in [('scan.expected',expected_scan),('lookup.expected',expected_lookup)]:
  (w/name).write_text(text);(r/(name+'.gz')).write_bytes(gzip.compress(text.encode(),mtime=0))
 files.update({'sqlite3':str(sqlite),'libsqlite3.so.0':str(lib),'libc.so.6':'/lib/x86_64-linux-gnu/libc.so.6','libm.so.6':'/lib/x86_64-linux-gnu/libm.so.6','libz.so.1':'/lib/x86_64-linux-gnu/libz.so.1','libreadline.so.8':'/lib/x86_64-linux-gnu/libreadline.so.8','libtinfo.so.6':'/lib/x86_64-linux-gnu/libtinfo.so.6','ld-linux-x86-64.so.2':'/lib64/ld-linux-x86-64.so.2','shared.db':str(db)})
 rt=ROOT/'.build/rt-distinct-components-image-20261018-01/groups-demo'
 files.update({'function-link':str(rt/'controller/controller'),'manager.o':str(rt/'controller/function_entries.bpf.o'),'task-manager.o':str(rt/'controller/task_views.bpf.o'),'observer.o':str(rt/'observer.o')})
 b=time.monotonic_ns();files['function-measure']=str(build_measurement(w/'measurement',r/'measurement-build'));costs.append(dict(stage='measurement-build',elapsed_ns=time.monotonic_ns()-b))
 sample=w/'sample-plan.json';sample.write_text(json.dumps([dict(function='__x64_sys_mmap',slot=0,result_bits=64,scalar_differential=False)]));files[sample.name]=str(sample)
 def cli(script):return ['/ld-linux-x86-64.so.2','--library-path','/','/sqlite3','-batch','-readonly',uri,'.read /'+script]
 plan=dict(scope='task',resident_versions=True,native_peer=True,job_counts=True,functions=['__x64_sys_mmap'],clock='CLOCK_MONOTONIC',rounds=4,samples=8,warmups=1,reverse_rounds=True,phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],workloads=[dict(name='sqlite-scan',argv=cli('scan.sql'),peer_argv=cli('lookup.sql'))],evolution=dict(proposal='proposal',reference='original',workload='sqlite-scan',future_jobs=5000,minimum_gain=.05,minimum_win_fraction=.75,known_cost_file='/known-cost.ns'))
 p=w/'plan.json';p.write_text(json.dumps(plan));files[p.name]=str(p);(HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 session=dict(image='/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage',files=files,controller='function-link',manager='manager.o',task_manager='task-manager.o',catalog='catalog-v0.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=4096,timeout_seconds=1200)
 (HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
 table(HERE,'deployment-preparation',costs)
 table(HERE,'inputs',[dict(name=n,path=p,bytes=Path(p).stat().st_size,sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())for n,p in files.items()])
 table(HERE,'application-contract',[dict(application='unchanged Ubuntu sqlite3 CLI3.45.1-1ubuntu2.8',database_bytes=db.stat().st_size,rows=16384,payload_bytes=3500,scan_connections_per_job=8,indexed_native_sibling_queries_per_job=100,future_jobs=5000,qualified_samples=32,gain_threshold_percent=5,minimum_wins=24,clock='CLOCK_MONOTONIC',storage='RAM-backed initramfs;immutable read-only unix-none;no durability ordevice claim')])
 s.update(phase='fixed packaged CLI plan;pilot pending',prepare_command_ns=sum(c['elapsed_ns']for c in costs),prepare_wall_ns=time.monotonic_ns()-begin);STATE.write_text(json.dumps(s))
 with locked(ROOT)as phase:submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],note='WK fresh mmap body admits onaa8331 after retained fdc2 missing-export refusal. Existing bounded policy composed withmatchedO2;packaged SQLite CLI plan fixed beforepricing:8scanconnections/native100lookup sibling,32pairs,5000futurejobs,5percent/24wins/payback. No new source target/name;pilot andapplication pricing pending.')
 print(s['phase'],flush=True)

if __name__=='__main__':main()
