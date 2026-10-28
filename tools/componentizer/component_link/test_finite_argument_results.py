"""Compiled argument/NULL selectors preserve effects and typed source imports."""

from pathlib import Path

import argparse,csv,json,re,subprocess

commands=[]

def run(label,args,fail=False):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True,text=True);(a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(label=label,argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));assert(q.returncode!=0)==fail,(label,q.returncode,q.stderr);return q.stdout

source=r'''
typedef unsigned long u64;struct item{u64 x,y;};
__attribute__((noinline)) struct item *choice(struct item *,struct item *,u64);
__attribute__((noinline)) struct item *forwarded(struct item *p,struct item *q,u64 n){return choice(p,q,n);}
__attribute__((noinline)) struct item *choice(struct item *p,struct item *q,u64 n){if(p)p->x^=n;if(q)q->y+=n;return n&1?p:(n&2?q:0);}
__attribute__((noinline)) struct item *identity(struct item *p){return p;}
__attribute__((noinline)) struct item *identity_effect(struct item *p,u64 n){if(p)p->y^=n;return p;}
__attribute__((noinline)) struct item *none(struct item *p){if(p)p->y++;return 0;}
__attribute__((noinline)) const struct item *readonly(const struct item *p,u64 n){return n?p:0;}
__attribute__((noinline,returns_nonnull)) struct item *nonnull_result(struct item *p){return p;}
struct item global;
struct item *offset(struct item *p){p->x++;return p+1;}
struct item *fixed_global(void){return &global;}
struct item *unknown(u64 x){return (struct item *)x;}
struct item *callback_result(struct item *p){return p;}
struct item *(*callback)(struct item *)=callback_result;
struct item *fixed_registers(struct item *p){return p;}
struct item *native_result(struct item *p) __attribute__((section(".ksyms")));
struct item *native_result(struct item *p){return p;}
__attribute__((address_space(1))) struct item *other_space(__attribute__((address_space(1))) struct item *p){return p;}
u64 observe(u64 n){struct item a={n*17,n^73},b={n+3,n*19};struct item *p=(n&4)?&a:0,*q=(n&8)?&b:p;struct item *r=forwarded(p,q,n);const struct item *s=readonly(q,n&16);struct item *z=none(p);struct item *t=identity_effect(q,n*3);struct item *u=nonnull_result(&a);return a.x^a.y^b.x^b.y^((u64)(r==p)<<7)^((u64)(r==q)<<8)^((u64)(r==0)<<9)^((u64)(s==q)<<10)^((u64)(z==0)<<11)^((u64)(t==q)<<12)^((u64)(u==&a)<<13);}
'''

outputs=[]

indices={}

def metadata(n):return next(l for l in view.splitlines()if l.startswith('!'+str(n)+' = '))

summary=dict(positive=8,excluded=6,negative_imports=4,physical_parameter_guard=True,native_import_preserved=True,idempotent=True,host_pairs=8194,mixed_old_caller_new_provider=True)


