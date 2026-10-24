#!/usr/bin/env python3
"""One opaque-pointer transport ABI family; full CLI and native state oracle."""
import argparse,gzip,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--tool',type=Path,required=True);p.add_argument('--before',type=Path)
 p.add_argument('--out',type=Path,required=True);a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
 def run(label,args,expected=0):
  command=list(map(str,args));r=subprocess.run(command,capture_output=True)
  (o/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=r.returncode,stdout=r.stdout.decode(),stderr=r.stderr.decode())).encode()))
  assert r.returncode==expected,(label,r.stderr.decode());return r.stdout
 schema='struct hidden;struct output {struct hidden *pointer;unsigned long value,guard;};\n'
 body='void root(struct output *o,struct hidden *h){o->pointer=h;}\n'
 (o/'native.c').write_text(schema+body+'int main(void){return 0;}\n')
 run('native',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',o/'native.c','-o',o/'native'])
 run('native-btf',['pahole','-J',o/'native']);(o/'members').write_text('root\n')
 cases=[('store','o->pointer=h;',True),('unused','o->pointer=0;',True),
        ('select','o->pointer=o->value?h:0;',True),('equality','o->value=(h==0);o->pointer=h;',True),
        ('read','o->value=h->value;o->pointer=h;',False),('arithmetic','o->pointer=h+1;',False),
        ('call','consume(h);o->pointer=h;',False),('integer','o->value=(unsigned long)h;',True),
        ('integer-offset','o->value=(unsigned long)h+1;',False),
        ('integer-narrow','o->value=(unsigned int)(unsigned long)h;',False),
        ('integer-read','o->value=*(unsigned long*)(unsigned long)h;',False),
        ('integer-call','consume_bits((unsigned long)h);',False),
        ('integer-copy','o->value=(unsigned long)h;o->pointer=h;',True),
        ('const','o->pointer=(struct hidden*)h;',False),('other','o->pointer=(struct hidden*)h;',False)]
 checks=[]
 for name,code,accepted in cases:
  source=schema+'struct hidden {unsigned long value,guard;};extern void consume(struct hidden*);extern void consume_bits(unsigned long);\nvoid root(struct output *o,struct hidden *h){'+code+'}\n'
  if name=='const':source=source.replace('struct hidden *h)', 'const struct hidden *h)')
  if name=='other':source=source.replace('void root(', 'struct other {unsigned long value,guard;};\nvoid root(').replace('struct hidden *h)', 'struct other *h)')
  (o/(name+'.c')).write_text(source)
  run(name+'-source',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-emit-llvm','-c',o/(name+'.c'),'-o',o/(name+'.bc')])
  before=(o/(name+'.bc')).read_bytes()
  arms=[('after',a.tool,accepted)]
  if a.before:arms.insert(0,('before',a.before,accepted and name not in ['integer','integer-copy']))
  for arm,tool,ok in arms:
   report=o/(name+'-'+arm+'.json');run(name+'-'+arm,[tool.resolve(),o/(name+'.bc'),o/'native',o/'members',report],0 if ok else 6)
   result=json.loads(report.read_bytes());assert result['compatible']==int(ok),result
   checks.append(dict(control=name,arm=arm,compatible=int(ok),status=result['functions'][0]['status']))
  assert (o/(name+'.bc')).read_bytes()==before,'audit changed input IR'
 # Independently compiled original forward-declaration C and complete-type
 # C share one caller. Compare the stored address plus every guard word.
 driver=schema+'''extern void root(struct output*,struct hidden*);
int main(void){unsigned long objects[64][2];
 for(unsigned long i=0;i<4096;i++){struct output o={0,i^0xa5a5,~i};
  struct hidden *p=i%7?(struct hidden*)objects[i%64]:0;root(&o,p);
  if(o.pointer!=p||o.value!=(i^0xa5a5)||o.guard!=~i)return 1;}
 return 0;}
'''
 (o/'driver.c').write_text(driver)
 run('native-object',['clang-18','-O2','-c',o/'native.c','-Dmain=unused_main','-o',o/'native.o'])
 for arm,source in [('native',o/'native.o'),('complete',o/'store.bc')]:
  run(arm+'-link',['clang-18','-static','-O2',source,o/'driver.c','-o',o/(arm+'-family')]);run(arm+'-run',[o/(arm+'-family')])
 # Exercise the exact integer spill with a separately compiled incomplete
 # source declaration. No audit pass rewrites either body.
 integer_driver=driver.replace('if(o.pointer!=p||o.value!=(i^0xa5a5)||o.guard!=~i)',
                               'if(o.pointer||o.value!=(unsigned long)p||o.guard!=~i)')
 (o/'integer-driver.c').write_text(integer_driver)
 (o/'integer-native.c').write_text(schema+'void root(struct output *o,struct hidden *h){o->value=(unsigned long)h;}\n')
 run('integer-native-object',['clang-18','-O1','-c',o/'integer-native.c','-o',o/'integer-native.o'])
 for arm,source in [('integer-native',o/'integer-native.o'),('integer-complete',o/'integer.bc')]:
  run(arm+'-link',['clang-18','-static','-O2',source,o/'integer-driver.c','-o',o/(arm+'-family')]);run(arm+'-run',[o/(arm+'-family')])
 summary=dict(controls=checks,host_pairs=8192,matching_return_and_state=True)
 (o/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()))
 print(f'pointer transport: {len(checks)} CLI controls and8192 independent native state pairs pass')

if __name__=='__main__':main()
