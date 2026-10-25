"""Exercise the actual guard and reject an admitted unbounded merge policy."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table
def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/agent-evolution-memory-current.json').read_text());parent=Path(state['build']);raw=Path(state['raw'])/'resource-control';build=parent/'resource-control';out=HERE/'resource-control'
 assert not raw.exists(),'retain actual resource-control attempts';raw.mkdir();build.mkdir();out.mkdir(exist_ok=True)
 (out/'analysis.md').write_text('# Resource-negative proposal control\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. A deliberately unbounded readonly merge policy iscompiled andoffered through the common framework. A configured-limit VMA workload compares native,original,kept cap64 andunbounded code,then restores native. Preparation inprogress;no execution or rejection claim yet. Image/configuration/verifier limits areunchanged.\n');table(out,'progress',[dict(stage='preparing',KVM_boots=0)])
 def command(label,args):
  args=list(map(str,args));p=subprocess.run(args,cwd=ROOT,capture_output=True);(raw/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr,mtime=0));assert p.returncode==0,p.stderr.decode();return p
 command('policy',['clang-18','-target','bpf','-mcpu=v4','-O2','-g','-fshort-wchar','-I'+str(parent),'-emit-llvm','-c',HERE/'unbounded_policy.c','-o',build/'policy.bc'])
 command('propose',[parent/'propose',parent/'12399.bc',build/'policy.bc',build/'12399.bc'])
 rows=json.loads(gzip.decompress((parent/'manifest.json.gz').read_bytes()));rows[0]['ir_sha256']=hashlib.sha256((build/'12399.bc').read_bytes()).hexdigest();(build/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode(),mtime=0))
 source=Path(state['raw']);args=json.loads(gzip.decompress((source/'prepare-v1-2.json.gz').read_bytes()).split(b'\n',1)[0])['argv']
 for key,value in[('--manifest',build/'manifest.json.gz'),('--units',build),('--work',build/'prepared'),('--out',raw/'prepared')]:args[args.index(key)+1]=str(value)
 command('prepare',args);ready=json.loads((build/'prepared/functions.json').read_text());assert len(ready)==1 and ready[0]['status']=='emitted',ready
 command('client',['clang-18','-static','-O2','-Wall','-Wextra',HERE/'vma_resource.c','-o',build/'resource-client'])
 # Host artifact paths are resolved and staged by runtime.link.catalogs itself.
 original=json.loads((parent/'catalog-v0.json').read_text());good=json.loads((parent/'round2/catalog-v1.json').read_text())
 for row,base in[(original[0],parent),(good[0],parent/'round2')]:
  for k in ['object','fields']:row[k]=str(base/row[k].lstrip('/'))
 for name,catalog in[('original',original),('guarded',good),('unbounded',ready)]: (build/(name+'.json')).write_text(json.dumps(catalog))
 commands=[dict(op='status')]
 for i,name in enumerate(['original','guarded','unbounded']):
  commands.extend([dict(op='link',catalog=str(build/(name+'.json')),functions=['is_mergeable_anon_vma'],require_all=True),dict(op='exec',argv=['/resource-client','/output/resource-'+str(i)+'.csv'],stdout='/output/workload-'+str(i)+'.txt'),dict(op='unlink',functions=['is_mergeable_anon_vma'],require_all=True)])
 commands.extend([dict(op='exec',argv=['/resource-client','/output/resource-3.csv'],stdout='/output/workload-3.txt'),dict(op='status')]);(build/'commands.jsonl').write_text(''.join(json.dumps(c)+'\n'for c in commands))
 plan=dict(image='/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage',files={'function-link':str(parent/'runtime/controller'),'manager.o':str(parent/'runtime/function_entries.bpf.o'),'observer.o':str(parent/'observer.o'),'sample-plan.json':str(parent/'sample-plan.json'),'resource-client':str(build/'resource-client')},controller='function-link',manager='manager.o',sessions=[dict(scope='global',catalog=str(build/'original.json'),commands=str(build/'commands.jsonl'),environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/observer.o')],native='/resource-client /output/native-resource.csv > /output/native.txt',compare=[dict(native='native.txt',compiled='workload-'+str(i)+'.txt')for i in[0,1,3]],memory_mib=2048,timeout_seconds=600)
 (out/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(raw/'resource-control.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 from runtime.link.pipeline import run_plan
 run_plan(['--plan',str(out/'plan.json'),'--work',str(build/'guests'),'--out',str(raw/'pair'),'--guest-jobs','1'])
 print('resource pair completed',flush=True)
if __name__=='__main__':main()
