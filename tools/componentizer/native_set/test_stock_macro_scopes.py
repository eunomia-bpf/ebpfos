from tests.compiler.ir import assert_same_ir
"""One generic macro-scope family; host transformations are not execution evidence."""

import argparse,gzip,json,os,struct,subprocess

from pathlib import Path

checks=[]

commands=[]

def run(label,args,env=None):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=env);commands.append(dict(label=label,argv=args,rc=r.returncode));(w/'commands.json').write_text(json.dumps(commands));(w/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));assert not r.returncode,(label,r.stderr[-3000:]);return r.stdout

def check(name,value):
 assert value,name;checks.append(dict(control=name,passed=True))

i=1

ids={}

selected=['stock_begin','stock_end','stock_extra','stock_return','stock_shadow','stock_frame','stock_hidden_frame','stock_function_frame','stock_hidden_constant','stock_function_constant']


def main():
    global _, a, aliases, at, bad, clean, compile, data, env, facts, front, h, header, i, ids, info, k, kind, n, name, names, no, ns, off, p, pairs, row, size, text, typ, v, w, widths, x
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['tools','pahole','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    w=a.out.resolve()
    w.mkdir(parents=True,exist_ok=True)
    header=w/'scopes.h'
    header.write_text('''extern void opaque_begin(void);extern void opaque_end(void);extern void observe(unsigned);extern unsigned shared;
#ifndef STEP
#define STEP 3
#endif
#define scope_begin() do { unsigned local=STEP;observe(local);opaque_begin(); } while(0)
#define scope_end() do { opaque_end(); } while(0)
#define scope_return() do {return;} while(0)
#define scope_shadow() do {observe(shared);} while(0)
#define scope_frame() do {observe((unsigned long)__builtin_frame_address(0));} while(0)
static __attribute__((always_inline)) inline void frame_leaf(void){observe((unsigned long)__builtin_frame_address(0));}
static __attribute__((always_inline)) inline void frame_middle(void){frame_leaf();}
#define scope_hidden_frame() do {frame_middle();} while(0)
extern const unsigned external_constant;
static __attribute__((always_inline)) inline void constant_leaf(void){observe(__builtin_constant_p(external_constant));}
static __attribute__((always_inline)) inline void constant_middle(void){constant_leaf();}
#define scope_hidden_constant() do {constant_middle();} while(0)
''')
    (w/'stock.c').write_text('''#include "scopes.h"
void stock_begin(void){scope_begin();}
void stock_end(void){scope_end();}
void stock_extra(void){scope_begin();opaque_end();}
void stock_return(void){scope_return();}
void stock_shadow(void){scope_shadow();}
void stock_frame(void){scope_frame();}
void stock_hidden_frame(void){scope_hidden_frame();}
void stock_function_frame(void){frame_middle();}
void stock_hidden_constant(void){scope_hidden_constant();}
void stock_function_constant(void){constant_middle();}
''')
    run('native',['clang-18','-O1','-g','-fvisibility=hidden','-emit-llvm','-c',w/'stock.c','-o',w/'native.bc'])
    run('object',['llc-18','-filetype=obj',w/'native.bc','-o',w/'native.o'])
    run('btf',[a.pahole,'-j1','--btf_features=encode_force,var,global_var,optimized_func,consistent_func,decl_tag','--btf_encode_detached='+str(w/'native.btf'),w/'native.o'])
    front=['-Xclang','-load','-Xclang',a.tools/'source-context.so','-Xclang','-add-plugin','-Xclang','ebpfos-source-context-effects']
    run('facts',['clang-18','-fsyntax-only',*front,'-Xclang','-plugin-arg-ebpfos-source-context-effects','-Xclang',w/'source.json',w/'stock.c'])
    facts={x['function']:x for x in json.loads((w/'source.json').read_text())}
    check('complete macro expansion has a configured identity',facts['stock_begin']['forwarding_scope']['kind']=='macro'and len(facts['stock_begin']['forwarding_scope']['configured_body_sha256'])==64)
    check('extra statements,nonlocal returns and caller frames defer',facts['stock_extra']['forwarding_scope']is None and facts['stock_return']['forwarding_scope']is None and facts['stock_frame']['forwarding_scope']is None)
    check('macro dependency closure cannot hide a caller-frame builtin',facts['stock_hidden_frame']['forwarding_scope']is None)
    check('function dependency closure cannot hide a caller-frame builtin',not facts['stock_function_frame']['forwarding_scope']['configured_body_sha256'])
    check('macro dependency closure cannot assume external constant state',facts['stock_hidden_constant']['forwarding_scope']is None)
    check('function dependency closure cannot assume external constant state',not facts['stock_function_constant']['forwarding_scope']['configured_body_sha256'])
    data=(w/'native.btf').read_bytes()
    _,_,_,h,off,size,no,ns=struct.unpack_from('<HBBIIIII',data)
    names=data[h+no:h+no+ns]
    at=h+off
    while at<h+off+size:
     name,info,typ=struct.unpack_from('<III',data,at);kind=info>>24&31;n=info&65535
     if kind==12:ids[names[name:].split(b'\0',1)[0].decode()]=i
     widths={1:4,2:0,3:12,4:12*n,5:12*n,6:8*n,7:0,8:0,9:0,10:0,11:0,12:0,13:8*n,14:4,15:12*n,16:0,17:4,18:0,19:12*n};at+=12+widths[kind];i+=1
    pairs=','.join('{'+str(ids[n])+',0}'for n in selected)
    (w/'metadata.c').write_text('struct p{unsigned id,flags;};struct s{unsigned count,flags;struct p p['+str(len(selected))+'];};const struct s data __asm__("__BTF_ID__set8__scopes") __attribute__((section(".BTF_ids"),used))={'+str(len(selected))+',1,{'+pairs+'}};')
    run('metadata',['clang-18','-c',w/'metadata.c','-o',w/'metadata.o'])
    run('types',['llvm-objcopy-18','--add-section','.BTF='+str(w/'native.btf'),w/'native.o',w/'typed.o'])
    run('image',['ld.lld-18','-r',w/'typed.o',w/'metadata.o','-o',w/'image.o'])
    (w/'empty.def').write_text('')
    run('aliases',[a.tools/'stock-scope-aliases',w/'native.bc',w/'image.o',w/'empty.def',w/'aliases.json',w/'report.json',w/'source.json'])
    aliases=json.loads((w/'aliases.json').read_text())['aliases']
    check('generic macro aliases use actual registered stock targets',{(x['source_kind'],x['source_function'],x['stock_function'])for x in aliases}=={('macro','scope_begin','stock_begin'),('macro','scope_end','stock_end'),('macro','scope_shadow','stock_shadow')})
    clean={k:v for k,v in os.environ.items()if not k.startswith('EBPFOS_')}
    env={**clean,'EBPFOS_NATIVE_SET':str(w/'empty.def'),'EBPFOS_STOCK_SOURCE_SCOPES':str(w/'aliases.json')}
    (w/'consumer.c').write_text('''#include "scopes.h"
int root(int x){scope_begin();if(x){scope_begin();scope_end();}scope_end();return x+7;}
int untouched(int x){return x*13;}
''')
    def compile(label,extra=(),selected=env,source=w/'consumer.c'):
     run(label,['clang-18','-O2','-g','-emit-llvm','-c',source,*front,'-fpass-plugin='+str(a.tools/'source-boundaries.so'),*extra,'-o',w/(label+'.bc')],selected)
     return run(label+'-ir',['llvm-dis-18',w/(label+'.bc'),'-o','-']).decode()
    text=compile('lowered')
    check('nested macros become explicit stock scopes',text.count('call void @stock_begin(')==2 and text.count('call void @stock_end(')==2 and '@opaque_begin'not in text)
    check('stock declarations retain the ordinary kfunc section','section ".ksyms"'in text)
    text=compile('different-expansion',['-DSTEP=9'])
    check('changed expansion stays original','@stock_begin'not in text and 'call void @observe(i32 noundef 9)'in text)
    (w/'late-config.c').write_text('#include "scopes.h"\n#define CONFIG_UNRELATED_LATE_HEADER 1\nvoid root(void){scope_begin();scope_end();}\n')
    text=compile('late-config',source=w/'late-config.c')
    check('unrelated later header does not change an earlier macro definition','call void @stock_begin('in text and 'call void @stock_end('in text)
    (w/'late-expansion.c').write_text('#include "scopes.h"\n#undef STEP\n#define STEP 9\nvoid root(void){scope_begin();scope_end();}\n')
    text=compile('late-expansion',source=w/'late-expansion.c')
    check('actual expansion still checks late relevant changes','@stock_begin'not in text and 'call void @observe(i32 noundef 9)'in text)
    (w/'captured.c').write_text('#include "scopes.h"\nvoid root(unsigned shared){scope_shadow();}\n')
    text=compile('captured',source=w/'captured.c')
    check('caller automatic state is never moved into a new function','@stock_shadow'not in text and 'call void @observe('in text)
    text=compile('absent',selected=clean)
    check('absent selection preserves original operations','@stock_begin'not in text and '@opaque_begin'in text)
    (w/'shadow.c').write_text('#include "scopes.h"\nvoid stock_begin(void){observe(99);}int root(void){scope_begin();scope_end();return 7;}\n')
    text=compile('shadow',source=w/'shadow.c')
    check('defined stock target retains the original expansion','@opaque_begin'in text and 'call void @stock_begin('not in text)
    bad=json.loads((w/'aliases.json').read_text())
    for row in bad['aliases']:row['source_body_sha256']='0'*64
    (w/'bad.json').write_text(json.dumps(bad))
    text=compile('bad-identity',selected={**env,'EBPFOS_STOCK_SOURCE_SCOPES':str(w/'bad.json')})
    check('unmatched semantics retain the complete expansion','@stock_begin'not in text and '@opaque_begin'in text)
    run('once',['opt-18','-load-pass-plugin='+str(a.tools/'source-boundaries.so'),'-passes=ebpfos-native-source,verify',w/'lowered.bc','-o',w/'once.bc'],env)
    run('twice',['opt-18','-load-pass-plugin='+str(a.tools/'source-boundaries.so'),'-passes=ebpfos-native-source,verify',w/'once.bc','-o',w/'twice.bc'],env)
    check('lowering repeats exactly',assert_same_ir(w/'once.bc', w/'twice.bc') is None)
    (w/'controls.json').write_text(json.dumps(checks))
    print(json.dumps(dict(controls=len(checks),failures=0)))
