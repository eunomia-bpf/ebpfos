#!/usr/bin/env python3
"""Native pointer publication adds checked input requirements, never value facts."""
import argparse, json, os, struct, subprocess
from pathlib import Path
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct node { struct node *next; word value; };
struct other { word value; };
struct holder { word pad;struct node *pointer; };
struct node *saved;
struct holder global_holder;
struct other *saved_other;
void plain(struct node *p) { saved=p; }
void embedded(struct node *p) { global_holder.pointer=p; }
void explicit_read(struct node *p __attribute__((btf_decl_tag("arg:untrusted")))) { saved=p; }
word readonly(struct node *p __attribute__((btf_decl_tag("arg:untrusted")))) { return p->value; }
void loaded(struct node *p) { saved=p->next; }
void interior(struct node *p) { saved=p+1; }
void wrong(struct node *p) { saved_other=(struct other *)p; }
void arithmetic(struct node *p) { saved=(struct node *)((word)p+1); }
void qualified(struct node __attribute__((btf_type_tag("user"))) *p) { saved=(struct node *)p; }
void constrained(struct node *p __attribute__((btf_decl_tag("arg:untrusted"),btf_decl_tag("other_requirement")))) { saved=p; }
'''

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['plugin','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,args,env=None):
        args=list(map(str,args));q=subprocess.run(args,capture_output=True,env=env)
        commands.append(dict(argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands))
        (a.out/(label+'.log')).write_bytes(q.stdout+q.stderr);q.check_returncode();return q.stdout.decode()
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    run('native',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'source.bc','-o',a.out/'native.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'native.o').resolve()))
    pipeline=['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-publication-arguments,verify']
    report=json.loads(run('publication',[*pipeline,a.out/'source.bc','-o',a.out/'after.bc'],env))
    assert report['publication_arguments']==3,report
    repeat=json.loads(run('repeat',[*pipeline,a.out/'after.bc','-o',a.out/'repeat.bc'],env));assert repeat['publication_arguments']==0,repeat
    run('equal-bodies',['llvm-diff-18',a.out/'source.bc',a.out/'after.bc'])
    run('after',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'after.bc','-o',a.out/'after.o'])
    types=btf_types(a.out/'after.o');names={i:t['name']for i,t in types.items()if t['kind']==12}
    tags={(names.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0])for t in types.values()if t['kind']==17}
    for name in ['plain','embedded','explicit_read']:
        assert (name,'arg:trusted',0)in tags and(name,'arg:nullable',0)in tags,name
        assert(name,'arg:untrusted',0)not in tags,name
    for name in ['readonly','loaded','interior','wrong','arithmetic','qualified','constrained']:
        assert(name,'arg:trusted',0)not in tags,name
    assert('readonly','arg:untrusted',0)in tags and('constrained','other_requirement',0)in tags
    old=sections((a.out/'native.o').read_bytes())[1];new=sections((a.out/'after.o').read_bytes())[1]
    assert all(data==new[n][1]for n,(header,data)in old.items()if header[2]&4)
    result=dict(functions=10,stricter_publication_inputs=3,excluded_inputs=7,
                source_bodies_and_executable_sections_unchanged=True,idempotent=True,
                caller_values_not_promoted=True)
    (a.out/'checks.json').write_text(json.dumps(result));print(json.dumps(result))

if __name__=='__main__':main()
