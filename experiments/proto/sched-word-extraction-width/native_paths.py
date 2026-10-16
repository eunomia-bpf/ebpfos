#!/usr/bin/env python3
"""Stream matching native ELF disassembly; retain only selected direct callers."""
from pathlib import Path
import argparse,csv,gzip,json,re,subprocess,io
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();image=Path('.build/rt-whole-scheduler-20261016-01/ondemand/image/vmlinux').resolve()
rows=json.loads(gzip.decompress((out/'selected-inputs.json.gz').read_bytes()));targets={int(x['site']['entry_address'])%(1<<64):x['function'] for x in rows};edges=[];caller=''
args=['objdump','--insn-width=16','-d',str(image)]
process=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
for line in process.stdout:
 m=re.match(r'^([0-9a-f]+) <([^>]+)>:',line)
 if m:caller=m[2];continue
 m=re.match(r'^\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}[ \t]+)+)\s*((?:call|jmp)\s+([0-9a-f]+).*)',line)
 if m and int(m[4],16) in targets:edges.append(dict(function=targets[int(m[4],16)],caller=caller,address=int(m[1],16),bytes=bytes.fromhex(m[2]).hex(),instruction=m[3],target=int(m[4],16)))
error=process.stderr.read();rc=process.wait();(out/'native-caller-scan.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=rc,stderr=error,selected_functions=list(targets.values()),direct_edges=len(edges))).encode()));assert rc==0,error
s=io.StringIO();writer=csv.DictWriter(s,fieldnames=['function','caller','address','bytes','instruction','target'],lineterminator='\n');writer.writeheader();writer.writerows(edges);(out/'native-callers.csv.gz').write_bytes(gzip.compress(s.getvalue().encode()))
for name in sorted({x['caller'] for x in edges}):
 text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble='+name,str(image)]);(out/('caller-'+name+'.asm.gz')).write_bytes(gzip.compress(text))
for name in targets.values():
 text=subprocess.check_output(['objdump','--insn-width=16','-d','--disassemble='+name,str(image)]);(out/('native-'+name+'.asm.gz')).write_bytes(gzip.compress(text))
print('Selected native direct edges:',len(edges),'full caller functions:',len({x['caller'] for x in edges}))
