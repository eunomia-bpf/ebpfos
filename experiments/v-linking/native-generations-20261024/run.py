#!/usr/bin/env python3
"""Run native modules through RT's ordinary entry journal in real KVM."""
import argparse,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'native-transactions-20261024'
def main():
 p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',default='native');a=p.parse_args()
 w=a.work.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
 subprocess.run(['cc','-static','-O2',str(HERE/'hold.c'),'-o',str(w/'module-hold')],check=True)
 subprocess.run(['cc','-static','-O2',str(PARENT/'workload.c'),'-o',str(w/'native-workload')],check=True)
 rows=(w/'fixture/functions.tsv').read_text().splitlines();modules=sorted((w/'modules').glob('rt_version_*.ko'),key=lambda f:int(f.stem.rsplit('_',1)[1]))
 (w/'module-functions.tsv').write_text(''.join(row.split()[0]+'\trt_module_function_'+str(i)+'\trt_module_function_'+str(i)+'\n' for i,row in enumerate(rows)))
 (w/'generations.tsv').write_text(''.join('/'+module.name+' /module-functions.tsv\n' for module in modules))
 cmd=['python3',ROOT/'tools/rt.py','native-link','--manifest',w/'fixture/functions.tsv','--sdk',ROOT/'kernel',
  '--libbpf',ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a',
  '--image',w/'build/arch/x86/boot/bzImage','--work',w/a.run,'--out',out/a.run,
  '--setup',w/'fixture/setup.tsv','--workload',PARENT/'workload.sh','--rounds','1',
  '--generations',w/'generations.tsv','--generation-workload',HERE/'hold.sh',
  '--file','native-workload='+str(w/'native-workload'),'--file','module-hold='+str(w/'module-hold'),
  '--file','module-functions.tsv='+str(w/'module-functions.tsv')]
 for module in modules:cmd+=['--file',module.name+'='+str(module)]
 subprocess.run(list(map(str,cmd)),check=True)
if __name__=='__main__':main()
