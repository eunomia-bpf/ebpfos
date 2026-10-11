#!/usr/bin/env python3
"""All writers of an embedded BTF pointer field share one nullable fact."""
import argparse,csv,hashlib,json,subprocess
from pathlib import Path

PREFIX='''
struct child { int *pointer; unsigned long marker; };
struct wrapper { unsigned long prefix; struct child child; };
struct copies { struct child items[2]; };
struct cells { int *slots[2]; };
int target;
'''
DIRECT='void direct(struct child *p) { p->pointer=&target; }\n'
EMBEDDED='void embedded(struct wrapper *p) { p->child.pointer=0; }\n'
ARRAY='''void array_nonnull(struct copies *p) { p->items[1].pointer=&target; }
void array_null(struct copies *p) { p->items[0].pointer=0; }
'''
CELLS='''void cells_nonnull(struct cells *p) { p->slots[1]=&target; }
void cells_null(struct cells *p) { p->slots[0]=0; }
'''

def main():
 p=argparse.ArgumentParser();p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);summary=[]
 def run(label,args):
  r=subprocess.run(list(map(str,args)),capture_output=True)
  (a.out/(label+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode()
 def table(path):return list(csv.DictReader(path.open(),delimiter='\t'))
 for name,code in {
  'embedded':DIRECT+EMBEDDED,
  'array':DIRECT+EMBEDDED+ARRAY,
  'initializers':DIRECT+EMBEDDED+ARRAY+CELLS+'''struct wrapper global={0,{&target,3}};
struct copies zeros; struct cells initial_cells={{&target,0}};
''',
  'partial':DIRECT+EMBEDDED+'''void partial(struct wrapper *p) {
((unsigned char *)&p->child.pointer)[1]=7; }
''',
  'nested-arrays':'''struct matrix { int *slots[2][2]; };
void first(struct matrix *p) { p->slots[0][1]=&target; }
void second(struct matrix *p) { p->slots[1][0]=0; }
''',
 }.items():
  b=a.out/name;b.mkdir(exist_ok=True);(b/'source.c').write_text(PREFIX+code)
  run(name+'-btf',['clang-18','-target','bpf','-O1','-g','-c',b/'source.c','-o',b/'reference.o'])
  run(name+'-ir',['clang-18','-O1','-g','-emit-llvm','-c',b/'source.c','-o',b/'source.bc'])
  identity=hashlib.sha256((b/'source.bc').read_bytes()).hexdigest()
  def analyze(label):
   run(name+'-'+label,[a.tool.resolve(),'--input',b/'source.bc','--btf',b/'reference.o',
    '--table',b/(label+'-scalar.tsv'),'--load-table',b/(label+'-load.tsv'),
    '--report',b/(label+'-sites.tsv'),'--pointer-table',b/(label+'-pointers.tsv'),
    '--nullability',b/(label+'-facts.tsv')])
   return table(b/(label+'-facts.tsv')),table(b/(label+'-pointers.tsv'))
  facts,writers=analyze('first');repeated=analyze('repeat')
  assert repeated==(facts,writers) and identity==hashlib.sha256((b/'source.bc').read_bytes()).hexdigest()
  assert all(r['effective_nullable']=='1' and r['candidate_nonnull']=='0' for r in facts),facts
  if name=='nested-arrays':
   assert len(facts)==1 and facts[0]['type']=='matrix' and facts[0]['field']=='slots[]',facts
   assert facts[0]['writes']=='2' and facts[0]['nulls']=='1',facts
  else:
   child=[r for r in facts if r['type']=='child']
   assert len(child)==1 and child[0]['field']=='pointer' and child[0]['offset']=='0',facts
   c=child[0]
   assert c['writes']==('4' if name in ('array','initializers') else '2'),c
   if name=='initializers':
    assert c['initializers']=='3' and c['nulls']=='4' and c['maybe']=='1',c
    cells=[r for r in facts if r['type']=='cells']
    assert len(cells)==1 and cells[0]['field']=='slots[]' and cells[0]['initializers']=='2' and cells[0]['nulls']=='2',facts
   else:
    assert len(facts)==1 and c['nulls']==('2' if name=='array' else '1'),facts
   if name=='partial':assert int(c['unknown_writers'])>0,c
   for w in writers:
    if w['function'].startswith('cells_'):continue
    assert w['field_btf_id']==c['btf_id'] and w['field_offset']=='0' and w['canonical_field']=='pointer',w
   embedded=next(r for r in writers if r['function']=='embedded')
   assert embedded['offset']=='8' and embedded['field']=='child.pointer' and embedded['btf_id']!=embedded['field_btf_id'],embedded
  summary.append(dict(case=name,fields=len(facts),writer_records=len(writers),passed=True))
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2));print('POINTER_FIELD_IDENTITY',len(summary))

if __name__=='__main__':main()
