#!/usr/bin/env python3
"""Replay archived guest payloads with a larger inherited file-descriptor limit."""
import argparse,gzip,json,sys,tarfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'rt-live'))
from component_run import guest,packed

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source','image','work','out']:p.add_argument('--'+key,required=True,type=Path)
 a=p.parse_args();a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
 inputs=a.work/'inputs';inputs.mkdir();prefix='coverage/compiled-counted/compiled-counted-guest/fs/';files={}
 for name in ['executed-components.tar.gz','executed-tools.tar.gz']:
  with tarfile.open(a.source/name,'r:gz')as archive:
   for member in archive:
    if not member.isfile()or not member.name.startswith(prefix):continue
    relative=member.name.removeprefix(prefix)
    if relative=='init'or('/'in relative and relative!='bin/busybox'):continue
    path=inputs/relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(archive.extractfile(member).read());path.chmod(member.mode);files[relative]=path.resolve()
 launch=gzip.decompress((a.source/'coverage/compiled-counted-launch.sh.gz').read_bytes()).decode()
 launch='/bin/busybox cat /proc/self/limits > /output/launcher-limits-before\nulimit -n 65536\necho $? > /output/raise-limit.rc\n/bin/busybox cat /proc/self/limits > /output/launcher-limits-after\n'+launch
 packed(a.out/'compiled-counted-launch.sh.gz',launch.encode());packed(a.out/'input-files.json.gz',json.dumps({k:str(v)for k,v in files.items()}).encode())
 guest(a.work/'compiled-counted',a.out,a.image.resolve(),files,launch,'compiled-counted')
 print(gzip.decompress((a.out/'compiled-counted/summary.json.gz').read_bytes()).decode(),flush=True)
if __name__=='__main__':main()
