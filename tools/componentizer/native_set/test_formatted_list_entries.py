"""One disposable SysV list family; host runs are diagnostic until KVM."""

import argparse,json,subprocess

from pathlib import Path

commands=[]

controls=[]

def run(argv):
 argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True);commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout.decode(errors='replace'),stderr=r.stderr.decode(errors='replace')));(w/'commands.json').write_text(json.dumps(commands,indent=2));r.check_returncode();return r.stdout.decode()

def check(name,value):
 assert value,name;controls.append(dict(control=name,passed=True))

common='#include <stdarg.h>\n#include <stdio.h>\n#include <stdint.h>\nstruct sink {char buffer[160];unsigned long sum;};\n'

native=common+'''int operation(struct sink *out,const char *format,va_list args) __attribute__((format(printf,2,0)));
int operation(struct sink *out,const char *format,va_list args) {out->sum+=args[0].gp_offset+args[0].fp_offset;int n=vsnprintf(out->buffer,sizeof(out->buffer),format,args);out->sum+=n;return n;}
'''

formats=[dict(function='operation',printf=[dict(index=1,first=0)]),dict(function='emit_operation',printf=[dict(index=3,first=0)]),dict(function='buffer_operation',printf=[dict(index=2,first=0)])]

base='NATIVE_FUNCTION(operation, operation, KF_DESTRUCTIVE)\nNATIVE_FUNCTION(emit_operation, emit_operation, KF_DESTRUCTIVE)\nNATIVE_FUNCTION(buffer_operation, buffer_operation, KF_DESTRUCTIVE)\n'

variants=[('empty','literal',[],[]),('word','%llu',['w'],['(unsigned long long)value']),('string','%s',['s'],['"constant"']),('linux_long','%Ld|%Lu',['w','w'],['(long long)value','(unsigned long long)(value*17)']),('width','%*.*llu',['w','w','w'],['13','7','(unsigned long long)value']),('overflow','%llu|%llu|%llu|%llu|%llu|%llu|%llu',['w']*7,['(unsigned long long)(value+'+str(i)+')' for i in range(7)])]

source=common+'extern int operation(struct sink *,const char *,va_list);\n'


