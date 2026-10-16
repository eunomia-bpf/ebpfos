#!/usr/bin/env python3
"""Build evaluation-only C/C++ transport and run four focused, serial KVM guests."""
import argparse,gzip,json,shlex,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from component_run import guest,packed

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['manifest','old-manifest','image','sdk','libbpf','authority','authority-load','scheduler-load','work','out']:
  p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--arm',choices=['native-plain','compiled-plain','native-observed','compiled-observed'],action='append')
 a=p.parse_args();w=a.work.resolve();o=a.out.resolve();w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
 def read(path):return json.loads(gzip.decompress(path.read_bytes())if path.suffix=='.gz'else path.read_bytes())
 rows=read(a.manifest);old={r['function']:r for r in read(a.old_manifest)}
 files={'workload':ROOT/'experiments/rt-live/workload.sh','scheduler-load':a.scheduler_load.resolve()};versions=[]
 for row in rows:
  prior=old.get(row['function'])
  if prior and prior['object']!=prior.get('next_object',prior['object']):
   row['next_object']=row['object'];row['next_fields']=row['fields'];row['object']=prior['object'];row['fields']=prior['fields']
   versions.append({k:row[k]for k in ['function','object','next_object','fields','next_fields']})
 # Retain host artifact names before replacing them with guest paths.
 packed(o/'host-manifest.json.gz',json.dumps(rows).encode());packed(o/'changed-versions.json.gz',json.dumps(versions).encode())
 for row in rows:
  for key in ['object','fields','next_object','next_fields']:
   if key not in row:continue
   path=Path(row[key]).resolve();name='artifact-'+str(len(files))+('.o'if key.endswith('object')else'.tsv');files[name]=path;row[key]='/'+name
 manifest=w/'functions.json';manifest.write_text(json.dumps(rows));files['functions.json']=manifest
 sdk=a.sdk.resolve();inc=['-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib')]
 defines=['-DRT_ENTRY_CAPACITY=256','-DRT_INDEPENDENT_OBJECTS']
 def build(name,args):
  proc=subprocess.run(list(map(str,args)),capture_output=True);packed(o/(name+'-build.log.gz'),json.dumps({'argv':list(map(str,args)),'rc':proc.returncode}).encode()+b'\n'+proc.stdout+proc.stderr)
  if proc.returncode:raise RuntimeError(proc.stderr.decode(errors='replace')[-2500:])
 libs=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 build('controller',['clang++-18','-static','-O2','-std=c++17',*defines,*inc,'-I/usr/lib/llvm-18/include',HERE/'controller.cpp',a.authority.resolve(),a.authority_load.resolve(),a.libbpf.resolve(),*libs,'-lelf','-lz','-lzstd','-o',w/'controller'])
 build('bench',['gcc','-static','-O2','-Wall','-Wextra',HERE/'bench.c','-o',w/'bench'])
 for label,source in [('manager',ROOT/'experiments/rt-live/function_entries.bpf.c'),('observer',ROOT/'experiments/rt-live/function_entries_observe.bpf.c'),('invalid',HERE/'invalid.bpf.c')]:
  build(label,['clang-18','-target','bpf','-mcpu=v3','-O2','-g',*defines,*inc,'-I/usr/include/x86_64-linux-gnu','-c',source,'-o',w/(label+'.o')])
 files.update({name:w/name for name in ['controller','bench','manager.o','observer.o','invalid.o']})
 packed(o/'input-files.json.gz',json.dumps({k:str(v)for k,v in files.items()}).encode())
 packed(o/'source-identity.txt.gz',subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT)+subprocess.check_output(['clang++-18','--version'])+subprocess.check_output(['git','-C','kernel','rev-parse','HEAD'],cwd=ROOT))
 for arm in a.arm or ['native-plain','compiled-plain','native-observed','compiled-observed']:
  mode,observation=arm.split('-');launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+observation+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
  packed(o/(arm+'-launch.sh.gz'),launch.encode());guest(w/arm,o,a.image.resolve(),files,launch,arm)
  rc=int(gzip.decompress((o/arm/'controller.rc.gz').read_bytes()));summary=json.loads(gzip.decompress((o/arm/'summary.json.gz').read_bytes()))
  print(json.dumps({'arm':arm,'controller_rc':rc,**summary}),flush=True)
  if rc:raise RuntimeError(arm+' controller failed; inspect retained raw evidence')
if __name__=='__main__':main()