def main():
    global a, arm, array, callee, caller, caller_text, count, f, fail, fresh, indices, ir, l, label, line, members, n, name, native_ir, new_scope, p, plugin, provider_text, providers, scope, scope_line, signature, table, text, tool, transport, types, view, view_caller, x
    p=argparse.ArgumentParser()
    for n in ['before','after','linker','units','out']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--previous-linker',type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'source.c').write_text(source)
    run('source',['clang-18','-target','bpf','-O1','-fno-delete-null-pointer-checks','-g','-emit-llvm','-S',a.out/'source.c','-o',a.out/'source.ll'])
    text=(a.out/'source.ll').read_text()
    text,n=re.subn(r'(call[^\n]*@identity_effect\(ptr)([^,]*)',r'\1 returned\2',text)
    assert n==1
    text,count=re.subn(r'(^define[^\n]*@fixed_registers[^\n]*?)( !dbg)',r'\1 "ebpfos.source.callable-registers"\2',text,flags=re.M)
    assert count==1
    (a.out/'input.ll').write_text(text)
    for arm,plugin in [('before',a.before),('after',a.after)]:
     run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-abi-debug,verify',a.out/'input.ll','-o',a.out/(arm+'.bc')]);ir=run(arm+'-ir',['llvm-dis-18',a.out/(arm+'.bc'),'-o','-']);(a.out/(arm+'.ll')).write_text(ir)
     for name in ['forwarded','choice','identity','identity_effect','none','readonly','nonnull_result','fixed_global']:
      line=next(l for l in ir.splitlines()if l.startswith('define ')and'@'+name+'('in l);assert('i32 @'+name+'('in line)==(arm=='after'),(arm,name,line)
     for name in ['offset','unknown','callback_result','fixed_registers','native_result','other_space']:
      line=next(l for l in ir.splitlines()if l.startswith('define ')and'@'+name+'('in l);assert'ptr'in line,(arm,name,line)
     run(arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(arm+'.bc'),'-o',a.out/(arm+'.o')])
    run('repeat',['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-abi-debug,verify',a.out/'after.bc','-o',a.out/'twice.bc'])
    run('repeat-diff',['llvm-diff-18',a.out/'after.bc',a.out/'twice.bc'])
    (a.out/'host.c').write_text('#include <stdio.h>\nextern unsigned long observe(unsigned long);int main(void){for(unsigned long n=0;n<4097;n++)printf("%lu:%lu\\n",n,observe(n*0x9e3779b97f4a7c15UL));}\n')
    for arm in ['before','after']:
     run(arm+'-host',['clang-18','-O2','-Wno-override-module','-target','x86_64-linux-gnu',a.out/(arm+'.bc'),a.out/'host.c','-o',a.out/(arm+'.host')]);outputs.append(run(arm+'-execute',[a.out/(arm+'.host')]))
    assert outputs[0]==outputs[1]
    for arm in ['before','after']:
     run(arm+'-units',[a.units.resolve(),'--input',a.out/(arm+'.bc'),'--out',a.out/(arm+'-units')]);indices[arm]={x['function']:x['id']for x in csv.DictReader(open(a.out/(arm+'-units/functions-0.tsv')),delimiter='\t')}
    providers={n:a.out/'after-units'/(indices['after'][n]+'.bc')for n in ['forwarded','choice','identity','identity_effect','none','readonly','nonnull_result']}
    members=['observe',*providers]
    (a.out/'members').write_text('\n'.join(members)+'\n')
    (a.out/'units.tsv').write_text('function\tunit\nobserve\t'+str((a.out/'before-units'/(indices['before']['observe']+'.bc')).resolve())+'\n'+''.join(n+'\t'+str(f.resolve())+'\n'for n,f in providers.items()))
    run('mixed-link',[a.linker.resolve(),'--compiled-units','--units',a.out/'units.tsv','--members',a.out/'members','--entry','observe','--out',a.out/'mixed.bc','--graph',a.out/'mixed.tsv'])
    run('mixed-verify',['opt-18','-passes=verify',a.out/'mixed.bc','-disable-output'])
    run('mixed-host',['clang-18','-O2','-Wno-override-module','-target','x86_64-linux-gnu',a.out/'mixed.bc',a.out/'host.c','-o',a.out/'mixed.host'])
    assert run('mixed-execute',[a.out/'mixed.host'])==outputs[0]
    (a.out/'one-members').write_text('observe\nforwarded\nchoice\nidentity\nidentity_effect\nnone\nreadonly\nnonnull_result\n')
    callee=run('provider-ir',['llvm-dis-18',providers['choice'],'-o','-'])
    caller=run('caller-ir',['llvm-dis-18',a.out/'before-units'/(indices['before']['observe']+'.bc'),'-o','-'])
    for name,provider_text,caller_text in [('bad-index',re.sub(r'"ebpfos.symbol.results"="[^"]*"','"ebpfos.symbol.results"="A99;"',callee),caller),('missing-description',re.sub(r' "ebpfos.symbol.results"="[^"]*"','',callee),caller),('different-source',callee.replace('size: 128','size: 192'),caller),('native-import',callee,re.sub(r'(^declare[^\n]*@forwarded[^\n]*)$',r'\1 section ".ksyms"',caller,flags=re.M))]:
     (a.out/(name+'-provider.ll')).write_text(provider_text);(a.out/(name+'-caller.ll')).write_text(caller_text);run(name+'-provider',['opt-18','-passes=verify',a.out/(name+'-provider.ll'),'-o',a.out/(name+'-provider.bc')]);run(name+'-caller',['opt-18','-passes=verify',a.out/(name+'-caller.ll'),'-o',a.out/(name+'-caller.bc')]);table='function\tunit\nobserve\t'+str((a.out/(name+'-caller.bc')).resolve())+'\n'+''.join(n+'\t'+str((a.out/(name+'-provider.bc')).resolve()if n=='choice'else f.resolve())+'\n'for n,f in providers.items());(a.out/(name+'.tsv')).write_text(table);run(name+'-link',[a.linker.resolve(),'--compiled-units','--units',a.out/(name+'.tsv'),'--members',a.out/'one-members','--entry','observe','--out',a.out/(name+'.bc'),'--graph',a.out/(name+'-graph.tsv')],fail=name!='native-import')
     if name=='native-import':
      native_ir=run('native-import-ir',['llvm-dis-18',a.out/(name+'.bc'),'-o','-']);assert re.search(r'^declare[^\n]*ptr @forwarded___ebpfos_link_import\(',native_ir,re.M)
    view=run('view-provider-ir',['llvm-dis-18',providers['forwarded'],'-o','-'])
    line=next(l for l in view.splitlines()if l.startswith('define ')and'@forwarded('in l)
    scope=int(re.search(r'!dbg !(\d+)',line)[1])
    scope_line=metadata(scope)
    signature=int(re.search(r' type: !(\d+)',scope_line)[1])
    array=int(re.search(r'types: !(\d+)',metadata(signature))[1])
    types=re.findall(r'!\d+',metadata(array).split(' = ',1)[1])
    fresh=max(map(int,re.findall(r'^!(\d+) =',view,re.M)))+1
    types[1]='!'+str(fresh+1)
    new_scope=scope_line.replace('type: !'+str(signature)+',','type: !'+str(fresh+3)+',')
    assert new_scope!=scope_line
    view=view.replace(scope_line,new_scope)
    transport=re.search(r'!ebpfos.source.transport-abi !(\d+)',line)
    if transport:
     view=view.replace('!ebpfos.source.transport-abi !'+transport[1],'!ebpfos.source.transport-abi !'+str(fresh+4));view+=f'\n!{fresh+4} = !{{!{fresh+3}}}\n'
    view=view+f'\n!{fresh} = !DIBasicType(name: "unsigned char", size: 8, encoding: DW_ATE_unsigned_char)\n!{fresh+1} = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !{fresh}, size: 64)\n!{fresh+2} = !{{'+', '.join(types)+f'}}\n!{fresh+3} = !DISubroutineType(types: !{fresh+2})\n'
    (a.out/'view-provider.ll').write_text(view)
    run('view-provider',['opt-18','-passes=verify',a.out/'view-provider.ll','-o',a.out/'view-provider.bc'])
    view_caller='\n'.join(l.replace(' returned','')if '@identity_effect('in l else l for l in caller.splitlines())+'\n'
    (a.out/'view-caller.ll').write_text(view_caller)
    run('view-caller',['opt-18','-passes=verify',a.out/'view-caller.ll','-o',a.out/'view-caller.bc'])
    (a.out/'view-units.tsv').write_text('function\tunit\nobserve\t'+str((a.out/'view-caller.bc').resolve())+'\n'+''.join(n+'\t'+str((a.out/'view-provider.bc').resolve()if n=='forwarded'else f.resolve())+'\n'for n,f in providers.items()))
    for label,tool,fail in [('view-final',a.linker,True),*([('view-previous',a.previous_linker,False)]if a.previous_linker else[])]:run(label,[tool.resolve(),'--compiled-units','--units',a.out/'view-units.tsv','--members',a.out/'one-members','--entry','observe','--out',a.out/(label+'.bc'),'--graph',a.out/(label+'.tsv')],fail=fail)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)
