"""Adapt the retained userspace harness's registration interface, then compile it."""
import argparse,hashlib,importlib,json,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT));HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--baseline',choices=['ebpfos','overlay'],default='ebpfos');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
commit='623fcce634'
def old(path):return subprocess.check_output(['git','show',commit+':'+path],cwd=ROOT)
s=old('experiments/agent_workspace/namei_ext_agent_workspace.c').decode()
s=s.replace('#include <bpf/bpf.h>','').replace('#include <bpf/libbpf.h>','')
s=s.replace('#include "../agent_workspace_rq3/semantic_oracles.h"','#include "semantic_oracles.h"\n#include "trace-api.h"')
scan=importlib.import_module('experiments.usecases.component-composition.alternate').scan
adapter=(HERE/'trace-adapter.c').read_text();replacements=[]
if a.baseline=='overlay':
 _,b,e=next(x for x in scan(adapter)if x[0]=='expect_policy_counter')
 counter=r'''static int expect_policy_counter(FILE *out,struct attached_policy *policy,const char *name,__u32 key,bool require_nonzero)
{
 (void)policy;(void)key;(void)require_nonzero;
 fprintf(out,"{\"event\":\"agent-workspace-policy-counter\",\"counter\":\"%s\",\"value\":null,\"pass\":null,\"status\":\"not_applicable\",\"detail\":\"namespace/overlay has no BPF policy counter\"}\n",name);
 return 0;
}'''
 adapter=adapter[:b]+counter+adapter[e:]
 adapter=adapter.replace('component-owned target path registration','namespace/overlay target selection').replace('component target pin released','overlay target unmounted').replace('component parent path scope configured','overlay logical mount scope configured')
for name,b,e in scan(adapter):
 matches=[x for x in scan(s)if x[0]==name]
 if len(matches)!=1:raise ValueError((name,len(matches)))
 _,start,end=matches[0];replacements.append((start,end,adapter[b:e]))
for start,end,value in sorted(replacements,reverse=True):s=s[:start]+value+s[end:]
(a.out/'trace.c').write_text(s)
(a.out/'semantic_oracles.h').write_bytes(old('experiments/agent_workspace_rq3/semantic_oracles.h'))
(a.out/'agentfs_lifecycle_trace.txt').write_bytes(old('experiments/agent_workspace/agentfs_lifecycle_trace.txt'))
shutil.copy2(HERE/('overlay-api.h' if a.baseline=='overlay' else 'trace-api.h'),a.out/'trace-api.h')
metrics=['LIFECYCLE','STAT','OPEN','ACCESS','READDIR','EXEC'];cmd=['cc','-O2','-o',str(a.out/'trace'),str(a.out/'trace.c'),*['-DAGENT_WORKSPACE_RQ2_'+x+'_SAMPLES=1000'for x in metrics]]
(a.out/'compile.json').write_text(json.dumps(dict(argv=cmd,source_commit=commit,baseline=a.baseline,policy_counters='not_applicable' if a.baseline=='overlay' else 'retained seven counters',replaced_functions=[x[0]for x in scan(adapter)],sample_counts={x.lower():1000 for x in metrics},workload_oracles_unchanged=True),indent=2)+'\n')
subprocess.run(cmd,check=True)
print(json.dumps(dict(binary=str(a.out/'trace'),sha256=hashlib.sha256((a.out/'trace').read_bytes()).hexdigest())))
