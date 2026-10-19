#!/usr/bin/env python3
"""C extern scalar types plus real ELF objects; never local-name guesses."""
from pathlib import Path
import argparse,subprocess,json,gzip
CASES=[('byte','unsigned char',1),('half','unsigned short',2),('integer','unsigned int',4),('wide','unsigned long',8),('signed_cell','long',8),('alias','word',8),('qualified','const unsigned long',8),('volatile_cell','volatile unsigned long',8)]
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','after','globals','out']:p.add_argument('--'+n,type=Path,required=True)
 for n in ['view-encoder','relink']:p.add_argument('--'+n,type=Path)
 p.add_argument('--source-tools',type=Path,
                help='Also check automatic configured frontend declarations')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);rows=[];commands=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);commands.append(dict(label=label,argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q
 root=Path(__file__).resolve().parents[3];gen=a.out/'generator';run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',gen])
 modes=['poc','percpu','pointer-source','aggregate-source','source-type-contract','physical-debug','typeof-witness','witness-width','witness-null','retained-definition','local-alias','partial-alias','weak-alias','short','not-object','weak','local','alias-overlap','init-data','tls','missing-sign','missing-qualifier','contract','no-debug','source-definition','runtime-capture','physical-width']
 if a.source_tools:modes+=['frontend-declarations','frontend-unused-declarations']
 for mode in modes:
  d=a.out/mode;d.mkdir(exist_ok=True);assembly='';source='typedef unsigned long word;\n'
  for name,kind,size in CASES:
   section='.init.data'if mode=='init-data'and name=='wide'else'.data..percpu'if mode=='percpu'and name=='wide'else'.tdata'if mode=='tls'and name=='wide'else'.data'
   binding='.weak'if mode=='weak'and name=='wide'else'.local'if mode=='local'and name=='wide'else'.globl'
   typ='@notype'if mode=='not-object'and name=='wide'else'@object';extent=size-1 if mode=='short'and name=='wide'else size
   assembly+=f'.pushsection {section},"'+('awT'if section=='.tdata'else'aw')+'",@progbits\n'+f'.balign 8\n{binding} {name}\n.type {name},{typ}\n{name}:\n.zero {extent}\n.size {name},.-{name}\n.popsection\n'
   source+=(''if mode=='source-definition'else'extern ')+kind+' '+name+';\nunsigned long read_'+name+'(void){return '+('0'if mode=='frontend-unused-declarations'else name)+';}\n'
  if mode=='alias-overlap':assembly+='.globl second\n.type second,@object\n.set second,wide\n.size second,8\n'
  if mode in ['local-alias','partial-alias','weak-alias']:assembly+=('.weak'if mode=='weak-alias'else'.local')+' second\n.type second,@object\n.set second,wide'+('+1'if mode=='partial-alias'else'')+'\n.size second,'+('7'if mode=='partial-alias'else'8')+'\n'
  if mode in ['typeof-witness','witness-width','witness-null']:
   for name,kind,size in CASES:
    pointer='unsigned int'if mode=='witness-width'and name=='wide'else'__typeof__('+name+')'
    value='0'if mode=='witness-null'and name=='wide'else'(void *)&'+name
    source+='__attribute__((used)) '+pointer+' *__ebpfos_data_type_'+name+'='+value+';\n'
  # An unrelated automatic local is deliberately called wide too.
  native='asm('+json.dumps(assembly)+');\nint main(void){volatile unsigned long wide=3;return wide;}\n'
  if mode=='pointer-source':source=source.replace('extern unsigned long wide;','extern unsigned long *wide;').replace('return wide;','return (unsigned long)wide;')
  if mode=='aggregate-source':source=source.replace('extern unsigned long wide;','struct record {unsigned long value;}; extern struct record wide;').replace('return wide;','return wide.value;')
  (d/'native.c').write_text(native);(d/'source.c').write_text(source)
  frontend=[]
  if mode.startswith('frontend-'):
   frontend=['-Xclang','-load','-Xclang',a.source_tools/'source-declarations.so',
             '-Xclang','-add-plugin','-Xclang','ebpfos-source-declarations',
             '-fpass-plugin='+str(a.source_tools/'source-boundaries.so')]
  run(mode+'-native',['clang-18','-O0','-g','-no-pie','-Wl,--unique=.init.data','-Wl,--unique=.data..percpu',d/'native.c','-o',d/'native']);run(mode+'-source',['clang-18','-O0','-g0'if mode=='no-debug'else'-g','-target','bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc',*frontend]);run(mode+'-types',[gen,d/'native',mode,d/'old.btf'])
  if mode in ['source-type-contract','runtime-capture','physical-width','physical-debug','retained-definition','typeof-witness','witness-width','witness-null']:
   text=run(mode+'-text',['llvm-dis-18',d/'source.bc','-o','-']).stdout.decode()
   if mode=='source-type-contract':text='\n'.join(x[:-1]+', annotations: !90001)'if 'DIDerivedType(tag: DW_TAG_typedef, name: "word"'in x else x for x in text.splitlines())+'\n!90001 = !{!90002}\n!90002 = !{!"btf_decl_tag", !"source-contract"}\n'
   elif mode=='runtime-capture':text='\n'.join(x+', !ebpfos.runtime.capture !90001'if x.startswith('@wide =')else x for x in text.splitlines())+'\n!90001 = !{!"runtime_ptr_wide", !"bound"}\n'
   elif mode=='physical-width':text='\n'.join(x.replace('global i64','global i32')if x.startswith('@wide =')else x for x in text.splitlines())+'\n'
   elif mode=='physical-debug':
    import re
    text=re.sub(r'DIBasicType\(name: "[^"]+", size: (8|16|32|64), encoding: DW_ATE_(unsigned|signed|unsigned_char|signed_char)\)',lambda m:'DIBasicType(name: "__ebpfos_llvm_scalar_i'+m[1]+'", size: '+m[1]+', encoding: DW_ATE_unsigned)',text)
   elif mode=='retained-definition':text=text.replace('isDefinition: false','isDefinition: true')
   else:
    import re
    text='\n'.join(re.sub(r', !dbg !\d+','',x)if any(x.startswith('@'+n+' =')for n,k,b in CASES)else x for x in text.splitlines())+'\n'
   (d/'source.ll').write_text(text);run(mode+'-assemble',['llvm-as-18',d/'source.ll','-o',d/'source.bc'])
  for arm,tool in [('before',a.before),('after',a.after)]:
   cmd=[tool,d/'native',d/'old.btf',d/(arm+'.btf'),'--retained-storage']
   if arm=='after':cmd+=['--source-storage='+str(d/'source.bc')]
   added={x.split(b'\t')[0].decode()for x in run(mode+'-'+arm,cmd).stdout.splitlines()};expected={x[0]for x in CASES}if arm=='after'else set()
   if mode in ['no-debug','source-definition','physical-debug']:expected=set()
   if mode in ['percpu','pointer-source','aggregate-source','witness-width','witness-null','partial-alias','weak-alias','short','not-object','weak','local','alias-overlap','init-data','tls','runtime-capture','physical-width']:expected-={'wide'}
   if mode=='missing-sign':expected-={'signed_cell'}
   if mode=='missing-qualifier':expected-={'qualified'}
   if mode=='contract':expected-={'wide','alias','qualified','volatile_cell'}
   if mode=='source-type-contract':expected-={'alias'}
   assert added==expected,(mode,arm,added,expected)
   run(mode+'-'+arm+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/(arm+'.btf')),d/'native',d/(arm+'-image')]);q=run(mode+'-'+arm+'-bindings',[a.globals,d/'source.bc',d/(arm+'-image'),d/(arm+'.bc')]);bound={x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'};expected_bound=set()if mode=='frontend-unused-declarations'else expected-({'qualified'}if mode in ['typeof-witness','witness-width','witness-null']else set());assert bound==expected_bound,(mode,arm,bound,expected_bound);run(mode+'-'+arm+'-bodies',['llvm-diff-18',d/'source.bc',d/(arm+'.bc'),*['read_'+x[0]for x in CASES]])
   again=[tool,d/'native',d/(arm+'.btf'),d/(arm+'-repeat.btf'),'--retained-storage']
   if arm=='after':again+=['--source-storage='+str(d/'source.bc')]
   assert not run(mode+'-'+arm+'-repeat',again).stdout;assert(d/(arm+'.btf')).read_bytes()==(d/(arm+'-repeat.btf')).read_bytes();rows.append(dict(case=mode,arm=arm,bindings=len(bound),bodies_equal=8,kernel_executed=False))
 d=a.out/'poc';fresh=a.out/'fresh.btf'
 run('fresh-native-preparation',[a.after,d/'native',d/'old.btf',fresh,'--fresh-storage','--source-storage='+str(d/'source.bc')]);run('fresh-image',['llvm-objcopy-18','--add-section=.BTF='+str(fresh),d/'native',a.out/'fresh-image']);q=run('fresh-bind',[a.globals,d/'source.bc',a.out/'fresh-image',a.out/'fresh.bc']);assert {x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'}=={x[0]for x in CASES};run('fresh-bodies',['llvm-diff-18',d/'source.bc',a.out/'fresh.bc',*['read_'+x[0]for x in CASES]]);rows.append(dict(case='fresh-native-preparation',arm='after',bindings=8,bodies_equal=8,kernel_executed=False))
 if a.view_encoder or a.relink:
  assert a.view_encoder and a.relink
  import importlib.util
  spec=importlib.util.spec_from_file_location('relink',a.relink);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  d=a.out/'poc';wrapper=a.out/'configured-pahole.py';wrapper.write_text(module.storage_encoder_wrapper(a.view_encoder.resolve(),btf_source=(d/'old.btf').resolve(),storage_completer=a.after.resolve(),storage_source=(d/'source.bc').resolve()))
  target=a.out/'wrapped.btf';run('wrapped-native-preparation',['python3',wrapper,'--btf_encode_detached='+str(target),d/'native']);assert target.read_bytes()==(d/'after.btf').read_bytes();rows.append(dict(case='native-wrapper',arm='after',bindings=8,kernel_executed=False))
  try:module.storage_encoder_wrapper(a.view_encoder.resolve(),btf_source=(d/'old.btf').resolve(),storage_source=(d/'source.bc').resolve())
  except ValueError:pass
  else:raise AssertionError('source declarations silently ignored without completer')
  rows.append(dict(case='wrapper-missing-completer',arm='after',bindings=0,kernel_executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
