#!/usr/bin/env python3
"""Read emitted BTF and actual diagnostic calls; never rewrite source or code."""
import argparse,csv,gzip,io,json,re,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve();work=raw/'work/audit';work.mkdir(exist_ok=True)
def pack(p,v):p.write_bytes(gzip.compress(v if isinstance(v,bytes) else json.dumps(v).encode(),mtime=0))
def command(label,args,record_output=True):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);pack(raw/(label+'.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+(r.stdout if record_output else b'')+r.stderr);r.check_returncode();return r.stdout
command('audit-build',['clang++-18','-O2','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT/'kernel/tools/include/uapi'),HERE/'btf-audit.cpp','-l:libbpf.so.1','-o',raw/'work/btf-audit'])
selected=json.load(gzip.open(raw/'selection.json.gz','rt'));contracts=[];callers=[]
for arm in ['old','producer','contract','both','proof']:
 for r in selected:
  number,name=r['id'],r['function'];obj=work/(arm+'-'+number+'.o');obj.write_bytes(gzip.decompress((raw/arm/'load-objects'/(number+'.o.gz')).read_bytes()))
  result=command('btf-audit-'+arm+'-'+number,[raw/'work/btf-audit',obj,name]).decode();records=list(csv.DictReader(io.StringIO(result)));assert records and all(x['linkage']=='1' for x in records)
  contracts.extend(dict(arm=arm,**x) for x in records)
  unit=work/(arm+'-'+number+'.bc');unit.write_bytes(gzip.decompress((raw/arm/'driver-ir'/(number+'.bc.gz')).read_bytes()))
  result=command('ir-audit-'+arm+'-'+number,['llvm-dis-18',unit,'-o','-'],record_output=False).decode()
  found=re.search(r'^define[^\n]*@__wk_load_test\([^\n]*\{\n(.*?)^}',result,re.M|re.S);assert found,name
  body=re.sub(r', !dbg !\d+','',found.group(1)).strip();assert '@'+name+'(' in body
  callers.append(dict(arm=arm,function=name,actual_entry=body,scope='load-only; not executed'))
  unit.unlink();obj.unlink()
pack(raw/'binary-contracts.json.gz',contracts);pack(raw/'caller-inputs.json.gz',callers)
print('audited',len(callers),'actual callers and',len(contracts),'argument contracts')
