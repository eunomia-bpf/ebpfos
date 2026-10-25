#!/usr/bin/env python3
"""Run the isolated text-page kernel under KVM and retain every result."""
import argparse
import gzip
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from runtime.link.pipeline import guest


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--image',type=Path,required=True);p.add_argument('--label',required=True)
 p.add_argument('--negative',action='store_true')
 p.add_argument('--diagnostic',action='store_true',help='print rows on serial; exclude this boot from cost results')
 a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
 client=w/'client'
 command=['gcc','-O2','-Wall','-Wextra','-Werror','-static',str(Path(__file__).with_name('client.c')),'-o',str(client)]
 result=subprocess.run(command,capture_output=True,text=True)
 (r/(a.label+'-client-build.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=result.returncode,stdout=result.stdout,stderr=result.stderr)).encode()))
 result.check_returncode()
 for name in ['run.py','client.c','control.h']:
  (r/(a.label+'-'+name+'.gz')).write_bytes(gzip.compress(Path(__file__).with_name(name).read_bytes()))
 option=' --negative'if a.negative else''
 destination='| /bin/busybox tee /output/text-pages.csv'if a.diagnostic else'> /output/text-pages.csv'
 launch=f'''/bin/busybox --install -s /bin
mkdir -p /tmp
set -o pipefail
/client{option} 2> /output/client.stderr {destination}
echo $? > /output/client.rc
echo 0 > /output/launch.rc
'''
 extra=['-append','console=ttyS0 loglevel=3 panic=-1 clocksource=tsc tsc=reliable init=/init text_page_test.mirror_cpa=0']if a.negative else[]
 if a.diagnostic:extra+=['-monitor','unix:'+str(w/'qemu.monitor')+',server=on,wait=off']
 guest(w,r,a.image.resolve(),{'client':client},launch,a.label,memory_mib=512,
       extra_qemu_args=extra,timeout_seconds=240,retire_staging=True)
 code=gzip.decompress((r/a.label/'client.rc.gz').read_bytes()).strip()
 print(json.dumps(dict(label=a.label,client_rc=code.decode(),kvm=True)),flush=True)
 if code!=b'0':raise RuntimeError('text-page client failed; raw rows and kernel output retained')


if __name__=='__main__':main()
