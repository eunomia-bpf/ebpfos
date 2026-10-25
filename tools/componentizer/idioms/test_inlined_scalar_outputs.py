#!/usr/bin/env python3
"""Host diagnostics for complete source output views in integer register adapters."""
import argparse,json,os,re,subprocess,sys,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections

def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,argv,env=None):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True,env=env);(a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(label=label,argv=argv,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
 source='typedef unsigned long word; enum number { A=1,B=2 }; word *saved; extern void unknown(word *);\n'
 cases={
 'word8':('unsigned char *p','*p=n;','(unsigned char *)address'),
 'word16':('unsigned short *p','*p=n;','(unsigned short *)address'),
 'word32':('unsigned *p','*p=n;','(unsigned *)address'),
 'word64':('word *p','*p=n;','(word *)address'),
 'enumerated':('enum number *p','*p=n;','(enum number *)address'),
 'volatile_output':('volatile word *p','*p=n;','(volatile word *)address'),
 'atomic_output':('word *p','__atomic_fetch_xor(p,n,__ATOMIC_RELAXED);','(word *)address'),
 'conditional_output':('word *p','if(n)*p=n;','(word *)address'),
 'nullable':('word *p','if(p)*p=n;','(word *)address'),
 'const_output':('const word *p','*(word *)p=n;','(const word *)address'),
 'floating':('double *p','*(word *)p=n;','(double *)address'),
 'opaque':('void *p','*(word *)p=n;','(void *)address'),
 'overrun':('word *p','p[1]=n;','(word *)address'),
 'unknown_output':('word *p','unknown(p);','(word *)address'),
 'escape':('word *p','saved=p;*p=n;','(word *)address'),
 'pointer_output':('word **p','*p=(word *)n;','(word **)address'),
 'tagged':('word *p __attribute__((btf_decl_tag("owned")))','*p=n;','(word *)address'),
 }
 for name,(parameter,body,cast) in cases.items():
  source+=f'static __attribute__((always_inline)) inline void inner_{name}({parameter},word n){{{body}}}\nword {name}(word address,word n){{inner_{name}({cast},n);return n+3;}}\n'
 source+='word local_cast(word address,word n){word *p=(word *)address;*p=n;return n;}\n'
 source+='word integer_observation(word address,word n){inner_word64((word *)address,n);return address;}\n'
 source+='word shifted(word address,word n){inner_word64((word *)(address+8),n);return n;}\n'
 source+='word raw_guard(word address,word n){if(address)inner_word64((word *)address,n);return n;}\n'
 source+='word conflicting(word address,word n){inner_word32((unsigned *)address,n);inner_word64((word *)address,n);return n;}\n'
 (a.out/'source.c').write_text(source)
 run('source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-fvisibility=hidden','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 run('source-object',['llc-18','-mcpu=v3','-filetype=obj',a.out/'source.bc','-o',a.out/'source.o'])
 env={**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'source.o').resolve())}
 for name,plugin in [('baseline',a.baseline),('candidate',a.plugin)]:
  run(name,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-call-types,verify',a.out/'source.bc','-o',a.out/(name+'.bc')],env)
  run(name+'-object',['llc-18','-mcpu=v3','-filetype=obj',a.out/(name+'.bc'),'-o',a.out/(name+'.o')])
  run(name+'-instructions',['llvm-diff-18',a.out/'source.bc',a.out/(name+'.bc')])
 run('repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-call-types,verify',a.out/'candidate.bc','-o',a.out/'twice.bc'],env)
 text=run('candidate-ir',['llvm-dis-18',a.out/'candidate.bc','-o','-']);twice=run('twice-ir',['llvm-dis-18',a.out/'twice.bc','-o','-']);assert text.splitlines()[1:]==twice.splitlines()[1:]
 accepted={'word8','word16','word32','word64','enumerated','volatile_output','atomic_output','conditional_output'}
 found=set(re.findall(r'INLINED_SCALAR_OUTPUT (\w+) arguments=1',(a.out/'candidate.log').read_text()));assert found==accepted,(found,accepted)
 assert not re.search(r'^define .*\bnonnull\b',text,re.M)
 before=sections((a.out/'baseline.o').read_bytes())[1];after=sections((a.out/'candidate.o').read_bytes())[1];assert {k:v[1] for k,v in before.items() if v[0][2]&4}=={k:v[1] for k,v in after.items() if v[0][2]&4}
 types=btf_types(a.out/'candidate.o');tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17};functions={t['name']:i for i,t in types.items() if t['kind']==12}
 for name in accepted:
  f=functions[name];assert (f,'arg:nonnull',0) in tags
  proto=types[types[f]['target']];parameter=struct.unpack_from('<II',proto['payload'])[1];assert types[parameter]['kind']==2,(name,proto)
 rows=[dict(function=n,expected='recovered' if n in accepted else 'retained',actual='recovered' if n in found else 'retained') for n in [*cases,'local_cast','integer_observation','shifted','raw_guard','conflicting']]
 (a.out/'summary.json').write_text(json.dumps(dict(accepted=len(accepted),excluded=len(rows)-len(accepted),instructions_identical=True,executable_sections_identical=True,idempotent=True,llvm_nonnull_added=False,rows=rows),indent=2)+'\n');print('INLINED_SCALAR_OUTPUT_PASS',len(accepted),'accepted',len(rows)-len(accepted),'excluded')
if __name__=='__main__':main()
