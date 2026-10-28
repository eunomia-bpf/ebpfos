"""One format-interface family; host execution is diagnostic until run in KVM."""

import argparse,json,subprocess,struct

from pathlib import Path

commands=[]

controls=[]

def run(args):
    args=list(map(str,args));r=subprocess.run(args,capture_output=True)
    commands.append(dict(argv=args,rc=r.returncode,stdout=r.stdout.decode(errors='replace'),stderr=r.stderr.decode(errors='replace')))
    (w/'commands.json').write_text(json.dumps(commands,indent=2));r.check_returncode();return r.stdout.decode()

def check(name,passed):
    assert passed,name;controls.append(dict(control=name,passed=True))

native='''#include <stdarg.h>
#include <stdio.h>
struct sink { char buffer[96]; unsigned long sum; };
int operation(struct sink *out,const char *format,va_list args) __attribute__((format(printf,2,0)));
int operation(struct sink *out,const char *format,va_list args) { int n=vsnprintf(out->buffer,sizeof(out->buffer),format,args);out->sum+=n;return n; }
'''

source='''#include <stdarg.h>
struct sink { char buffer[96]; unsigned long sum; };
extern int operation(struct sink *,const char *,va_list);
static const char named[]="%lu:%x";
static char mutable[]="%lu:%x";
static const char unterminated[2]={'a','b'};
int candidate(struct sink *s,unsigned long value,...) {va_list a;va_start(a,value);int n=operation(s,"%lu|%x",a);va_end(a);return n;}
int literal_interior(struct sink *s,unsigned long value,...) {va_list a;va_start(a,value);int n=operation(s,"prefix%lu|%x"+6,a);va_end(a);return n;}
int empty_literal(struct sink *s,unsigned long value,...) {va_list a;va_start(a,value);int n=operation(s,"",a);va_end(a);return n;}
int embedded_nul(struct sink *s,unsigned long value,...) {va_list a;va_start(a,value);int n=operation(s,"%lu\\0tail",a);va_end(a);return n;}
int native_named(struct sink *s,unsigned long value,...) {va_list a;va_start(a,value);int n=operation(s,named,a);va_end(a);return n;}
int dynamic(struct sink *s,const char *f,...) {va_list a;va_start(a,f);int n=operation(s,f,a);va_end(a);return n;}
int writable(struct sink *s,unsigned long value,...) {va_list a;va_start(a,value);int n=operation(s,mutable,a);va_end(a);return n;}
int missing_nul(struct sink *s,unsigned long value,...) {va_list a;va_start(a,value);int n=operation(s,unterminated,a);va_end(a);return n;}
int interior(struct sink *s,unsigned long value,...) {va_list a;va_start(a,value);int n=operation(s,named+1,a);va_end(a);return n;}
'''

def compile(label,text):
    c=w/(label+'.c');out=w/(label+'.bc');c.write_text(text)
    run(['clang-18','-O1','-g','-fvisibility=hidden','-fno-pie','-fno-stack-protector','-emit-llvm','-c',c,'-o',out]);return out

def encode(label,ir):
    obj=w/(label+'.o');out=w/(label+'.btf');run(['llc-18','-filetype=obj',ir,'-o',obj])
    run([a.pahole,'-j1','--btf_features=encode_force,var,global_var,optimized_func,consistent_func','--btf_encode_detached='+str(out),obj]);return out

base='NATIVE_FUNCTION(operation, operation, KF_DESTRUCTIVE)\n'

def blocks(path):
    data=path.read_bytes();_,_,_,header,types,length,strings,size=struct.unpack_from('<HBBIIIII',data)
    return data[header+types:header+types+length],data[header+strings:header+strings+size]

fixed='__ebpfos_native_object_0_9_operation_5_fixed_b104_a8_c0_i8x96_i64x1_'


