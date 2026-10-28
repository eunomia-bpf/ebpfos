#!/usr/bin/env python3
"""Native pointer publication adds checked input requirements, never value facts."""
import argparse, json, os, struct, subprocess
from pathlib import Path
from tools.componentizer.tests.test_abi_frame_types import btf_types
from tools.componentizer.tests.test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct node { struct node *next; word value; };
struct other { word value; };
struct holder { word pad;struct node *pointer; };
struct node *saved;
struct holder global_holder;
struct other *saved_other;
extern struct node *produce(void);
void plain(struct node *p) { saved=p; }
void embedded(struct node *p) { global_holder.pointer=p; }
void producing(struct node *p) { produce(); saved=p; }
struct node *returning(struct node *p) { saved=p; return p; }
void producing_wrong(struct node *p) { produce(); saved_other=(struct other *)p; }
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
    p.add_argument('--before',type=Path)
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
    assert report['publication_arguments']==4,report
    repeat=json.loads(run('repeat',[*pipeline,a.out/'after.bc','-o',a.out/'repeat.bc'],env));assert repeat['publication_arguments']==0,repeat
    run('equal-bodies',['llvm-diff-18',a.out/'source.bc',a.out/'after.bc'])
    run('after',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'after.bc','-o',a.out/'after.o'])
    types=btf_types(a.out/'after.o');names={i:t['name']for i,t in types.items()if t['kind']==12}
    tags={(names.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0])for t in types.values()if t['kind']==17}
    for name in ['plain','embedded','producing','returning']:
        assert (name,'arg:trusted',0)in tags and(name,'arg:nullable',0)in tags,name
        assert(name,'arg:untrusted',0)not in tags,name
    for name in ['explicit_read','readonly','loaded','interior','wrong','arithmetic','qualified','constrained','producing_wrong']:
        assert(name,'arg:trusted',0)not in tags,name
    assert('explicit_read','arg:untrusted',0)in tags
    assert('readonly','arg:untrusted',0)in tags and('constrained','other_requirement',0)in tags
    old=sections((a.out/'native.o').read_bytes())[1];new=sections((a.out/'after.o').read_bytes())[1]
    assert all(data==new[n][1]for n,(header,data)in old.items()if header[2]&4)
    if a.before:
        previous=json.loads(run('before',['opt-18','-load-pass-plugin='+str(a.before.resolve()),
            '-passes=ebpfos-btf-publication-arguments,verify',a.out/'source.bc','-o',a.out/'before.bc'],env))
        assert previous['publication_arguments']==2,previous
        run('before-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'before.bc','-o',a.out/'before.o'])
        kinds=btf_types(a.out/'before.o');names={i:t['name']for i,t in kinds.items()if t['kind']==12}
        before={(names.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0])for t in kinds.values()if t['kind']==17}
        assert before<=tags
        assert tags-before=={(name,tag,0)for name in ['producing','returning']for tag in ['arg:trusted','arg:nullable']}
        previous_sections=sections((a.out/'before.o').read_bytes())[1]
        assert all(data==previous_sections[n][1]for n,(header,data)in new.items()if header[2]&4)
    result=dict(functions=13,stricter_publication_inputs=4,excluded_inputs=9,
                source_bodies_and_executable_sections_unchanged=True,idempotent=True,
                caller_values_not_promoted=True,paired_before=bool(a.before))
    (a.out/'checks.json').write_text(json.dumps(result));print(json.dumps(result))
