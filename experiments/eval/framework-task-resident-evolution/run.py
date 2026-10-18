"""Exercise resident-candidate refusals, then the common four-arm measurement."""
from pathlib import Path
import gzip,json,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.pipeline import guest
from runtime.measure import run_plan
state=json.loads((ROOT/'.build/wk-whole-kernel/framework-task-resident-evolution-current.json').read_text());raw=Path(state['raw']);build=Path(state['build'])
plan=json.loads((HERE/'session.json').read_text());name='__x64_sys_dup3'
commands=[
 dict(op='link',functions=[name],catalog='/catalog-v0.json'),
 dict(op='link',functions=[name],catalog='/catalog-v1.json'),
 dict(op='link',functions=[name],candidates={name:0}),
 dict(op='link',functions=[name],candidates={name:-1}),
 dict(op='link',functions=[name],candidates={name:999999}),
 dict(op='link',functions=[name],candidates='bad-shape'),
 dict(op='link',functions=[name],candidates={}),
 dict(op='link',functions=[name],catalog='/catalog-v1.json',candidates={name:1}),
 dict(op='link',functions=['__x64_sys_mmap'],candidates={'__x64_sys_mmap':0}),
 dict(op='unlink',functions=[name]),
 dict(op='link',functions=[name],candidates={name:1}),
 dict(op='rollback'),dict(op='rollback'),dict(op='unlink',functions=[name]),dict(op='status')]
command_file=build/'selection-commands.jsonl';command_file.write_text(''.join(json.dumps(r)+'\n'for r in commands))
files={n:Path(p)for n,p in plan['files'].items()};files['selection-commands.jsonl']=command_file
start=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
guest(build/'control-guests',raw/'selection-controls',Path(plan['image']),files,
 '/bin/busybox --install -s /bin\nmkdir -p /tmp /output/selection\n/function-link /catalog-v0.json /manager.o commands /selection-commands.jsonl /output/selection task > /output/replies.jsonl 2> /output/client.log\necho $? > /output/controller.rc\n','controls',memory_mib=2048,timeout_seconds=120,retire_staging=True)
boot=raw/'selection-controls/controls'
assert gzip.decompress((boot/'controller.rc.gz').read_bytes()).strip()==b'0'
replies=[json.loads(line)for line in gzip.decompress((boot/'replies.jsonl.gz').read_bytes()).decode().splitlines()]
assert len(replies)==len(commands)
expected=[0,1,0,0,0,0,0,0,0,None,1,None,0,None,None]
for i,(command,reply,index)in enumerate(zip(commands,replies,expected)):
 assert reply['op']==command['op']and not reply['recovery_pending'],i
 assert reply['bindings']==([dict(function=name,candidate=index)]if index is not None else[]),(i,reply)
 if i in [5,7]:assert reply['errno']==-22,(i,reply)
 elif i in [3,4,6,8]:assert reply['errno']==0 and reply['partial']and reply['functions'][0]['errno']==-22,(i,reply)
 else:assert reply['errno']==0 and not reply['partial'],(i,reply)
print('selection controls passed',flush=True)
run_plan(plan,HERE,build,raw)
elapsed=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-start
(raw/'observed-round.json.gz').write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=elapsed,clock='CLOCK_MONOTONIC_RAW',scope='actual five-guest invocation/export interval; control and counted transport included; guest decision charges its own interval plus setup only')).encode(),mtime=0))
state['phase']='five KVM boots complete; extraction pending';(ROOT/'.build/wk-whole-kernel/framework-task-resident-evolution-current.json').write_text(json.dumps(state))
