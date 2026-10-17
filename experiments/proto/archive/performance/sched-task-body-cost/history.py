#!/usr/bin/env python3
"""Compare current scalar body bytecode with the earlier measured compiler forms."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,shlex,subprocess,zipfile
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--latest',action='store_true');a=p.parse_args();out=a.out;w=out/'work';raw=out/('historical-code-current' if a.latest else 'historical-code');raw.mkdir(exist_ok=True)
 spec=importlib.util.spec_from_file_location('report',HERE/'report.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
 def command(label,args):
  args=list(map(str,args));p=subprocess.run(args,capture_output=True);(raw/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout
 flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('build',['clang++-18',*flags,'-O2','-std=c++17',HERE / '../sched-body-cost/shape.cpp','-o',w/'history-shape'])
 selected=[x for x in csv.DictReader((HERE / '../sched-body-cost/coverage.csv').open()) if x['status']=='measured'];result=[]
 names={r['function'] for r in json.loads(gzip.decompress((out/('latest-manifest.json.gz' if a.latest else 'manifest.json.gz')).read_bytes()))};selected=[r for r in selected if r['function'] in names]
 for row in selected:
  uid=row['id'];stem=w/('historical-'+uid);command(uid+'-shape',[w/'history-shape',w/('units-current' if a.latest else 'units')/(uid+'.bc'),row['function'],'bpf','base',str(stem)+'.bc','body']);command(uid+'-opt',['opt-18','-passes=globaldce,verify',str(stem)+'.bc','-o',str(stem)+'-final.bc']);command(uid+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',str(stem)+'-final.bc','-o',str(stem)+'.o']);(raw/(uid+'.o.gz')).write_bytes(gzip.compress(Path(str(stem)+'.o').read_bytes()));old=r.elf_section(ROOT/'results/proto-sched-body-cost-20261015-01'/(uid+'-base.o.gz'),'.text');new=r.elf_section(Path(str(stem)+'.o'),'.text');result.append(dict(id=uid,function=row['function'],same_normalized_bpf_body=int(old==new),old_bytes=len(old),new_bytes=len(new)))
 with (HERE/'historical-code.csv').open('w') as f:writer=csv.DictWriter(f,fieldnames=list(result[0]),lineterminator='\n');writer.writeheader();writer.writerows(result)
 with zipfile.ZipFile(ROOT/'results/wk-sched-compiler-refresh-20261015T074803Z/sched/admitted-sources.zip') as archive:old_source={r['function']:r for r in json.loads(archive.read('manifest.json'))}
 new_source={r['function']:r for r in json.loads(gzip.decompress((out/('latest-manifest.json.gz' if a.latest else 'manifest.json.gz')).read_bytes()))};sources=[]
 for row in csv.DictReader((HERE / '../sched-body-cost/coverage.csv').open()):
  if row['status']!='measured':continue
  name=row['function'];previous=old_source[name].get('ir_sha256',old_source[name].get('sha256',''));current=new_source.get(name,{}).get('ir_sha256','');assert previous;sources.append(dict(function=name,old_source_sha256=previous,current_source_sha256=current,identical=int(previous==current),current_admitted=int(name in new_source)))
 with (HERE/'historical-source.csv').open('w') as f:writer=csv.DictWriter(f,fieldnames=list(sources[0]),lineterminator='\n');writer.writeheader();writer.writerows(sources)
 print('Current normalized BPF bodies identical:',sum(r['same_normalized_bpf_body'] for r in result),'/',len(result),flush=True)
if __name__=='__main__':main()
