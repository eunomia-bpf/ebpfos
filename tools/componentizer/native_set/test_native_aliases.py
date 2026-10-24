"""Actual source aliases retain a fixed C ABI, without promoting private roots."""
import argparse,csv,gzip,json,subprocess
from pathlib import Path

SOURCE='''static long body(const long *ignored) { return 17; }
extern long entry(const long *) __attribute__((alias("body")));
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['extractor','reader','work','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True);commands=[];rows=[]
 def run(label,argv,expected=0):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);commands.append(dict(label=label,argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));assert (q.returncode==0)==(expected==0),(label,q.stderr);return q.stdout
 src=w/'entry.c';src.write_text(SOURCE);bc=w/'entry.bc';roots=w/'roots';roots.write_text('entry\n')
 run('source',['clang-18','-O2','-g','-emit-llvm','-Xclang','-disable-llvm-passes','-c',src,'-o',bc]);ir=run('disassemble',['opt-18','-passes=sroa,mem2reg,simplifycfg','-S',bc,'-o','-'])
 line=next(line for line in ir.splitlines(True) if line.startswith('@entry ='))
 cases={'public':ir,'public-twin':ir.replace(line,line+line.replace('@entry =','@twin =')),'weak':ir.replace(line,line.replace('dso_local alias','weak alias')),
  'private':ir.replace(line,line.replace('dso_local alias','internal alias')),
  'wrong-type':ir.replace(line,line.replace('i64 (ptr)','i64 (i64)')),
  'fastcc':ir.replace('define internal i64 @body','define internal fastcc i64 @body'),
  'alias-chain':ir.replace(line,line.replace('ptr @body','ptr @other_alias')+line.replace('@entry =','@other_alias ='))}
 assert len(set(cases.values()))==len(cases),'alias mutations must differ'
 for name,text in cases.items():
  source=w/(name+'.ll');source.write_text(text);allowed=name in ['public','public-twin']
  run(name+'-prepare',[a.extractor.resolve(),'prepare',source,roots,'version',w/(name+'.prepared.bc'),w/(name+'.json')],expected=0 if allowed else 1)
  run(name+'-effects',[a.reader.resolve(),'--input',source,'--function','entry','--shared-state','--output',w/(name+'.effects.json')],expected=0 if allowed else 1)
  if allowed:
   effect=json.loads((w/(name+'.effects.json')).read_text());assert effect['complete'] and effect['definitions']['$entry']['effect_free_integer_entry']
   run('optimize',['opt-18','-passes=default<O2>',w/(name+'.prepared.bc'),'-o',w/'optimized.bc'])
   run('extract',[a.extractor.resolve(),'extract',w/'optimized.bc',roots,'version',w/'final.bc',w/'final.json'])
   run('object',['clang-18','-c',w/'final.bc','-o',w/'final.o'])
   main=w/'main.c';main.write_text('long version_0(const long *);int main(void){long x=9;return version_0(&x)!=17;}\n')
   run('link',['clang-18',main,w/'final.o','-o',w/'run']);run('execute',[w/'run'])
  rows.append(dict(case=name,native_prepare_allowed=int(allowed),source_reader_allowed=int(allowed)))
 for path in w.iterdir():
  if path.suffix in ['.c','.ll','.bc','.json']:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 with (out/'results.csv').open('w') as stream:
  writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print(json.dumps(dict(controls=len(rows),host_execution_comparisons=2)))

if __name__=='__main__':main()
