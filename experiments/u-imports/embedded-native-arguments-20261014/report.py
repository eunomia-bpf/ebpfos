"""Extract the complete paired group and separately executed representative."""
from pathlib import Path
import csv,gzip,json,re
ROOT=Path('/workspaces/repository');R=ROOT/'results/u-embedded-native-arguments-20261014';OUT=Path(__file__).resolve().parent
objects=json.load(gzip.open(R/'objects.json.gz','rt'));assert len(objects)==26
records=[]
def add(**x):records.append(x)
for x in objects:
 for arm in ['before','after']:
  receipt='scope-'+str(x['id'])+'-'+arm;v=json.load(gzip.open(R/(receipt+'.json.gz'),'rt'));log=gzip.open(R/(receipt+'.verifier.gz'),'rt').read()
  add(kind='group',function=x['function'],id=x['id'],arm=arm,rc=v['rc'],changed=x['changed'],authority_equal=x['authority_equal'],instructions=v['load_instructions'],detail='; '.join(log.strip().splitlines()[-4:]),receipt='results/u-embedded-native-arguments-20261014/'+receipt+'.json.gz')
assert all(x['rc']!=0 for x in records)
assert sum(x['changed']for x in objects)==1 and all(x['authority_equal']for x in objects)
assert next(x for x in objects if x['changed'])['function']=='free_fs_struct'
left=[re.search(r'RESULT,[^\r\n]+',x).group()for x in gzip.open(R/'fixture-native-records.gz','rt')if 'RESULT,'in x]
right=[x.strip()for x in gzip.open(R/'fixture-after-records.gz','rt')if x.startswith('RESULT,')]
assert len(left)==len(right)==2048 and left==right
assert gzip.open(R/'fixture-after-rc.gz','rt').read().strip()=='0'
assert gzip.open(R/'fixture-native-rc.gz','rt').read().strip()=='0'
v=json.load(gzip.open(R/'fixture-before-before.json.gz','rt'));assert v['rc']!=0
log=gzip.open(R/'fixture-after-execute.verifier.gz','rt').read();assert 'safe for any args that match' in log
add(kind='fixture',function='embedded_read',id='',arm='before',rc=v['rc'],instructions=v['load_instructions'],detail='typed current task cannot erase write authority into old fixed-memory contract; callee unchecked; never executed',receipt='results/u-embedded-native-arguments-20261014/fixture-before-before.json.gz')
after=json.load(gzip.open(R/'fixture-load-after-after.json.gz','rt'));assert after['rc']==0
add(kind='fixture',function='embedded_read',id='',arm='after',rc=0,instructions=after['load_instructions'],detail='global trusted task contract; '+next(x for x in reversed(log.splitlines())if x.startswith('processed ')),receipt='results/u-embedded-native-arguments-20261014/fixture-after-execute.verifier.gz')
for line in right:add(kind='differential',function='embedded_read',id='',arm='after/native',rc=0,detail=line,receipt='results/u-embedded-native-arguments-20261014/fixture-after-records.gz')
add(kind='host',function='forwarded_trusted_arguments',arm='after',rc=0,detail='38 controls;17 trusted; qualified image variants retained separately; positive executable bodies unchanged',receipt='results/u-embedded-native-arguments-20261014/controls-final.tar.gz')
fields=['kind','function','id','arm','rc','changed','authority_equal','instructions','detail','receipt']
with(OUT/'data.csv').open('w',newline='')as f:w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(records)
assert(OUT/'data.csv').stat().st_size<1000000
print(json.dumps(dict(group=26,newly_admitted=0,changed=1,controls=38,differential=2048)))
