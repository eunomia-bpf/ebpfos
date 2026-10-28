from tests.compiler.ir import assert_same_ir
"""One source-scope family. Host transformations are not execution evidence."""

import argparse,gzip,json,os,struct,subprocess

from pathlib import Path

checks=[]

commands=[]

def run(label,args,env=None,ok=(0,)):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=env);commands.append(dict(label=label,argv=args,rc=r.returncode));(w/'commands.json').write_text(json.dumps(commands));(w/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));assert r.returncode in ok,(label,r.returncode,r.stderr[-2000:]);return r.stdout

def check(name,value):
 assert value,name;checks.append(dict(control=name,passed=True))

i=1

ids={}

def image(label,selected):
 pairs=','.join('{'+str(ids[n])+',0}'for n in selected)
 (w/(label+'.c')).write_text('struct p{unsigned id,flags;};struct s{unsigned count,flags;struct p p['+str(len(selected))+'];};const struct s data __asm__("__BTF_ID__set8__scopes") __attribute__((section(".BTF_ids"),used))={'+str(len(selected))+',1,{'+pairs+'}};')
 run(label+'-metadata',['clang-18','-c',w/(label+'.c'),'-o',w/(label+'-metadata.o')]);run(label+'-types',['llvm-objcopy-18','--add-section','.BTF='+str(w/'native.btf'),w/'native.o',w/(label+'-types.o')]);run(label+'-link',['ld.lld-18','-r',w/(label+'-types.o'),w/(label+'-metadata.o'),'-o',w/(label+'.o')]);return w/(label+'.o')


