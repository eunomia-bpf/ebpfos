"""Compose two C roots as one receive component with the existing producer."""
import argparse,json,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT));HERE=Path(__file__).resolve().parent
from runtime.link.image import prepare
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--dry-run',action='store_true');p.add_argument('--protocol',choices=('http','memcached','memcached-mutable','dns-tcp'),default='http');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
preamble=HERE/'preamble.h'
if a.protocol.startswith('memcached'):
 preamble=a.out/'preamble.h'
 preamble.write_text('#define RC_SERVER_PORT 11211\n#define RC_HTTP_DATE 0\n'+('#define RC_MEMCACHED_MUTABLE 1\n'if a.protocol=='memcached-mutable'else'')+(HERE/'preamble.h').read_text())
if a.protocol=='dns-tcp':
 preamble=a.out/'preamble.h'
 preamble.write_text('#define RC_SERVER_PORT 5353\n#define RC_HTTP_DATE 0\n#define RC_DNS_TCP 1\n'+(HERE/'preamble.h').read_text())
commands=[]
for name,source in [('inet_accept','net/ipv4/af_inet.c'),('tcp_close','net/ipv4/tcp.c')]:
 recipe=str(Path(source).with_name('.'+Path(source).stem+'.o.cmd'))
 cmd=[sys.executable,str(ROOT/'tools/eval/composition/source.py'),'--tree',str(a.tree),'--out',str(a.out/name),'--function',name,'--source',source,'--recipe',recipe,'--definitions',str(HERE),'--preamble',str(preamble)]
 if name=='inet_accept':cmd+=['--support-function','rc_ready']
 if name=='tcp_close'and a.protocol=='memcached-mutable':cmd+=['--also-function','tcp_recvmsg']
 commands.append((name,cmd))
(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
if a.dry_run:print(json.dumps(dict(commands=commands,image_build=False)));raise SystemExit(0)
def one(item):
 name,cmd=item
 with (a.out/(name+'.log')).open('w')as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
 return json.loads((a.out/name/'bound/entries.json').read_text())
with ThreadPoolExecutor(max_workers=2)as pool:groups=list(pool.map(one,commands))
entries=[x for g in groups for x in g];(a.out/'entries.json').write_text(json.dumps(entries,indent=2)+'\n');prepare(entries,a.out/'package');print(json.dumps(dict(entries=len(entries),package=str(a.out/'package'))))
