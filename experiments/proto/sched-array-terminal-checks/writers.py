#!/usr/bin/env python3
"""Ask the frozen source-write compiler for the exposed original store."""
import argparse,gzip,json,os,subprocess,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();r=a.raw.resolve();d=r/'writer-diagnostic';d.mkdir(exist_ok=True);i=json.load(gzip.open(r/'identity.json.gz','rt'));base=Path(i['baseline']);image=Path(i['frozen']['kernel_build']);env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux'))
with zipfile.ZipFile(base/'module-sources.zip') as z:before=gzip.decompress(z.read('units/3796.bc.gz'))
for arm,blob in [('before',before),('after',gzip.decompress((r/'units/3796.bc.gz').read_bytes()))]:
 (d/(arm+'.bc')).write_bytes(blob)
 cmd=list(map(str,[r/'work/field-tool','--input',d/(arm+'.bc'),'--btf',image/'vmlinux','--table',d/(arm+'-scalar.tsv'),'--report',d/(arm+'-sites.tsv'),'--load-table',d/(arm+'-fields.tsv')]))
 result=subprocess.run(cmd,env=env,capture_output=True);(d/(arm+'-command.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=cmd,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr));result.check_returncode()
 print(arm,'derived rows',len((d/(arm+'-fields.tsv')).read_text().splitlines())-1)
