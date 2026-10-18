from pathlib import Path
import json,gzip,subprocess,shlex,sys,time
R=Path(__file__).resolve().parents[3];s=json.loads((R/'.build/wk-whole-kernel/exit-costs-current.json').read_text());w=Path(s['build']);raw=Path(s['raw']);source=w/'source/experiments/rt-live';sdk=w/'sdk'
def pack(p,x):p.write_bytes(gzip.compress(x if isinstance(x,bytes)else json.dumps(x).encode(),mtime=0))
t=(w/'controller.cpp').read_text();marker=' std::ofstream("/output/qualification.csv")';assert marker in t
insert=''' std::ofstream("/output/parent-status.txt")<<contents("/proc/self/status");
 std::ofstream("/output/parent-maps.txt")<<contents("/proc/self/maps");
 std::ofstream("/output/parent-smaps.txt")<<contents("/proc/self/smaps_rollup");
 std::ofstream("/output/resource-context.csv")<<"arm,active_version,priced_jobs\\n"<<arm<<",0,0\\n";
 if(!native){component.detach_observers();component.close_producers();close(manager);}return 0;
'''
p=w/'resource-controller.cpp';p.write_text(t.replace(marker,insert+marker));inc=['-I'+str(sdk/'kernel-source'/p)for p in ['include/uapi','tools/include','tools/lib']];libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True));args=list(map(str,['clang++-18','-static','-O2','-std=c++17','-pthread','-DRT_ENTRY_CAPACITY=16','-DRT_TASK_EXPORTS=32','-DRT_INDEPENDENT_OBJECTS',*inc,'-I/usr/lib/llvm-18/include','-I'+str(source),p,sdk/'tools/field_authority.o',sdk/'tools/field_authority_load.o',sdk/'libbpf/libbpf.a',*libs,'-lelf','-lz','-lzstd','-o',w/'resource-controller']));begin=time.monotonic_ns();q=subprocess.run(args,capture_output=True);pack(raw/'resource-controller-build.json.gz',dict(argv=args,rc=q.returncode,wall_ns=time.monotonic_ns()-begin,stdout=q.stdout.decode(),stderr=q.stderr.decode()));q.check_returncode()
sys.path.insert(0,str(source));from component_run import guest
for label,arm in [('resource-native','native'),('resource-loaded','forward')]:
 assert not(raw/'resource-kvm'/label).exists()
 files={n:w/n for n in ['task-manager.o','observer.o','task-components.json','expected-sha256','__x64_sys_exit-component.o','__x64_sys_exit-fields.tsv','__x64_sys_exit_group-component.o','__x64_sys_exit_group-fields.tsv']};files['controller']=w/'resource-controller'
 launch=f'/bin/busybox --install -s /bin\nmkdir -p /tmp\n/controller {arm} > /output/controller.log 2>&1\necho $? > /output/controller.rc\n';pack(raw/(label+'-launch.sh.gz'),launch.encode());begin=time.monotonic_ns();guest(w/'guests'/label,raw/'resource-kvm',Path(s['image']),files,launch,label,retire_staging=True,timeout_seconds=600);p=raw/'resource-kvm'/label/'controller.rc.gz';rc=int(gzip.decompress(p.read_bytes()))if p.exists()else None;pack(raw/(label+'-attempt.json.gz'),dict(controller_rc=rc,host_guest_wall_ns=time.monotonic_ns()-begin));assert rc==0;print(label,rc,flush=True)
pack(raw/'resource-reader.py.gz',Path(__file__).read_bytes())