def main():
    global _, a, annotations, bind, btf, carried, d, definition, encoded, export, f, formats, fragment, full, label, n, name, new_strings, new_types, old_strings, old_types, out, p, realm, report, result, rewritten, s, tagged, target, w, x
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('producer','consumer','plugin','pahole','out'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    w=a.out.resolve()
    w.mkdir(parents=True,exist_ok=True)
    n=compile('native',native)
    s=compile('source',source)
    btf=encode('base',n)
    formats=w/'formats.json'
    run(['clang-18','-fsyntax-only','-Xclang','-load','-Xclang',a.plugin,'-Xclang','-plugin','-Xclang','ebpfos-format-contracts','-Xclang','-plugin-arg-ebpfos-format-contracts','-Xclang',formats,w/'native.c'])
    check('semantic printf index',any(x['function']=='operation' and x['printf']==[dict(index=1,first=0)] for x in json.loads(formats.read_text())))
    (w/'base.def').write_text(base)
    def export(label,annotations=None,definition=base,ir=n,types=btf):
        f=w/(label+'-formats.json');f.write_text(json.dumps(annotations if annotations is not None else json.loads(formats.read_text())))
        d=w/(label+'.def');d.write_text(definition);out=w/(label+'.bc');fragment=w/(label+'-fragment.def')
        report=json.loads(run([a.producer,ir,types,d,f,out,fragment,w/(label+'-appended.btf')]));return report,out,fragment
    report,out,fragment=export('positive')
    check('ordinary annotated C interface',report['exported']==1)
    old_types,old_strings=blocks(btf)
    new_types,new_strings=blocks(w/'positive-appended.btf')
    check('prior BTF nodes and name offsets preserved',new_types.startswith(old_types) and new_strings.startswith(old_strings))
    full=base+fragment.read_text()
    (w/'full.def').write_text(full)
    encoded=encode('encoded',out)
    def bind(label,definition=full,types=encoded,ir=s,expected=0):
        d=w/(label+'.def');d.write_text(definition);target=w/(label+'.bc')
        result=run([a.consumer,ir,types,d,target]);check(label,'bound_calls='+str(expected) in result);return target
    rewritten=bind('known-terminated-program-strings-only',expected=4)
    bind('appended-real-prototype',types=w/'positive-appended.btf',expected=4)
    carried=compile('carried-object',native+'\nstruct sink fixed;\nint '+fixed+'(const char *arg1,va_list arg2) {return operation(&fixed,arg1,arg2);}\n')
    report,_,_=export('retained-object-interface',definition=base+'NATIVE_FUNCTION("'+fixed+'.source-object", '+fixed+', KF_DESTRUCTIVE)\n',ir=carried)
    check('existing fixed-object interface retains real source types',report['retained_object_interfaces']==1)
    for label,definition in [('missing-original',fragment.read_text()),('missing-new',base),('different-flags',full.replace(base,'NATIVE_FUNCTION(operation, operation, 0)\n')),('extra-contract',full+'NATIVE_ARG(operation, 0, "arg:untrusted")\n')]:bind(label,definition=definition)
    bind('original-prototype-only',types=btf)
    bind('idempotent',ir=rewritten)
    for label,annotations in [('unannotated',[]),('variadic',[dict(function='operation',printf=[dict(index=1,first=3)])]),('ambiguous',[dict(function='operation',printf=[dict(index=1,first=0),dict(index=2,first=0)])]),('bad-char-index',[dict(function='operation',printf=[dict(index=0,first=0)])])]:
        report,_,_=export(label,annotations);check(label,report['exported']==0)
    report,_,_=export('registered-argument-contract',definition=base+'NATIVE_ARG(operation, 0, "arg:untrusted")\n')
    check('registered-argument-contract',report['exported']==0)
    tagged=compile('native-context',native.replace('format(printf,2,0)','format(printf,2,0),btf_decl_tag("context_release:source_lock")'))
    report,_,_=export('native-context-contract',ir=tagged,types=encode('native-context',tagged))
    check('native-context-contract',report['exported']==0)
    report,_,_=export('native-format-name-contract',ir=compile('native-contract',native.replace('const char *format','const char *format__nullable').replace(',format,args',',format__nullable,args')),types=encode('native-contract',w/'native-contract.bc'))
    check('native-format-name-contract',report['exported']==0)
    realm=compile('native-user-format',native.replace('const char *format','const char __attribute__((btf_type_tag("user"))) *format'))
    report,_,_=export('native-user-format',ir=realm,types=encode('native-user-format',realm))
    check('string contract does not replace user pointer contract',report['exported']==0)
    (w/'driver.c').write_text('''#include <stdio.h>
#include <stdarg.h>
#include <string.h>
struct sink {char buffer[96];unsigned long sum;};
extern int operation(struct sink *,const char *,va_list);
extern int candidate(struct sink *,unsigned long,...);
static int reference(struct sink *s,unsigned long value,...) {va_list a;va_start(a,value);int n=operation(s,"%lu|%x",a);va_end(a);return n;}
int main(void){for(unsigned long i=0;i<16384;i++){struct sink x,y;memset(&x,0xa5,sizeof(x));x.sum=i*13;y=x;int a=reference(&x,i,i*7919,(unsigned)(i*17)),b=candidate(&y,i,i*7919,(unsigned)(i*17));if(a!=b||memcmp(&x,&y,sizeof(x)))return 1;}puts("string interfaces: 16384 complete return/state pairs, 0 differences");}
''')
    run(['clang-18','-O2','-flto','-fuse-ld=lld-18','-static','-no-pie',out,rewritten,w/'driver.c','-o',w/'family'])
    check('host-family-diagnostic',run([w/'family']).strip()=='string interfaces: 16384 complete return/state pairs, 0 differences')
    (w/'controls.json').write_text(json.dumps(controls,indent=2))
    print(json.dumps(dict(controls=len(controls),pairs=16384,differences=0)))
