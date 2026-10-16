#!/usr/bin/env python3
"""Complete retained storage from the current machine ELF without renumbering."""
import argparse,csv,gzip,importlib.util,json,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_abi_frame_types import btf_types
from test_fresh_storage import SOURCE

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['encoder','views','globals','fields','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd,expected=0):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));assert q.returncode==expected,(label,q.returncode,q.stderr.decode());return q
 spec=importlib.util.spec_from_file_location('relink',Path(__file__).with_name('relink_registered_image.py'));relink=importlib.util.module_from_spec(spec);spec.loader.exec_module(relink)
 root=Path(__file__).resolve().parents[3];gen=a.out/'vocabulary'
 run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',gen])
 source=SOURCE.replace('int main(void)', 'struct cell retained_anchor={23};\nint retained_entry(int x){return x+1;}\nint main(void)').replace('return signed_cell(1)', 'return retained_anchor.value+retained_entry(1)+signed_cell(1)')
 for case in ['poc','alias','init','no-debug','anchor-size','anchor-missing','anchor-section']:
  d=a.out/case;d.mkdir(exist_ok=True);case_source=source.replace('struct cell retained_anchor={23}', 'struct cell retained_anchor __attribute__((section(".retained.test")))={23}')if case=='anchor-section'else source;(d/'old.c').write_text(case_source)
  run(case+'-old',['clang-18','-O0','-g','-gdwarf-5','-no-pie',d/'old.c','-o',d/'old-elf'])
  run(case+'-vocabulary',[gen,d/'old-elf',d/'old.btf'])
  current='unsigned char preceding_storage[37] __attribute__((section(".data")))={1};\n'+case_source
  if case=='alias':current+='asm(".local another\\n.type another,@object\\n.set another,signed_cell.value\\n.size another,4");\n'
  if case=='init':current=current.replace('static int value=7','static int value __attribute__((section(".init.data")))=7')
  if case=='anchor-size':current=current.replace('struct cell retained_anchor={23}','struct cell retained_anchor[2]={{23},{31}}').replace('retained_anchor.value','retained_anchor[0].value')
  if case=='anchor-missing':current=current.replace('struct cell retained_anchor={23};','').replace('retained_anchor.value+','')
  if case=='anchor-section':current=current.replace('.retained.test','.retained.other')
  (d/'current.c').write_text(current)
  run(case+'-machine',['clang-18','-O0',*(['-g','-gdwarf-5']if case!='no-debug'else[]),'-no-pie',d/'current.c','-o',d/'machine'])
  run(case+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',d/'old.c','-o',d/'source.bc'])
  valid=case not in ['anchor-size','anchor-missing','anchor-section']
  for arm in ['before','after']:
   wrapper=d/(arm+'.py');target=d/(arm+'.btf')
   wrapper.write_text(relink.storage_encoder_wrapper(a.views.resolve(),btf_source=(d/'old.btf').resolve(),pahole=d/'absent-pahole',storage_completer=a.encoder.resolve()if arm=='after'else None))
   run(case+'-'+arm,['python3','-P',wrapper,'--btf_encode_detached='+str(target),d/'machine'],expected=7 if arm=='after'and not valid else 0)
   if arm=='after'and not valid:
    assert target.read_bytes()==(d/'before.btf').read_bytes();rows.append(dict(case=case,arm=arm,completion_rc=7,published_partial=False));continue
   run(case+'-'+arm+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(target),d/'machine',d/(arm+'-image')])
   q=run(case+'-'+arm+'-bind',[a.globals,d/'source.bc',d/(arm+'-image'),d/(arm+'.bc')]);bound={x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'}
   wanted={'retained_anchor'}
   if arm=='after':
    wanted|={name+'.value'for name in ['signed_cell','byte_cell','array_cell','record_cell','const_cell','bool_cell']}
    if case in ['alias','init']:wanted.remove('signed_cell.value')
    if case=='no-debug':wanted={'retained_anchor'}
   assert bound==wanted,(case,arm,bound,wanted)
   run(case+'-'+arm+'-bodies',['llvm-diff-18',d/'source.bc',d/(arm+'.bc'),*[x+'_cell'for x in ['signed','byte','array','record','const','bool']],'retained_entry','main'])
   native=btf_types(d/(arm+'-image'))
   if arm=='before':before=native
   else:
    for id,typ in before.items():
     if typ['kind']!=15:assert native[id]==typ,(case,id,typ,native[id])
    run(case+'-current-location',[gen,d/'machine',d/'current.btf'])
    run(case+'-current-location-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/'current.btf'),d/'machine',d/'current-image'])
    expected_types=btf_types(d/'current-image');old_types=btf_types(d/'before-image')
    def location(types):
     var=next(i for i,t in types.items()if t['kind']==14 and t['name']=='retained_anchor')
     return next((t['name'],offset,size)for t in types.values()if t['kind']==15 for ident,offset,size in struct.iter_unpack('<III',t['payload'])if ident==var)
    assert location(native)==location(expected_types)
    assert location(native)!=location(old_types),(case,location(native),location(old_types))
    repeat=d/'repeat.btf' ;run(case+'-repeat',[a.encoder,d/'machine',target,repeat,'--retained-storage']);assert repeat.read_bytes()==target.read_bytes()
   rows.append(dict(case=case,arm=arm,completion_rc=0,typed_bindings=len(bound),bodies_equal=8,original_non_allocation_types_preserved=True))
  if valid and case=='poc':
   for arm in ['before','after']:
    table=d/(arm+'-writes.tsv');run(arm+'-writers',[a.fields,'--input',d/(arm+'.bc'),'--btf',d/(arm+'-image'),'--table',d/(arm+'-facts.tsv'),'--report',d/(arm+'-sites.tsv'),'--load-table',table]);declarations=list(csv.DictReader(table.open(),delimiter='\t'));expected={'record_cell'}if arm=='before'else {'signed_cell','byte_cell','array_cell','record_cell','bool_cell'};assert {x['function']for x in declarations}==expected
   fail=d/'failed-completer';fail.write_text('#!/usr/bin/python3\nfrom pathlib import Path\nimport sys\nPath(sys.argv[3]).write_bytes(b"partial")\nraise SystemExit(23)\n');fail.chmod(0o755);wrapper=d/'failure.py';target=d/'failure.btf';wrapper.write_text(relink.storage_encoder_wrapper(a.views.resolve(),btf_source=(d/'old.btf').resolve(),storage_completer=fail.resolve()));run('partial-completion',['python3','-P',wrapper,'--btf_encode_detached='+str(target),d/'machine'],23);assert target.read_bytes()==(d/'before.btf').read_bytes()
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
