"""Stage the retained component and continuous nginx client; compile nothing."""
import argparse,importlib.util,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT));HERE=Path(__file__).resolve().parent
from experiments.perf.attribution.applications import runtime_dependencies
from experiments.perf.realtime.run import execute
from tools.toolchain import HOME
from elftools.elf.elffile import ELFFile
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');a=p.parse_args();a.preflight=False;a.package=a.tree/'raw/nginx-http-component-20261128/package'
source=ROOT/'experiments/usecases/uc1-specialized/nginx-http-20261128/run.py';spec=importlib.util.spec_from_file_location('nginx_cohort',source);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
files,script=module.prepare(a,'control',a.out)
script=script.replace('/usr/bin/python3.12 /guest-run.py control cohort','/usr/bin/python3.12 /live.py')
files.update({'live.py':HERE/'guest.py','observer.py':HERE/'observer.py','guest_run.py':source.parent/'guest-run.py'})
files.update({'switch/'+name:Path(path) for name,path in json.loads((a.package/'files.json').read_text()).items()})
loader=HOME/'llvm-bpf/bin/image-link';files['usr/local/bin/image-link']=loader;files.update(runtime_dependencies({'usr/local/bin/image-link':loader},()))
with Path('/workspaces/store/apps/static/wrk').open('rb')as f:
 elf=ELFFile(f)
 if elf.header.e_type!='ET_EXEC':raise RuntimeError('retained wrk requires relocation-aware observer')
 address=next(s.entry.st_value for s in elf.get_section_by_name('.symtab').iter_symbols()if s.name=='statistics')
layout=a.out/'observer-layout.json';layout.write_text(json.dumps(dict(wrk_statistics=address,origin='retained ELF statistics symbol; retained src/stats.h count/limit/min/max then uint64 bins'),indent=2)+'\n');files['observer-layout.json']=layout
subprocess.run(['sh','-n'],input=script,text=True,check=True);(a.out/'launch.sh').write_text(script)
(a.out/'live-prepared.json').write_text(json.dumps(dict(package=str(a.package),files={k:str(v)for k,v in files.items()},component_build=False,client_build=False,host_cpus=[0,1,2,3],guest_memory_mib=2048),indent=2)+'\n')
if not a.prepare_only:execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),91,files,script,timeout_seconds=600)