def main():
    global _, a, alltypes, asm, base, bind, code, composed_def, definition, eligible, exports, fmt, full, i, initial, label, n, name, native, native_input, out, p, profile, profiles, register, registers, rewritten, source, string_def, t, tail, text, units, values, w, x
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('producer','consumer','pahole','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--strings',type=Path)
    p.add_argument('--nulls',type=Path)
    a=p.parse_args()
    w=a.out.resolve()
    w.mkdir(parents=True,exist_ok=True)
    native+='''int buffer_operation(char *buffer,unsigned long size,const char *format,va_list args) __attribute__((format(printf,3,0)));
int buffer_operation(char *buffer,unsigned long size,const char *format,va_list args) {return vsnprintf(buffer,size,format,args);}
int emit_operation(int facility,int level,struct sink *out,const char *format,va_list args) __attribute__((format(printf,4,0)));
int emit_operation(int facility,int level,struct sink *out,const char *format,va_list args) {out->sum+=(unsigned)facility+(unsigned)level;return operation(out,format,args);}
'''
    native+='''int optional_operation(struct sink *cookie,struct sink *out,const char *format,va_list args) __attribute__((format(printf,3,0)));
int optional_operation(struct sink *cookie,struct sink *out,const char *format,va_list args) {out->sum+=cookie!=0;return operation(out,format,args);}
'''
    (w/'native.c').write_text(native)
    run(['clang-18','-O1','-g','-fvisibility=hidden','-fno-pie','-mno-sse','-mno-sse2','-mno-mmx','-msoft-float','-mno-red-zone','-emit-llvm','-c',w/'native.c','-o',w/'native.bc'])
    run(['llc-18','-filetype=obj',w/'native.bc','-o',w/'native.o'])
    run([a.pahole,'-j1','--btf_features=encode_force,var,global_var,optimized_func,consistent_func','--btf_encode_detached='+str(w/'native.btf'),w/'native.o'])
    formats.append(dict(function='optional_operation',printf=[dict(index=2,first=0)]))
    (w/'formats.json').write_text(json.dumps(formats))
    base+='NATIVE_FUNCTION(optional_operation, optional_operation, KF_DESTRUCTIVE)\n'
    (w/'base.def').write_text(base)
    for name,fmt,profile,values in variants:
     alltypes=['struct sink *','const char *']+['const char *' if x=='s' else 'unsigned long' for x in profile]
     registers=alltypes[:6];tail=alltypes[6:] or ['unsigned long'];initial=['out','fmt']+values
     code='int candidate_'+name+'(struct sink *out,unsigned long value) {const char *fmt='+json.dumps(fmt)+';\n'
     code+='struct {'+''.join(t+' r'+str(i)+';' for i,t in enumerate(registers))+'} saved;\n'
     code+='struct {'+''.join(t+' t'+str(i)+';' for i,t in enumerate(tail))+'} overflow;\n'
     for i,x in enumerate(initial):code+=('saved.r'+str(i) if i<6 else 'overflow.t'+str(i-6))+'='+x+';\n'
     code+='va_list list;list[0].gp_offset=16;list[0].fp_offset=48;list[0].overflow_arg_area=&overflow;list[0].reg_save_area=&saved;return operation(out,fmt,list);}\n';source+=code
    source+=code.replace('candidate_overflow','candidate_header_read').replace('return operation(out,fmt,list);','int n=operation(out,fmt,list);out->sum+=list[0].gp_offset;return n;')
    source+='''extern void escape(void *);
int dynamic(struct sink *out,const char *text) {const char *fmt="%s";struct {struct sink *out;const char *fmt,*text;} saved={out,fmt,text};unsigned long overflow;va_list list;list[0].gp_offset=16;list[0].fp_offset=48;list[0].overflow_arg_area=&overflow;list[0].reg_save_area=&saved;return operation(out,fmt,list);}
int escaped(struct sink *out) {const char *fmt="literal";struct {struct sink *out;const char *fmt;} saved={out,fmt};unsigned long overflow;va_list list;list[0].gp_offset=16;list[0].fp_offset=48;list[0].overflow_arg_area=&overflow;list[0].reg_save_area=&saved;escape(list);return operation(out,fmt,list);}
'''
    source+='''extern int emit_operation(int,int,struct sink *,const char *,va_list);
int candidate_emit(struct sink *out,unsigned long value) {const char *format="%llu/%llu/%llu";struct {const char *format;unsigned long a,b,c;} saved;saved.format=format;saved.a=value;saved.b=value*17;saved.c=value+3;unsigned long overflow;va_list list;list[0].gp_offset=8;list[0].fp_offset=48;list[0].overflow_arg_area=&overflow;list[0].reg_save_area=&saved;return emit_operation(13,-3,out,format,list);}
'''
    source+='''extern int optional_operation(struct sink *,struct sink *,const char *,va_list);
int candidate_optional(struct sink *out,unsigned long value) {const char *format="%llu";struct {struct sink *out;const char *format;unsigned long value;} saved={out,format,value};unsigned long overflow;va_list list;list[0].gp_offset=16;list[0].fp_offset=48;list[0].overflow_arg_area=&overflow;list[0].reg_save_area=&saved;return optional_operation(0,out,format,list);}
'''
    (w/'source.c').write_text(source)
    run(['clang-18','-O0','-Xclang','-disable-O0-optnone','-g','-fvisibility=hidden','-fno-pie','-emit-llvm','-c',w/'source.c','-o',w/'source.bc'])
    units=w/'units'
    units.mkdir(exist_ok=True)
    run(['opt-18','-passes=mem2reg',w/'source.bc','-o',units/'family.bc'])
    profiles=json.loads(run([a.producer,'inventory',units,w/'formats.json']))
    (w/'profiles.json').write_text(json.dumps(profiles,indent=2))
    eligible=[x for x in profiles if not x['reason']]
    check('local-frame profiles include Linux L, GP overflow and forwarded fixed arguments',len(eligible)==8)
    check('unknown string, escaped list and observable list mutation refused',len(profiles)==11 and all(x['reason'] for x in profiles if x['caller'] in ['dynamic','escaped','candidate_header_read']))
    run([a.producer,w/'native.bc',w/'native.btf',w/'base.def',w/'formats.json',w/'profiles.json',w/'exported.bc',w/'fragment.def',w/'exported.btf',w/'exports.json'])
    asm=run(['llc-18','-filetype=asm',w/'exported.bc','-o','-'])
    check('native entries retain no-FPU target constraints',not any(register in asm for register in ['%xmm','%ymm','%zmm','%mm0','%mm1']))
    (w/'missing-formats.json').write_text('[]')
    run([a.producer,w/'native.bc',w/'native.btf',w/'base.def',w/'missing-formats.json',w/'profiles.json',w/'refused.bc',w/'refused.def',w/'refused.btf',w/'refused.json'])
    check('missing semantic formatter annotation refuses',all(x['status']=='refused' for x in json.loads((w/'refused.json').read_text())))
    (w/'buffer-profile.json').write_text(json.dumps([dict(callee='buffer_operation',format_index=2,list_index=3,profile='w',format='%llu',saved_prefix='2',reason='')]))
    run([a.producer,w/'native.bc',w/'native.btf',w/'base.def',w/'formats.json',w/'buffer-profile.json',w/'buffer-refused.bc',w/'buffer-refused.def',w/'buffer-refused.btf',w/'buffer-refused.json'])
    check('byte-buffer prefix needs its checked span',all(x['status']=='refused' for x in json.loads((w/'buffer-refused.json').read_text())))
    exports=json.loads((w/'exports.json').read_text())
    check('all family interfaces exported',len(exports)==8 and all(x['status']=='exported' for x in exports))
    check('more-than-five values use scalar-only tail',any(x['scalar_tail'] for x in exports))
    full=base+(w/'fragment.def').read_text()
    (w/'full.def').write_text(full)
    def bind(label,definition=full,types=w/'exported.btf',ir=units/'family.bc',expected=0):
     (w/(label+'.def')).write_text(definition);out=w/(label+'.bc');check(label,run([a.consumer,ir,types,w/(label+'.def'),out]).strip()=='bound_calls='+str(expected));return out
    rewritten=bind('eight checked selections',expected=8)
    bind('missing original',definition=(w/'fragment.def').read_text())
    bind('missing entry',definition=base)
    bind('missing real prototype',types=w/'native.btf')
    bind('changed flags',expected=2,definition=full.replace('NATIVE_FUNCTION(operation, operation, KF_DESTRUCTIVE)','NATIVE_FUNCTION(operation, operation, 0)'))
    bind('original custom contract',expected=2,definition=full+'NATIVE_ARG(operation, 0, "arg:untrusted")\n')
    bind('idempotent',ir=rewritten)
    text=run(['llvm-dis-18',rewritten,'-o','-'])
    check('pointers never encoded as integers','ptrtoint' not in text and 'inttoptr' not in text)
    if a.strings and a.nulls:
     run([a.strings,w/'exported.bc',w/'exported.btf',w/'full.def',w/'formats.json',w/'strings.bc',w/'strings.def',w/'strings.btf'])
     string_def=full+(w/'strings.def').read_text();(w/'string-full.def').write_text(string_def)
     (w/'nulls.requests').write_text('__ebpfos_native_string_2_optional_operation 1\n')
     run([a.nulls,w/'strings.bc',w/'string-full.def',w/'nulls.requests',w/'composed-native.bc',w/'nulls.def',w/'strings.btf',w/'composed.btf'])
     composed_def=string_def+(w/'nulls.def').read_text();(w/'composed.def').write_text(composed_def)
     rewritten=w/'composed-calls.bc'
     run([a.consumer,units/'family.bc',w/'composed.btf',w/'composed.def',w/'projected.bc','project'])
     check('string and NULL interfaces compose with the typed list',run([a.consumer,units/'family.bc',w/'composed.btf',w/'composed.def',rewritten,'compose']).strip()=='bound_calls=8')
     # Unknown contract/flag changes on an intermediate interface must not vanish.
     for label,definition in [('intermediate contract',composed_def+'NATIVE_ARG(__ebpfos_native_string_1_operation, 0, "arg:untrusted")\n'),('intermediate flags',composed_def.replace('__ebpfos_native_string_1_operation, KF_DESTRUCTIVE)','__ebpfos_native_string_1_operation, 0)'))]:
      (w/(label+'.def')).write_text(definition)
      check(label,run([a.consumer,w/'projected.bc',w/'composed.btf',w/(label+'.def'),w/(label+'.bc')]).strip()=='bound_calls=2')
     check('composed repeat is unchanged',run([a.consumer,rewritten,w/'composed.btf',w/'composed.def',w/'composed-repeat.bc']).strip()=='bound_calls=0')
     run(['llvm-diff-18',rewritten,w/'composed-repeat.bc'])
     native_input=w/'composed-native.bc'
    else:native_input=w/'exported.bc'
    (w/'driver.c').write_text(common+'''#include <string.h>
extern int operation(struct sink *,const char *,va_list);
static int reference(struct sink *out,const char *format,...) {va_list list;va_start(list,format);int n=operation(out,format,list);va_end(list);return n;}
extern int emit_operation(int,int,struct sink *,const char *,va_list);
extern int candidate_emit(struct sink *,unsigned long);
extern int candidate_optional(struct sink *,unsigned long);
extern int optional_operation(struct sink *,struct sink *,const char *,va_list);
static int reference_optional(struct sink *out,const char *format,...) {va_list list;va_start(list,format);int n=optional_operation(0,out,format,list);va_end(list);return n;}
static struct sink *current_sink;
static int reference_emit(const char *format,...) {va_list list;va_start(list,format);int n=emit_operation(13,-3,current_sink,format,list);va_end(list);return n;}
void escape(void *p) {(void)p;}
'''+''.join('extern int candidate_'+n+'(struct sink *,unsigned long);\n' for n,*_ in variants)+'''int main(void){unsigned long comparisons=0;for(unsigned long i=0;i<4096;i++) {unsigned long value=i*0x9e3779b97f4a7c15ULL;
'''+''.join('{struct sink x,y;memset(&x,0xa5,sizeof(x));x.sum=i*13;y=x;int a=reference(&x,'+json.dumps(fmt)+(' ,'+','.join(values) if values else '')+'),b=candidate_'+n+'(&y,value);if(a!=b || memcmp(&x,&y,sizeof(x)))return 1;++comparisons;}\n' for n,fmt,_,values in variants)+''' {struct sink x,y;memset(&x,0xa5,sizeof(x));x.sum=i*13;y=x;current_sink=&x;int a=reference_emit("%llu/%llu/%llu",(unsigned long long)value,(unsigned long long)(value*17),(unsigned long long)(value+3)),b=candidate_emit(&y,value);if(a!=b || memcmp(&x,&y,sizeof(x)))return 1;++comparisons;} {struct sink x,y;memset(&x,0xa5,sizeof(x));x.sum=i*13;y=x;int a=reference_optional(&x,"%llu",(unsigned long long)value),b=candidate_optional(&y,value);if(a!=b || memcmp(&x,&y,sizeof(x)))return 1;++comparisons;} }printf("formatted lists: %lu complete return/state pairs, 0 differences\\n",comparisons);}
''')
    run(['clang-18','-O2','-flto','-fuse-ld=lld-18','-static','-no-pie',native_input,rewritten,w/'driver.c','-o',w/'family'])
    check('host family diagnostic',run([w/'family']).strip()=='formatted lists: 32768 complete return/state pairs, 0 differences')
    (w/'controls.json').write_text(json.dumps(controls,indent=2))
    print(json.dumps(dict(controls=len(controls),pairs=32768,differences=0)))
