#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Bound allocation consumers, with loaded/unknown addresses left untouched."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--baseline',action='store_true')
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True)
        commands.append(dict(argv=argv,rc=r.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2))
        (out/(label+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode();return r.stdout.decode()
    schema='''struct item {unsigned long value;void *next;};
struct other {unsigned long value;void *next;};
struct root {unsigned long prefix;struct item member;struct item *loaded;};
struct __percpu_layout {unsigned long prefix;struct item member;};
struct root state;
struct root second_state;
struct root init_state __attribute__((section(".init.data")));
struct __percpu_layout __percpu_area __attribute__((section(".data..percpu")));
__attribute__((btf_decl_tag("bpf_kfunc"))) long consume(struct item *p){return p->value;}
__attribute__((btf_decl_tag("bpf_kfunc"))) long whole(struct root *p){return p->prefix;}
__attribute__((btf_decl_tag("bpf_kfunc"))) long different(struct other *p){return p->value;}
__attribute__((btf_decl_tag("bpf_kfunc"),btf_decl_tag("context_acquire:p"))) void lock(struct item *p){p->value++;}
'''
    (out/'image.c').write_text(schema)
    run('image',['clang-18','-target','bpf','-O0','-g','-c',out/'image.c','-o',out/'image.o'])
    # Supply the linked DATASEC extent that a relocatable BPF host fixture
    # leaves zero. This image is metadata-only and never loaded or executed.
    image=out/'image.o';types=btf_types(image);raw=bytearray(sections(image.read_bytes())[1]['.BTF'][1])
    _,_,_,header,toff,tlen,soff,_=struct.unpack_from('<HBBIIIII',raw)
    from test_elf_types import FIXED,VARIABLE
    lockproto=next(x['target']for x in types.values()if x['kind']==12 and x['name']=='lock')
    pname=raw[header+soff:].find(b'p\0');assert pname>=0
    at=header+toff;ident=1
    while at<header+toff+tlen:
        _,info,target=struct.unpack_from('<III',raw,at);kind=(info>>24)&31;count=info&65535
        # Clang's BPF fixture omits unused prototype names. Restore the
        # schema's explicit formal p so the context expression composes.
        if ident==lockproto:struct.pack_into('<I',raw,at+12,pname)
        if kind==15 and types[ident]['name']=='.data..percpu':
            var,offset,size=struct.unpack_from('<III',raw,at+12);assert count==1 and not offset
            extent=types[types[var]['target']]['target'];struct.pack_into('<I',raw,at+8,extent)
        at+=12+FIXED[kind]*(count if kind in VARIABLE else 1);ident+=1
    (out/'image.btf').write_bytes(raw)
    run('image-btf',['llvm-objcopy-18','--update-section',str('.BTF='+str(out/'image.btf')),image])
    types=btf_types(image);lookup={(x['kind'],x['name']):i for i,x in types.items()}
    cpuvar=lookup[(14,'__percpu_area')];cpuroot=types[cpuvar]['target'];cpubytes=types[cpuroot]['target']
    declarations=schema[:schema.index('__attribute__((btf_decl_tag("bpf_kfunc")))')]+'''long consume(struct item *p);long whole(struct root *p);long different(struct other *p);void lock(struct item *p);
'''
    cases=[
        ('global_whole','return whole(&state);',True),
        ('global_member','return consume(&state.member);',True),
        ('selected_whole','return whole(n ? &state : &second_state);',True),
        ('selected_member','return consume(n ? &state.member : &second_state.member);',True),
        ('selected_member_after','return consume(&(n ? &state : &second_state)->member);',True),
        ('selected_context','lock(n ? &state.member : &second_state.member);return 0;',True),
        ('selected_loaded','return consume(n ? &state.member : state.loaded);',False),
        ('selected_null','return consume(n ? &state.member : 0);',False),
        ('selected_integer','return consume(n ? &state.member : (struct item *)17);',False),
        ('selected_init','return consume(n ? &state.member : &init_state.member);',False),
        ('selected_other_nominal','return different((struct other *)(n ? &state.member : &second_state.member));',False),
        ('selected_variable_offset','return consume((struct item *)((char *)(n ? &state : &second_state)+(n&8)));',False),

        ('context_member','lock(&state.member);return 0;',True),
        ('current_cpu','struct __percpu_layout *p=((void *(*)(void *))154)(&__percpu_area);return consume(&p->member);',True),
        ('remote_cpu','struct __percpu_layout *p=((void *(*)(void *,unsigned))153)(&__percpu_area,(unsigned)n);return p ? consume(&p->member) : 0;',True),
        ('loaded_pointer','return consume(state.loaded);',False),
        ('dynamic_offset','return consume((struct item *)((char *)&state+n));',False),
        ('other_nominal','return different((struct other *)&state.member);',False),
        ('init_lifetime','return consume(&init_state.member);',False),
        ('changed_cpu_extent','struct __percpu_layout *p=((void *(*)(void *))154)(&__percpu_area);return consume(&p->member);',False),
    ]
    results=[]
    for label,body,expected in cases:
        if a.baseline and label.startswith('selected_'):expected=False
        folder=out/label;folder.mkdir(exist_ok=True);(folder/'source.c').write_text(declarations+'long caller(unsigned long n){'+body+'}\n')
        run(label+'-source',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',folder/'source.c','-o',folder/'source.bc'])
        text=run(label+'-dis',['llvm-dis-18',folder/'source.bc','-o','-']);metadata=[]
        nextid=max(map(int,re.findall(r'^!(\d+) =',text,re.M)))+1
        for name in ['state','second_state','init_state','__percpu_area']:
            match=re.search(r'^@'+name+r' =.*$',text,re.M)
            if not match:continue
            line=match[0];line=re.sub(r' = .*?global .*?(?=, (?:section|align))',' = external global %struct.'+('__percpu_layout'if name=='__percpu_area'else'root'),line)
            line=re.sub(r', section "[^"]*"','',line);line=line.replace(', align',', section ".ksyms", align')
            if name=='__percpu_area':
                line+=f', !ebpfos.percpu.symbol !{nextid}, !ebpfos.percpu.area.root !{nextid+1}'
                metadata += [f'!{nextid} = !{{i32 {cpuvar}, i32 {cpuroot}}}',f'!{nextid+1} = !{{i32 {cpubytes+(1 if label=="changed_cpu_extent"else 0)}}}'];nextid+=2
            text=text[:match.start()]+line+text[match.end():]
        for name in ['consume','whole','different','lock']:
            fid=lookup[(12,name)];proto=types[fid]['target'];tag=nextid;nextid+=1
            metadata.append(f'!{tag} = !{{!"{name}", !"{name}", i32 {fid}, i32 {proto}}}')
            text=re.sub(r'^(declare .*@'+name+r'\([^\n]*?)$',lambda m:m[0].replace('declare ',f'declare !ebpfos.native.entry !{tag} ',1)+' section ".ksyms"',text,flags=re.M)
            text=re.sub(r'^([^\n]*call [^\n]*@'+name+r'\([^\n]*)$',lambda m:m[0]+f', !ebpfos.native.entry !{tag}',text,flags=re.M)
        source=folder/'before.ll';source.write_text(text+'\n'+'\n'.join(metadata)+'\n');before=hashlib.sha256(source.read_bytes()).hexdigest()
        output=run(label+'-tool',[a.tool.resolve(),source,image,folder/'after.bc'])
        count=int(re.search(r'calls=(\d+)',output)[1]);assert bool(count)==expected,(label,output)
        after=run(label+'-after',['llvm-dis-18',folder/'after.bc','-o','-'])
        if expected:assert re.search(r'define linkonce_odr .*@__ebpfos_native_member_',after),label
        if label in ('context_member','selected_context') and expected:assert '!"context_acquire:p"'in after and 'name: "p", arg: 1'in after
        repeat=run(label+'-repeat',[a.tool.resolve(),folder/'after.bc',image,folder/'repeat.bc']);assert 'calls=0'in repeat
        assert hashlib.sha256(source.read_bytes()).hexdigest()==before
        results.append(dict(case=label,changed_calls=count,expected=expected,source_unchanged=True))
    (out/'summary.json').write_text(json.dumps(results,indent=2));print('BOUND_OBJECT_CONSUMERS cases='+str(len(results))+' idempotent=1')


if __name__=='__main__':main()
