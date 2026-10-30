from tests.compiler.ir import scalar_subspans
#!/usr/bin/env python3
"""Complete fresh function-static storage before resolving native BTF IDs."""
import argparse,csv,gzip,importlib.util,json,re,subprocess
from pathlib import Path

SOURCE='''struct cell {int value;};
int signed_cell(int x){static int value=7;value+=x;return value;}
int byte_cell(int x){static unsigned char value=3;value=x;return value;}
int array_cell(int x){static int value[2]={5,11};value[1]=x;return value[0]+value[1];}
int record_cell(int x){static struct cell value={13};value.value=x;return value.value;}
int const_cell(int x){static const int value=17;return *(volatile const int *)&value+x;}
int bool_cell(int x){static _Bool value;value=x;return value;}
int main(void){return signed_cell(1)+byte_cell(2)+array_cell(3)+record_cell(4)+const_cell(5)+bool_cell(6);}
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['encoder','prepare','globals','fields','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd,allow=False):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr))
  if not allow:q.check_returncode()
  return q
 spec=importlib.util.spec_from_file_location('relink',Path(__file__).with_name('relink_registered_image.py'));relink=importlib.util.module_from_spec(spec);spec.loader.exec_module(relink)
 generator=a.out/'vocabulary';root=Path(__file__).resolve().parents[3]
 run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',generator])
 for case in ['poc','no-debug','alias','init','sign','type-contract','field-contract','duplicate-records']:
  folder=a.out/case;folder.mkdir(exist_ok=True);source=SOURCE
  if case=='alias':source+='asm(".local another\\n.type another,@object\\n.set another,signed_cell.value\\n.size another,4");\n'
  if case=='init':source=source.replace('static int value=7','static int value __attribute__((section(".init.data")))=7')
  file=folder/'source.c';file.write_text(source)
  run(case+'-native',['clang-18','-O0',*(['-g','-gdwarf-5']if case!='no-debug'else[]),'-no-pie',file,'-o',folder/'native'])
  run(case+'-types',[generator,folder/'native',case,folder/'vocabulary.btf'])
  # The fixture models the missing static VARs in the fresh emitter. Real
  # C-generated ELF/DWARF and the product tools supply every description.
  pahole=folder/'pahole';pahole.write_text('#!/usr/bin/env python3\nfrom pathlib import Path\nimport sys\ntarget=next(x.split("=",1)[1]for x in sys.argv if x.startswith("--btf_encode_detached="))\nPath(target).write_bytes(Path('+repr(str((folder/'vocabulary.btf').resolve()))+').read_bytes())\n');pahole.chmod(0o755)
  run(case+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',file,'-o',folder/'source.bc'])
  expected={'poc':6,'no-debug':0,'alias':5,'init':5,'sign':2,'type-contract':2,'field-contract':5,'duplicate-records':6}[case]
  for arm in ['before','after']:
   wrapper=folder/(arm+'.py');target=folder/(arm+'.btf');wrapper.write_text(relink.storage_encoder_wrapper(a.prepare.resolve(),pahole=pahole.resolve(),storage_completer=a.encoder.resolve()if arm=='after'else None))
   run(case+'-'+arm+'-wrapper',['python3','-P',wrapper,'--btf_encode_detached='+str(target),folder/'native'])
   run(case+'-'+arm+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(target),folder/'native',folder/(arm+'-image')])
   q=run(case+'-'+arm+'-bind',[a.globals.resolve(),folder/'source.bc',folder/(arm+'-image'),folder/(arm+'.bc')]);bindings=json.loads(q.stdout);bound=[x for x in bindings if x['status']=='typed kernel symbol'];wanted=expected if arm=='after'else 0
   assert len(bound)==wanted,(case,arm,bindings,wanted)
   run(case+'-'+arm+'-bodies',['llvm-diff-18',folder/'source.bc',folder/(arm+'.bc'),*[name+'_cell'for name in ['signed','byte','array','record','const','bool']],'main'])
   if case=='poc':
    table=folder/(arm+'-writes.tsv')
    run(arm+'-writes',[a.fields.resolve(),'--input',folder/(arm+'.bc'),'--btf',folder/(arm+'-image'),'--table',folder/(arm+'-facts.tsv'),'--report',folder/(arm+'-sites.tsv'),'--load-table',table])
    declarations=list(csv.DictReader(table.open(),delimiter='\t'))
    # Missing native descriptions now produce untyped external references,
    # which must not inherit field permissions from a source initializer.
    expected_writers={'signed_cell','byte_cell','array_cell','record_cell','bool_cell'}if arm=='after'else set()
    assert {x['function']for x in declarations}==expected_writers,(arm,declarations)
    expected_locations=set()
    if arm=='after':expected_locations={('record_cell',0,4),('signed_cell',0,4),('byte_cell',0,1),('array_cell',4,4),('bool_cell',0,1)}
    expected_locations={(name,at,width) for name,start,size in expected_locations for at,width in scalar_subspans({(start,size)})}
    assert {(x['function'],int(x['offset']),int(x['size']))for x in declarations}==expected_locations
    if arm=='after':
     run('native-write-roots',[generator,folder/(arm+'-image'),'--writers',folder/'native-write-roots.csv'])
     roots={x['symbol']:x['btf_id']for x in csv.DictReader((folder/'native-write-roots.csv').open())}
     assert all(x['btf_id']==roots[x['function']+'.value']for x in declarations),declarations
    (a.out/(arm+'-writer-checks.json')).write_text(json.dumps(dict(arm=arm,source_sites=5,load_declarations=len(declarations),executed=False))+'\n')
   rows.append(dict(case=case,arm=arm,typed_bindings=len(bound),bodies_equal=7,executed=False))
   if arm=='after':
    run(case+'-repeat',[a.encoder.resolve(),folder/'native',target,folder/'repeat.btf','--fresh-storage']);assert target.read_bytes()==(folder/'repeat.btf').read_bytes(),case
  if case=='poc':
   fail=folder/'failed-completer';fail.write_text('#!/usr/bin/env python3\nfrom pathlib import Path\nimport sys\nPath(sys.argv[3]).write_bytes(b"partial")\nraise SystemExit(23)\n');fail.chmod(0o755)
   wrapper=folder/'failure.py';wrapper.write_text(relink.storage_encoder_wrapper(a.prepare.resolve(),pahole=pahole.resolve(),storage_completer=fail.resolve()));target=folder/'failure.btf'
   q=run('failure-prefix',['python3','-P',wrapper,'--btf_encode_detached='+str(target),folder/'native'],True);assert q.returncode==23 and target.read_bytes()==(folder/'before.btf').read_bytes()
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
