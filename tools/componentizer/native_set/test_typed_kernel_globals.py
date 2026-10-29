#!/usr/bin/env python3
"""Check real-symbol storage forms without granting pointer trust or stores."""
import argparse,json,os,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--tool',type=Path,required=True)
 p.add_argument('--encoder',type=Path,required=True);p.add_argument('--pahole',type=Path,required=True)
 p.add_argument('--out',type=Path,required=True)
 p.add_argument('--plugin',type=Path)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,expected=0):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True)
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
  commands.append(dict(argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands))
  assert (r.returncode!=0 if expected is None else r.returncode==expected),(label,r.returncode,r.stderr[-2000:])
  return r.stdout
 schema='''typedef unsigned long word;
struct node { word value; struct node *next; };
union choice { word bits; struct node *pointer; };
struct node item={7,&item};
word counter=11,table[4]={1,2,3,4};
struct node *head=&item;
struct node *fixed __attribute__((section(".data..ro_after_init")))=&item;
union choice selected={.pointer=&item};
const word readonly=19;
'''
 bodies='''word scalar(void){return counter;}
word pointer(void){return head->value;}
word array(word i){return table[i&3];}
word overlay(void){return selected.pointer!=0;}
word write(word x){counter=x;return counter;}
word constant(void){return *(volatile const word *)&readonly;}
struct node *identity(void){return &item;}
void publish(struct node *p){head=p;}
'''
 for name,text in [('image',schema+'int main(void){return 0;}\n'),('source',schema.replace('counter=11','counter=999')+bodies)]:
  (a.out/(name+'.c')).write_text(text)
  if name=='image':
   run(name+'-cc',['clang-18','-O0','-g','-fno-pie','-no-pie',
       '-Wl,--unique=.data..ro_after_init',a.out/'image.c','-o',a.out/'image.o'])
  else:run(name+'-cc',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',a.out/(name+'.c'),'-o',a.out/(name+'.bc')])
 run('image-btf',[a.pahole.resolve(),'-J','--btf_features=var,global_var',a.out/'image.o'])
 run('raw-btf',['llvm-objcopy-18','--dump-section=.BTF='+str(a.out/'image.btf'),a.out/'image.o',a.out/'image-copy.o'])
 run('storage-views',[a.encoder.resolve(),a.out/'image.o',a.out/'image.btf','--typed-storage'])
 rows=json.loads(run('bind',[a.tool.resolve(),a.out/'source.bc',a.out/'image.btf',a.out/'bound.bc']))
 bound=[x for x in rows if x['status']=='typed kernel symbol']
 assert len(bound)==6,rows
 assert sum(x['storage_view'] for x in bound)==5,rows
 assert all(x['status'] in ['typed kernel symbol','source initializer only'] for x in rows),rows
 after=run('disassemble',['llvm-dis-18',a.out/'bound.bc','-o','-'])
 for name in ['item','counter','table','head','selected','readonly']:
  line=next(x for x in after.splitlines() if x.startswith('@'+name+' ='))
  assert 'external' in line and 'section ".ksyms"' in line,(name,line)
 assert 'arg:trusted' not in after and 'arg:nonnull' not in after and 'arg:nullable' not in after
 run('source-operations',['llvm-diff-18',a.out/'source.bc',a.out/'bound.bc',
     'scalar','pointer','array','overlay','write','constant','identity','publish'])
 assert json.loads(run('repeat',[a.tool.resolve(),a.out/'bound.bc',a.out/'image.btf',a.out/'repeat.bc']))==[]
 run('repeat-identical',['llvm-diff-18',a.out/'bound.bc',a.out/'repeat.bc'])
 run('strict-native',[a.tool.resolve(),a.out/'source.bc',a.out/'image.btf',a.out/'strict.bc','--require-bound'])
 run('strict-identical',['llvm-diff-18',a.out/'bound.bc',a.out/'strict.bc'])
 if a.plugin:
  run('plugin',['env','EBPFOS_TYPE_BTF='+str((a.out/'image.btf').resolve()),'opt-18',
      '-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-native-kernel-globals,verify',
      a.out/'source.bc','-o',a.out/'plugin.bc'])
  run('plugin-identical',['llvm-diff-18',a.out/'bound.bc',a.out/'plugin.bc'])
  run('legacy-image',['env','EBPFOS_TYPE_BTF='+str((a.out/'image.o').resolve()),'opt-18',
      '-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-native-kernel-globals,verify',
      a.out/'source.bc','-o',a.out/'legacy.bc'])
  run('legacy-identical',['llvm-diff-18',a.out/'source.bc',a.out/'legacy.bc',
      'scalar','pointer','array','overlay','write','constant','identity','publish'])
 negative=[('width',lambda s:s.replace('word counter=999','unsigned counter=999'),'counter'),
           ('member',lambda s:s.replace('word value;','word different;').replace('head->value','head->different'),'item'),
           ('array-bound',lambda s:s.replace('table[4]={1,2,3,4}','table[3]={1,2,3}'),'table')]
 for label,change,symbol in negative:
  (a.out/(label+'.c')).write_text(change(schema.replace('counter=11','counter=999')+bodies))
  run(label+'-cc',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',a.out/(label+'.c'),'-o',a.out/(label+'.bc')])
  rejected=json.loads(run(label+'-bind',[a.tool.resolve(),a.out/(label+'.bc'),a.out/'image.btf',a.out/(label+'-out.bc')]))
  assert next(x for x in rejected if x['symbol']==symbol)['status']!='typed kernel symbol',rejected
 captures=[('fixed','bound',False,True),('head','bound',False,False),
           ('fixed','unbound',False,False),('fixed','bound',True,False)]
 for index,(symbol,state,store,accepted) in enumerate(captures):
  label='capture'+str(index);name='__ebpfos_captured_runtime_ptr_'+symbol
  source=schema[:schema.index('struct node item')]+'''extern struct node item;
struct node *CAP=&item;
word observe(void){return CAP->value;}
'''.replace('CAP',name)
  if store:source+='void update(struct node *p){'+name+'=p;}\n'
  (a.out/(label+'.c')).write_text(source)
  run(label+'-cc',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',a.out/(label+'.c'),'-o',a.out/(label+'.bc')])
  text=run(label+'-dis',['llvm-dis-18',a.out/(label+'.bc'),'-o','-'])
  text='\n'.join(line+', !ebpfos.runtime.capture !90001' if line.startswith('@'+name+' =') else line for line in text.splitlines())
  text+='\n!90001 = !{!"runtime_ptr_'+symbol+'", !"'+state+'"}\n'
  (a.out/(label+'.ll')).write_text(text)
  run(label+'-as',['llvm-as-18',a.out/(label+'.ll'),'-o',a.out/(label+'.bc')])
  result=json.loads(run(label+'-bind',[a.tool.resolve(),a.out/(label+'.bc'),a.out/'image.btf',a.out/(label+'-out.bc')]))
  target=symbol if accepted else name
  bound=next(x for x in result if x['symbol']==target)['status']=='typed kernel symbol'
  assert bound==accepted,result
  run(label+'-strict',[a.tool.resolve(),a.out/(label+'.bc'),a.out/'image.btf',
      a.out/(label+'-strict.bc'),'--require-bound'])
 # Initializer cycles that become unreachable after native binding are source
 # evidence only. Live direct/initializer uses and opaque assembly keep them.
 for label,body,retired in [
     ('dead-cycle','return 3;',True),
     ('live-cycle','return cycle_a.value;',False),
     ('initializer-use','return cycle_root->value;',False),
     ('alias-use','extern struct cycle cycle_alias __attribute__((alias("cycle_a"))); return cycle_alias.value;',False),
     ('opaque-assembly','__asm__ volatile("opaque");return 3;',False)]:
  alias='extern struct cycle cycle_alias __attribute__((alias("cycle_a")));' if label=='alias-use'else ''
  if alias:body=body.replace(alias,'')
  source=('typedef unsigned long word;\nstruct cycle { word value; struct cycle *next; };\nextern struct cycle cycle_b;\nstruct cycle cycle_a={3,&cycle_b},cycle_b={5,&cycle_a};\nstruct cycle *cycle_root=&cycle_a;\n'+alias+'\nword observe(void){BODY}\n').replace('BODY',body)
  (a.out/(label+'.c')).write_text(source)
  run(label+'-cc',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',a.out/(label+'.c'),'-o',a.out/(label+'.bc')])
  result=json.loads(run(label+'-bind',[a.tool.resolve(),a.out/(label+'.bc'),a.out/'image.btf',a.out/(label+'-out.bc')]))
  text=run(label+'-dis',['llvm-dis-18',a.out/(label+'-out.bc'),'-o','-'])
  for symbol in ['cycle_a','cycle_b']:
   line=next(x for x in text.splitlines() if x.startswith('@'+symbol+' ='))
   assert ('available_externally' in line)==retired,(label,line,result)
  run(label+'-strict',[a.tool.resolve(),a.out/(label+'.bc'),a.out/'image.btf',
      a.out/(label+'-strict.bc'),'--require-bound'])
 strict_cases=[('anonymous-string','unsigned long observe(unsigned long i){return "value"[i%5];}',True,True),
     ('named-string','const char named[]="value"; const char *observe(void){return named;}',True,False),
     ('missing-debug','unsigned long missing=7;unsigned long observe(void){return missing;}',False,False)]
 for label,source,debug,accepted in strict_cases:
  (a.out/(label+'.c')).write_text(source)
  run(label+'-cc',['clang-18','-O0','-g'if debug else '-g0','-target','bpf','-emit-llvm','-c',
      a.out/(label+'.c'),'-o',a.out/(label+'.bc')])
  run(label+'-strict',[a.tool.resolve(),a.out/(label+'.bc'),a.out/'image.btf',
      a.out/(label+'-out.bc'),'--require-bound'])
 if a.plugin:
  run('plugin-relocates-native',['env','EBPFOS_TYPE_BTF='+str((a.out/'image.btf').resolve()),'opt-18',
      '-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-native-kernel-globals,verify',
      a.out/'missing-debug.bc','-o',a.out/'missing-debug-relocated.bc'])
  relocated=run('plugin-relocated-ir',['llvm-dis-18',a.out/'missing-debug-relocated.bc','-o','-'])
  assert '@missing = external' in relocated and 'section ".ksyms"' in relocated
 print(json.dumps(dict(source_functions=8,representations=5,negative_layouts=3,
     capture_cases=4,initializer_cases=5,strict_cases=13,plugin_cases=3 if a.plugin else 0,
     source_operations_unchanged=True,repeat_identical=True,trust_tags_added=0)))
