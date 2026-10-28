"""Source-derived scalar boundaries retain bodies and refuse hidden duties."""

import argparse,json,subprocess,tempfile

from pathlib import Path


def main():
    global a, accepted, annotation, argv, attrline, attrs_id, begin, boolean, changed, checks, d, end, folder, guarded, header, identity_scope, inline, inline_report, label, line, location, name, names, operand, ordinary, original, p, projected, rbegin, rbody, rend, report, result, ret, rload, rstart, scope, source, start, tail, temporary, text, variable, x
    p=argparse.ArgumentParser()
    p.add_argument('--tool',type=Path,required=True)
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory()as temporary:
     d=a.out.resolve()if a.out else Path(temporary);d.mkdir(parents=True,exist_ok=True)
     source=r'''
extern unsigned global;
extern unsigned effect(unsigned);
__attribute__((noinline,used)) unsigned identity(unsigned x){return x;}
__attribute__((noinline,used)) unsigned bounded(unsigned x){return (x & 255)+15;}
__attribute__((noinline,used)) unsigned disjoint(unsigned x){return (x & 15)|((x>>8)&240);}
__attribute__((noinline,used)) unsigned branch(unsigned x){return x>100?x^15:x&31;}
__attribute__((noinline,used)) unsigned read_global(unsigned x){return global+x;}
__attribute__((noinline,used)) unsigned read_pointer(unsigned *x){return *x;}
__attribute__((noinline,used)) unsigned named_ignore(unsigned *p__ign){return *p__ign;}
__attribute__((noinline,used)) unsigned named_nullable(unsigned *p__nullable){return *p__nullable;}
__attribute__((noinline,used)) unsigned named_uninit(unsigned *p__uninit){return *p__uninit;}
__attribute__((noinline,used)) unsigned named_size(unsigned *p,unsigned n__sz){return *p^n__sz;}
__attribute__((noinline,used)) unsigned *pointer_result(unsigned *x){return x;}
__attribute__((noinline,used)) unsigned call(unsigned x){return effect(x);}
__attribute__((noinline,used)) unsigned divide(unsigned x,unsigned y){return x/(y|1);}
__attribute__((noinline,used)) int overflow(int x){return x+1;}
__attribute__((noinline,used)) unsigned shift(unsigned x,unsigned y){return x<<y;}
__attribute__((noinline,used)) unsigned assembly(unsigned x){asm volatile("" : "+r"(x));return x;}
__attribute__((noinline,used)) _Bool boolean(unsigned x){return x!=0;}
__attribute__((noinline,used)) _Bool boolean_input(_Bool x){return !x;}
__attribute__((noinline,used)) unsigned six(unsigned a,unsigned b,unsigned c,unsigned d,unsigned e,unsigned f){return a^b^c^d^e^f;}
struct bits { unsigned char code; unsigned char a:4,b:4; short off; unsigned imm; };
struct holder { unsigned value; void *pointer; };
__attribute__((noinline,used)) unsigned read_record(struct bits *p){return p->code==61?(p->imm&255)^p->a:(unsigned short)p->off;}
__attribute__((noinline,used)) unsigned read_capability(struct holder *p){return p->value;}
__attribute__((noinline,used)) unsigned read_volatile(volatile unsigned *p){return *p;}
__attribute__((noinline,used)) unsigned read_atomic(_Atomic unsigned *p){return *p;}
__attribute__((noinline,used)) unsigned read_boolean(_Bool *p){return *p;}
__attribute__((noinline,used)) unsigned write_pointer(unsigned *p){*p=7;return 1;}
__attribute__((noinline,used)) unsigned read_variable(unsigned *p,unsigned x){return p[x];}
__attribute__((noinline,used)) unsigned read_outside(unsigned *p){return p[1];}
struct word { unsigned long value; };
struct nested { struct word word; };
struct padded { unsigned char first; unsigned second; };
struct pointer_word { unsigned long *value; };
struct boolean_word { _Bool value; };
struct tagged_word { unsigned long value __attribute__((btf_decl_tag("field:guard"))); };
__attribute__((noinline,used)) unsigned ignored_pointer(unsigned x,void *opaque){return x^31;}
__attribute__((noinline,used)) unsigned tested_pointer(unsigned x,void *opaque){return opaque?x:17;}
__attribute__((noinline,used,nonnull(2))) unsigned contracted_pointer(unsigned x,void *opaque){return x^31;}
__attribute__((noinline,used)) struct word value_word(struct word x,void *opaque){return (struct word){(x.value&255)+15};}
__attribute__((noinline,used)) struct nested nested_word(struct nested x){return (struct nested){{x.word.value^31}};}
__attribute__((noinline,used)) struct padded padded_word(struct padded x){return x;}
__attribute__((noinline,used)) struct pointer_word pointer_word(struct pointer_word x){return x;}
__attribute__((noinline,used)) struct boolean_word boolean_word(struct boolean_word x){return x;}
__attribute__((noinline,used)) struct tagged_word tagged_word(struct tagged_word x){return x;}
__attribute__((noinline,used)) unsigned address_space(unsigned x,void __attribute__((address_space(1))) *opaque){return x;}
'''
     (d/'source.c').write_text(source)
     subprocess.run(['clang-18','-O2','-g','-emit-llvm','-c',d/'source.c','-o',d/'source.bc'],check=True,capture_output=True)
     text=subprocess.check_output(['llvm-dis-18',d/'source.bc','-o','-'],text=True)
     checks=[]
     def check(label,body,names,expected,registry=''):
      folder=d/label;folder.mkdir();(folder/'input.ll').write_text(body)
      (folder/'registry.def').write_text(registry);(folder/'requests').write_text('\n'.join(names)+'\n')
      argv=[a.tool.resolve(),folder/'input.ll',folder/'registry.def','--scalar-interfaces='+str(folder/'requests'),folder/'output.bc',folder/'fragment.def']
      result=subprocess.run(argv,capture_output=True,text=True)
      assert result.returncode==0,(label,result.stderr)
      report=json.loads(result.stdout);(folder/'report.json').write_text(result.stdout)
      accepted={x['function']for x in report['entries']if x['status']in['retained','exported']}
      assert accepted==set(expected),(label,report)
      subprocess.run(['opt-18','-passes=verify','-disable-output',folder/'output.bc'],check=True,capture_output=True)
      for name in accepted:
       subprocess.run(['llvm-diff-18',folder/'input.ll',folder/'output.bc',name],check=True,capture_output=True)
      checks.append(dict(control=label,accepted=len(accepted),refused=len(names)-len(accepted),passed=True))
      return report
     names=['identity','bounded','disjoint','branch','read_global','read_pointer','named_ignore','named_nullable','named_uninit','named_size','pointer_result','call','divide','overflow','shift','assembly','boolean','boolean_input','six',
            'read_record','read_capability','read_volatile','read_atomic','read_boolean','write_pointer','read_variable','read_outside',
            'ignored_pointer','tested_pointer','contracted_pointer','value_word','nested_word','padded_word','pointer_word','boolean_word','tagged_word','address_space']
     report=check('source-bodies',text,names,['identity','bounded','disjoint','branch','boolean','boolean_input','ignored_pointer','value_word','nested_word','read_pointer','read_record'])
     assert all(x['status']=='retained'for x in report['entries']if x['function']in['identity','bounded','disjoint','branch','boolean','boolean_input'])
     assert all(x['status']=='exported'for x in report['entries']if x['function']in['value_word','nested_word'])
     assert all(x['status']=='exported'and x['ignored_arguments']==[1]
                for x in report['entries']if x['function']in['ignored_pointer','value_word'])
     projected=subprocess.check_output(['llvm-dis-18',d/'source-bodies/output.bc','-o','-'],text=True)
     assert 'name: "opaque__ign"'in projected
     # A declared C interface does not opt into inference. Its source pointer
     # obligations survive even if this particular body has no pointer use.
     ordinary=d/'ordinary';ordinary.mkdir();(ordinary/'registry.def').write_text('NATIVE_FUNCTION(ignored_pointer, ignored_pointer, KF_DESTRUCTIVE)\n')
     (ordinary/'requests').write_text('ignored_pointer\n')
     result=subprocess.run([a.tool.resolve(),d/'source.bc',ordinary/'registry.def','--interfaces='+str(ordinary/'requests'),ordinary/'output.bc',ordinary/'fragment.def'],capture_output=True,text=True)
     assert result.returncode==0,result.stderr
     assert json.loads(result.stdout)['entries'][0]['status']=='retained'
     assert 'opaque__ign'not in subprocess.check_output(['llvm-dis-18',ordinary/'output.bc','-o','-'],text=True)
     checks.append(dict(control='declared-pointer-contract-retained',accepted=1,refused=0,passed=True))
     # One family comparison checks the actual emitted C interfaces, including
     # both NULL and live unused pointers. This is a host diagnostic; the scoped
     # KVM caller run separately checks the stock ignored-argument contract.
     (d/'driver.c').write_text(r'''
unsigned global; unsigned effect(unsigned x){return x+3;}
struct word { unsigned long value; }; struct nested { struct word word; };
struct bits { unsigned char code; unsigned char a:4,b:4; short off; unsigned imm; };
extern unsigned read_pointer(unsigned *);
extern unsigned read_record(struct bits *);
extern struct word value_word(struct word,void *);
extern struct nested nested_word(struct nested);
extern unsigned long __ebpfos_native_abi_value_word(unsigned long,void *);
extern unsigned long __ebpfos_native_abi_nested_word(unsigned long);
int main(void){for(unsigned long i=0;i<8192;i++){
 unsigned long x=i*0x9e3779b97f4a7c15UL;
 unsigned v=(unsigned)x;
 struct bits b={(unsigned char)(i&1?61:i),(unsigned char)(i&15),(unsigned char)((i>>4)&15),(short)x,(unsigned)(x>>32)};
 if(read_pointer(&v)!=v)return 3;
 if(read_record(&b)!=(b.code==61?((b.imm&255)^b.a):(unsigned short)b.off))return 4;
 void *p=i&1?(void *)&global:(void *)0;
 if(value_word((struct word){x},p).value!=__ebpfos_native_abi_value_word(x,p))return 1;
 if(nested_word((struct nested){{x}}).word.value!=__ebpfos_native_abi_nested_word(x))return 2;
 }return global!=0;}
''')
     subprocess.run(['clang-18','-no-pie',d/'source-bodies/output.bc',d/'driver.c','-o',d/'compare'],check=True,capture_output=True)
     subprocess.run([d/'compare'],check=True)
     boolean=next(line for line in text.splitlines()if '!DIBasicType(name: "_Bool",'in line)
     check('boolean-source-width',text.replace(boolean,boolean.replace('DW_ATE_boolean','DW_ATE_unsigned')),['boolean','boolean_input'],[])
     check('existing-contract',text,['identity'],[], 'NATIVE_FUNCTION(identity, identity, KF_SLEEPABLE)\nNATIVE_ARG(identity, 0, "arg:max:7")\n')
     annotation='\n!99990 = !{!"btf_decl_tag", !"context_require:lock"}\n!99991 = !{!99990}\n'
     scope=next(line for line in text.splitlines()if 'distinct !DISubprogram(name: "identity",'in line)
     check('source-context',text.replace(scope,scope[:-1]+', annotations: !99991)')+annotation,['identity'],[])
     identity_scope=scope.split(' = ',1)[0]
     variable=next(line for line in text.splitlines()if '!DILocalVariable('in line and 'scope: '+identity_scope+','in line)
     check('source-argument',text.replace(variable,variable[:-1]+', annotations: !99991)')+annotation,['identity'],[])
     # Keep the real source/debug signature while changing one instruction fact.
     start=text.index('define ')
     begin=text.index('{',start);end=text.index('\n}',begin)
     original=text[begin+1:end]
     ret=next(line for line in original.splitlines()if 'ret i32'in line)
     operand=ret.split('ret i32 ',1)[1].split(',',1)[0].strip()
     guarded=next(line for line in text.splitlines()if 'distinct !DISubprogram(name: "bounded",'in line)
     location=ret.rsplit('!dbg ',1)[1]
     inline=text.replace(guarded,guarded[:-1]+', annotations: !99991)')
     inline=inline.replace(ret,ret.rsplit('!dbg ',1)[0]+'!dbg !99992',1)
     inline+=annotation+'\n!99992 = !DILocation(line: 1, scope: '+guarded.split(' = ',1)[0]+', inlinedAt: '+location+')\n'
     inline_report=check('inlined-source-context',inline,['identity'],[])
     assert inline_report['entries'][0]['reason']=='inlined source context needs a declaration',inline_report
     def variant(label,code):
      changed=text[:begin+1]+'\n'+code.replace('$x',operand)+'\n'+text[end:]
      return check(label,changed,['identity'],[])
     variant('poison-return','ret i32 poison')
     variant('undefined-return','ret i32 undef')
     variant('flagged-overflow','%v = add nsw i32 $x, 1\nret i32 %v')
     variant('disjoint-overlap','%v = or disjoint i32 $x, 1\nret i32 %v')
     variant('exact-shift','%v = lshr exact i32 $x, 1\nret i32 %v')
     variant('negative-extension','%v = trunc i32 $x to i8\n%wide = zext nneg i8 %v to i32\nret i32 %wide')
     variant('shift-width','%v = lshr i32 $x, 32\nret i32 %v')
     variant('loop','br label %again\nagain:\nbr label %again')
     variant('dead-block','ret i32 $x\ndead:\nret i32 0')
     # memory(none) inherited from identity is deliberately false here. Attributes
     # alone cannot justify a boundary with native shared-state requirements.
     variant('false-memory-attribute','%v = load i32, ptr @global\nret i32 %v')
     rstart=text.index(next(line for line in text.splitlines()if line.startswith('define ')and '@read_pointer('in line))
     rbegin=text.index('{',rstart);rend=text.index('\n}',rbegin)
     rbody=text[rbegin+1:rend]
     rload=next(line for line in rbody.splitlines()if ' = load i32,'in line)
     # Optimizer promises about loaded values need their own proof.
     for label,tail in [('load-range',', !range !99995'),('load-invariant',', !invariant.load !99996')]:
      changed=text.replace(rload,rload+tail,1)+'\n!99995 = !{i32 0, i32 16}\n!99996 = !{}\n'
      check(label,changed,['read_pointer'],[])
     header=text[rstart:rbegin]
     attrs_id=header.split(' #',1)[1].split()[0]
     attrline=next(line for line in text.splitlines()if line.startswith('attributes #'+attrs_id+' ='))
     changed=text.replace(attrline,attrline.replace('memory(argmem: read)','memory(none)'))
     assert changed!=text
     check('false-input-memory-attribute',changed,['read_pointer'],[])
     (d/'controls.json').write_text(json.dumps(checks,indent=2))
     print(json.dumps(dict(controls=len(checks),source_cases=len(names),host_pairs=32768,passed=True)))