def main():
    global _, a, absent, address, aliases, alternate, ambiguous, at, b, base, by, clean, compile, conflicting, consumer, declarations, duplicate, facts, h, header, i, ids, infer, info, k, kernel_config, kind, label, legacy, legacy_ir, missing_identity, n, name, names, no, ns, off, out, p, row, selected, semantic, shadow, size, source, text, typ, v, w, widths, wrong, wrong_alias, wrong_config, x
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['tools','pahole','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    w=a.out.resolve()
    w.mkdir(parents=True,exist_ok=True)
    (w/'scope-types.h').write_text('''#ifndef SCOPE_TYPES
#define SCOPE_TYPES
enum scope_choice { SCOPE_CHOICE=1 };
struct scope_record { int padding; int member; };
typedef unsigned char scope_word;
#endif
''')
    header=w/'scopes.h'
    header.write_text('''#include "scope-types.h"
extern void observe_value(unsigned long);
extern void opaque_begin(void);extern void opaque_end(void);extern void opaque_other(void);extern void observe_state(int *);extern void observe_function(void(*)(void));
#ifndef SOURCE_BEGIN
#define SOURCE_BEGIN opaque_begin
#endif
static __attribute__((always_inline)) inline void source_dependency(void){observe_value(SCOPE_CHOICE + __builtin_offsetof(struct scope_record,member) + sizeof(scope_word));SOURCE_BEGIN();}
static __attribute__((always_inline)) inline void source_begin(void){source_dependency();}
static __attribute__((always_inline)) inline void source_end(void){opaque_end();}
static inline void source_state(void){static int state;observe_state(&state);}
static inline void source_address(void){observe_function(source_dependency);}
static inline void source_builtin(void){unsigned n;observe_value(__builtin_add_overflow(1u,2u,&n));}
static inline void source_assert(void){_Static_assert(sizeof(int)==4,"target integer");}
''')
    source=w/'stock.c'
    source.write_text('''#include "scopes.h"
void stock_begin(void){source_begin();}
void stock_end(void){source_end();}
void stock_alternate(void){source_begin();}
void stock_extra(void){opaque_begin();source_end();}
void stock_argument(int x){source_begin();}
void stock_state(void){source_state();}
void stock_address(void){source_address();}
''')
    run('native',['clang-18','-O1','-g','-fvisibility=hidden','-emit-llvm','-c',source,'-o',w/'native.bc'])
    run('object',['llc-18','-filetype=obj',w/'native.bc','-o',w/'native.o'])
    run('btf',[a.pahole,'-j1','--btf_features=encode_force,var,global_var,optimized_func,consistent_func,decl_tag','--btf_encode_detached='+str(w/'native.btf'),w/'native.o'])
    run('source',['clang-18','-fsyntax-only','-Xclang','-load','-Xclang',a.tools/'source-context.so','-Xclang','-add-plugin','-Xclang','ebpfos-source-context-effects','-Xclang','-plugin-arg-ebpfos-source-context-effects','-Xclang',w/'source.json',source])
    facts=json.loads((w/'source.json').read_text())
    by={x['function']:x for x in facts}
    check('frontend handles builtin placeholders and static-assert diagnostics',{'source_builtin','source_assert'}<=by.keys())
    check('only exact scope source shapes qualify',by['stock_begin']['forwarding_scope']['function']=='source_begin' and by['stock_extra']['forwarding_scope'] is None and by['stock_argument']['forwarding_scope'] is None)
    b=(w/'native.btf').read_bytes()
    _,_,_,h,off,size,no,ns=struct.unpack_from('<HBBIIIII',b)
    names=b[h+no:h+no+ns]
    at=h+off
    while at<h+off+size:
     name,info,typ=struct.unpack_from('<III',b,at);kind=info>>24&31;n=info&65535
     if kind==12:ids[names[name:].split(b'\0',1)[0].decode()]=i
     widths={1:4,2:0,3:12,4:12*n,5:12*n,6:8*n,7:0,8:0,9:0,10:0,11:0,12:0,13:8*n,14:4,15:12*n,16:0,17:4,18:0,19:12*n};at+=12+widths[kind];i+=1
    base=image('base',['stock_begin','stock_end','stock_extra','stock_argument','stock_state','stock_address'])
    ambiguous=image('ambiguous',['stock_begin','stock_end','stock_alternate'])
    (w/'empty.def').write_text('')
    def infer(label,img=base,registry=w/'empty.def',input=w/'source.json'):
     run(label,[a.tools/'stock-scope-aliases',w/'native.bc',img,registry,w/(label+'.json'),w/(label+'-report.json'),input]);return json.loads((w/(label+'.json')).read_text())['aliases']
    aliases=infer('aliases')
    check('two generic stock aliases without opcode/name cases',{(x['source_function'],x['stock_function'])for x in aliases}=={('source_begin','stock_begin'),('source_end','stock_end')})
    check('unregistered alternative is not a target',all(x['stock_function']!='stock_alternate'for x in aliases))
    check('translation-unit local state and function addresses retain their source identity',not any(x['stock_function']in ['stock_state','stock_address']for x in aliases))
    conflicting=json.loads((w/'source.json').read_text())
    duplicate=next(dict(x)for x in conflicting if x['function']=='stock_begin')
    duplicate['forwarding_scope']=dict(duplicate['forwarding_scope'])
    duplicate['forwarding_scope']['configured_body_sha256']='0'*64
    conflicting.append(duplicate)
    (w/'conflicting.json').write_text(json.dumps(conflicting))
    check('conflicting configured inventories defer instead of first-writer choice',[x['source_function']for x in infer('conflicting-configs',input=w/'conflicting.json')]==['source_end'])
    (w/'bound.def').write_text('NATIVE_FUNCTION(source_begin, stock_begin, 0)\n')
    check('existing native choice remains authoritative',len(infer('bound',registry=w/'bound.def'))==1)
    check('ambiguous stock wrappers defer',[x['source_function']for x in infer('ambiguous-aliases',img=ambiguous)]==['source_end'])
    wrong=json.loads((w/'source.json').read_text())
    for row in wrong:row['source_md5']='0'*32
    (w/'wrong-facts.json').write_text(json.dumps(wrong))
    check('native wrapper source mismatch defers',not infer('wrong-facts',input=w/'wrong-facts.json'))
    consumer=w/'consumer.c'
    consumer.write_text('''#include "scopes.h"
extern void middle(void);
int root(int x){source_begin();source_begin();if(x)middle();source_end();source_end();return x+7;}
int untouched(int x){return x*13;}
''')
    clean={k:v for k,v in os.environ.items()if not k.startswith('EBPFOS_')}
    selected={**clean,'EBPFOS_NATIVE_SET':str(w/'empty.def'),'EBPFOS_STOCK_SOURCE_SCOPES':str(w/'aliases.json')}
    def compile(label,env=selected,src=consumer,extra=(),identities=True):
     out=w/(label+'.bc');run(label,['clang-18','-O2','-g','-emit-llvm','-c',src,'-fpass-plugin='+str(a.tools/'source-boundaries.so'),*(['-Xclang','-load','-Xclang',a.tools/'source-context.so','-Xclang','-add-plugin','-Xclang','ebpfos-source-context-effects']if identities else []),*extra,'-o',out],env);text=run(label+'-ir',['llvm-dis-18',out,'-o','-']).decode();return out,text
    _,wrong_config=compile('different-config',extra=['-DSOURCE_BEGIN=opaque_other'])
    check('unchanged header with different expanded inline dependency stays original','@stock_begin'not in wrong_config and 'call void @opaque_other('in wrong_config)
    _,kernel_config=compile('different-kernel-config',extra=['-DCONFIG_OTHER_SCOPE_MODEL=1'])
    check('different kernel configuration defers even if direct body tokens match','@stock_begin'not in kernel_config and '@stock_end'not in kernel_config)
    for label,declarations in [
     ('enum','enum scope_choice { SCOPE_CHOICE=9 };struct scope_record { int padding; int member; };typedef unsigned char scope_word;'),
     ('layout','enum scope_choice { SCOPE_CHOICE=1 };struct scope_record { long padding; int member; };typedef unsigned char scope_word;'),
     ('typedef','enum scope_choice { SCOPE_CHOICE=1 };struct scope_record { int padding; int member; };typedef unsigned long scope_word;')]:
     alternate=w/(label+'-types.h');alternate.write_text('#define SCOPE_TYPES\n'+declarations+'\n')
     _,semantic=compile('different-'+label,extra=['-include',alternate])
     check('resolved '+label+' semantics survive unchanged function tokens','@stock_begin'not in semantic and 'call void @observe_value('in semantic)
    _,missing_identity=compile('missing-configured-identity',identities=False)
    check('LLVM checksum alone cannot authorize a configured source binding','@stock_begin'not in missing_identity and '@opaque_begin'in missing_identity)
    legacy=json.loads((w/'aliases.json').read_text())
    for row in legacy['aliases']:row.pop('source_body_sha256')
    (w/'legacy-aliases.json').write_text(json.dumps(legacy))
    _,legacy_ir=compile('legacy-inventory',{**selected,'EBPFOS_STOCK_SOURCE_SCOPES':str(w/'legacy-aliases.json')})
    check('legacy inventory remains nonauthorizing until regenerated','@stock_begin'not in legacy_ir)
    out,text=compile('lowered')
    check('nested source scopes remain explicit stock calls',text.count('call void @stock_begin(')==2 and text.count('call void @stock_end(')==2 and 'call void @opaque_begin('not in text)
    check('ordinary stock kfunc declarations carry their source prototype','section ".ksyms"'in text and '!DISubprogram(name: "stock_begin"'in text)
    _,absent=compile('absent',clean)
    check('no native preparation selection changes no calls','@stock_begin'not in absent and '@opaque_begin'in absent)
    wrong_alias=json.loads((w/'aliases.json').read_text())
    for row in wrong_alias['aliases']:row['source_md5']='0'*32
    (w/'wrong-aliases.json').write_text(json.dumps(wrong_alias))
    _,wrong=compile('wrong-definition',{**selected,'EBPFOS_STOCK_SOURCE_SCOPES':str(w/'wrong-aliases.json')})
    check('same prototype with a different source definition is not rebound','@stock_begin'not in wrong and '@opaque_begin'in wrong)
    address=w/'address.c'
    address.write_text('#include "scopes.h"\nvoid(*saved)(void)=source_begin;void root(void){source_begin();}\n')
    _,text=compile('address',src=address)
    check('address-taken primitive retains its source identity','@stock_begin'not in text and '@source_begin'in text)
    shadow=w/'shadow.c'
    shadow.write_text('#include "scopes.h"\nvoid stock_begin(void){opaque_begin();}void root(void){source_begin();}\n')
    _,text=compile('shadow',src=shadow)
    check('defined stock symbol cannot turn a wrapper into recursion','call void @stock_begin('not in text and '@opaque_begin'in text)
    run('once',['opt-18','-load-pass-plugin='+str(a.tools/'source-boundaries.so'),'-passes=ebpfos-native-source,verify',out,'-o',w/'once.bc'],selected)
    run('twice',['opt-18','-load-pass-plugin='+str(a.tools/'source-boundaries.so'),'-passes=ebpfos-native-source,verify',w/'once.bc','-o',w/'twice.bc'],selected)
    check('lowering repeats exactly',assert_same_ir(w/'once.bc', w/'twice.bc') is None)
    (w/'controls.json').write_text(json.dumps(checks))
    print(json.dumps(dict(controls=len(checks),failures=0)))
