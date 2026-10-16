#!/usr/bin/env python3
"""Stored pointer arrays retain nominal targets and independent access checks."""
import argparse,csv,gzip,json,subprocess
from pathlib import Path
SCHEMA='''struct object {long field;};
struct good {long field;};
typedef struct object *handle;
struct slots {struct object *values[2];};
struct nested_slots {struct slots values[2];};
struct mixed_slots {struct object *values[2];struct object *single;};
struct inline_slots {struct object values[2];};
struct single_slot {struct object *value;};
struct object *flat[2];
struct object *matrix[2][3];
struct slots boxed;
struct nested_slots nested;
const struct object *qualified[2];
struct object *const stable[2]={0};
handle aliases[2];
struct mixed_slots mixed;
'''
BODIES='''long observe(void){return flat[0]!=0||matrix[1][2]!=0||boxed.values[0]!=0||nested.values[0].values[0]!=0||qualified[0]!=0||*(struct object *const volatile *)&stable[0]!=0||aliases[1]!=0||mixed.values[1]!=0;}
long incoming(struct object *p){return p->field;}
long array_compare(struct slots *p){return p->values[0]!=0;}
long array_access(struct slots *p){return p->values[0]->field;}
long array_write(struct slots *p){p->values[0]->field=7;return 0;}
long inline_access(struct inline_slots *p){return p->values[0].field;}
long single_access(struct single_slot *p){return p->value->field;}
long matching_access(struct good *p){return p->field;}
int main(void){return observe();}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['before','after','before_check','check','pahole','out']:p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q
 source=SCHEMA.replace('struct object {long field;};','struct object {long field;long extra;};')
 for case in ['poc','target-name','target-qualifier','array-bound','inline-layout','anonymous-target']:
  d=a.out/case;d.mkdir(exist_ok=True);native=SCHEMA+BODIES;current=source+BODIES
  if case=='target-name':current=current.replace('struct object','struct other')
  if case=='target-qualifier':current=current.replace('const struct object *qualified','struct object *qualified')
  if case=='array-bound':current=current.replace('flat[2]','flat[3]')
  if case=='inline-layout':current+='struct object embedded[2];\nlong embedded_read(void){return embedded[1].field;}\n';native+='struct object embedded[2];\nlong embedded_read(void){return embedded[1].field;}\n'
  if case=='anonymous-target':
   current+='struct {long field;long extra;} *anonymous_slots[2];\nlong anonymous_compare(void){return anonymous_slots[0]!=0;}\n'
   native+='struct {long field;} *anonymous_slots[2];\nlong anonymous_compare(void){return anonymous_slots[0]!=0;}\n'
  (d/'native.c').write_text(native);(d/'source.c').write_text(current)
  run(case+'-native',['clang-18','-O0','-g','-no-pie',d/'native.c','-o',d/'native'])
  run(case+'-btf',[a.pahole,'-J','--btf_features=var,global_var',d/'native'])
  run(case+'-source',['clang-18','-O1','-g','-target','bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc'])
  for arm,tool,check in [('before',a.before,a.before_check),('after',a.after,a.check)]:
   output=d/(arm+'.bc');q=run(case+'-'+arm+'-bind',[tool,d/'source.bc',d/'native',output]);bindings=json.loads(q.stdout);bound={x['symbol']for x in bindings if x['status']=='typed kernel symbol'}
   expected={'flat','matrix','boxed','nested','qualified','stable','aliases','mixed'}if arm=='after'else set()
   if case=='target-name':expected=set()
   if case=='target-qualifier':expected.discard('qualified')
   if case=='array-bound':expected.discard('flat')
   assert bound==expected,(case,arm,bindings,expected)
   names=['observe','incoming','array_compare','array_access','array_write','inline_access','single_access','matching_access','main']+(['embedded_read']if case=='inline-layout'else[])+(['anonymous_compare']if case=='anonymous-target'else[])
   run(case+'-'+arm+'-bodies',['llvm-diff-18',d/'source.bc',output,*names])
   table=d/(arm+'-uses.csv');run(case+'-'+arm+'-uses',[check,d/'source.bc',d/'native',table]);uses=list(csv.DictReader(table.open()));by={x['function']:x for x in uses}
   assert all(x['publication']=='0'and x['writer']=='0'for x in uses)
   assert by['incoming']['object_layout']=='0'and by['incoming']['use_walk']=='0'
   assert by['inline_access']['object_layout']=='0'and by['inline_access']['use_walk']=='0'
   assert by['matching_access']['object_layout']=='1'and by['matching_access']['use_walk']=='1'
   assert by['array_access']['use_walk']=='0'and by['array_write']['use_walk']=='0'
   assert by['single_access']['use_walk']=='0'
   if case!='target-name':assert by['array_compare']['object_layout']==('1'if arm=='after'else'0')
   rows.extend(dict(case=case,arm=arm,**x)for x in uses)
   rows.append(dict(case=case,arm=arm,function='storage',typed_bindings=len(bound),bodies_equal=len(names)))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
