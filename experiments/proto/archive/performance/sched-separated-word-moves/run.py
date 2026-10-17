#!/usr/bin/env python3
"""Move selection across independent allocated instructions; no new timings."""
from pathlib import Path
import argparse,subprocess,gzip,json,shlex,importlib.util
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());BASE=HERE / '../sched-composed-word-arithmetic';WORDS=HERE / '../sched-word-extraction-width';RT=ROOT/'.build/rt-whole-scheduler-20261016-01/ondemand';SDK=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','shape','dump','math','switch'],required=True);p.add_argument('--form',default='scan');a=p.parse_args();out=a.out.resolve();w=out/'work';w.mkdir(parents=True,exist_ok=True)
def command(label,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','irreader','bitwriter','linker'],text=True));inc=['-I'+str(SDK/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT)]
if a.stage in ['build','shape']:
 if a.stage=='build':command('baseline-build',['python3',BASE/'run.py','--out',out,'--stage','build'])
 for name,source in [('adjacent',BASE/'late.cpp'),('scan',HERE/'scan.cpp')]:command(name+'-build',['clang++-18','-shared','-fPIC','-O2',*flags,'-std=c++17',source,'-o',w/(name+'.so')])
 for label in ['cputime_adjust-composed','vruntime_eligible-composed','math-composed']:
  command(label+'-allocated',['llc-18','-mtriple=bpf','-mcpu=v4','-stop-after=virtregrewriter',w/(label+'.bc'),'-o',w/(label+'-allocated.mir')])
  command(label+'-allocated-emit',['llc-18','-mtriple=bpf','-mcpu=v4','-start-after=virtregrewriter','-verify-machineinstrs','-filetype=obj',w/(label+'-allocated.mir'),'-o',w/(label+'-allocated.o')])
  for name,passname in [('adjacent','proto-late-word-move'),('scan','proto-separated-word-move')]:
   command(label+'-'+name+'-select',['llc-18','-mtriple=bpf','-mcpu=v4','-load',w/(name+'.so'),'-run-pass='+passname,'-verify-machineinstrs',w/(label+'-allocated.mir'),'-o',w/(label+'-'+name+'.mir')])
   command(label+'-'+name+'-emit',['llc-18','-mtriple=bpf','-mcpu=v4','-start-after=virtregrewriter','-verify-machineinstrs','-filetype=obj',w/(label+'-'+name+'.mir'),'-o',w/(label+'-'+name+'.o')])
 libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True));command('readback-build',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=234','-DRT_INDEPENDENT_OBJECTS',*inc,'-I/usr/lib/llvm-18/include',WORDS/'entry_readback.cpp',w/'field_authority.o',w/'field_authority_load.o',SDK/'libbpf/libbpf.a',*libraries,'-lelf','-lz','-lzstd','-o',w/'readback'])
 command('effects-build',['clang++-18','-O2',*flags,'-std=c++17',BASE/'effects.cpp','-o',w/'effects'])
 rows=json.loads(gzip.decompress((out/'selected-inputs.json.gz').read_bytes()));(out/'source-effects.csv.gz').write_bytes(gzip.compress(command('source-effects',[w/'effects',*[p for row in rows for p in [Path(row['object']).parent/'component-final.bc',w/(row['function']+'-composed.bc')]]])))
 command('controls',['python3',HERE/'controls.py','--out',out])
else:
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);image=RT/'image/arch/x86/boot/bzImage'
 if a.stage=='dump':
  rows=json.loads(gzip.decompress((out/'selected-inputs.json.gz').read_bytes()));files={'control':w/'dump'};launch=''
  for row in rows:
   name=row['function'];files[name+'.tsv']=Path(row['fields'])
   for form in ['allocated','adjacent','scan']:
    label=name+'-'+form;files[label+'.o']=w/(name+'-composed-'+form+'.o');launch+='mkdir -p /output/'+label+'\n/control '+label+' '+name+' /'+name+'.tsv > /output/'+label+'/control.log 2>&1\necho $? > /output/'+label+'/control.rc\n'
  t.guest(w/'dump-guest',out/'dump',image,files,launch,'dump')
 elif a.stage=='math':t.guest(w/('math-'+a.form),out/('math-'+a.form),image,{'control':w/'arithmetic','math.o':w/('math-composed-'+('allocated' if a.form=='native' else a.form)+'.o')},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','math')
 else:
  rows=json.loads(gzip.decompress((out/'selected-inputs.json.gz').read_bytes()));files={'controller':w/'readback','manager.o':RT/'manager.o','workload':ROOT/'experiments/rt-live/workload.sh','scheduler-load':SDK/'scheduler-load'}
  for i,row in enumerate(rows):files[f'f{i}.o']=w/(row['function']+'-composed-scan.o');files[f'f{i}.tsv']=Path(row['fields']);row['object']=f'/f{i}.o';row['fields']=f'/f{i}.tsv'
  manifest=w/'manifest.json';manifest.write_text(json.dumps(rows));files['manifest.json']=manifest;t.guest(w/'switch-guest',out/'switch',image,files,'/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 /controller /manifest.json /manager.o compiled > /output/controller.log 2>&1\necho $? > /output/controller.rc\n','switch')
print(a.stage,a.form,'complete; no timing')
