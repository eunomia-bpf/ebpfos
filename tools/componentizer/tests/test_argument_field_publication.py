#!/usr/bin/env python3
"""Source pointer publications impose checked inputs, never stored-value facts."""
import argparse
import gzip
import importlib.util
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

SOURCE=r'''
typedef unsigned long word;
struct item { word value; };
struct other { word value; };
struct slot { struct item *pointer; word value; };
struct nested { struct slot slot; };
struct slot permanent_slot;
void explicit_global(struct item *value __attribute__((btf_decl_tag("arg:untrusted")))){permanent_slot.pointer=value;}
void direct(struct slot *out,struct item *value){out->pointer=value;}
void guarded(struct slot *out,struct item *value){if(out)out->pointer=value;}
void nested(struct nested *out,struct item *value){out->slot.pointer=value;}
void self(struct slot *out,struct slot *value){out->value=(word)value;}
void repeat(struct slot *out,struct item *value){out->pointer=value;out->value=1;}
void observed(struct slot *out,struct item *value){out->pointer=value;if(value)out->value=value->value;}
void annotated(struct slot *out,struct item *value __attribute__((btf_decl_tag("arg:untrusted")))){out->pointer=value;}
void wrong_type(struct slot *out,struct other *value){out->pointer=(struct item *)value;}
void interior(struct slot *out,struct item *value){out->pointer=value+1;}
void indexed(struct slot *out,struct item *value,unsigned n){out[n].pointer=value;}
void atomic_slot(struct slot *out,struct item *value){__atomic_store_n(&out->pointer,value,__ATOMIC_RELEASE);}
void scalar_slot(word *out,struct item *value){*out=(word)value;}
void reader(struct slot *out,struct item *value){out->value=value->value;}
'''


def main():
    p=argparse.ArgumentParser(__doc__)
    for n in ('before','after','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[]
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    spec=importlib.util.spec_from_file_location('fixture_types',Path(__file__).with_name('test_abi_frame_types.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    def run(label,args,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=env)
        commands.append(dict(label=label,argv=args,rc=r.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();assert b'ignoring invalid debug info'not in r.stderr;return r.stdout
    source=a.out/'source.c';source.write_text(SOURCE)
    native=a.out/'native.c';native.write_text(SOURCE.replace('__atomic_store_n(&out->pointer,value,__ATOMIC_RELEASE);','out->pointer=value;'))
    run('native',['clang-18','-O2','-g','-target','bpf','-c',native,'-o',a.out/'native.o'])
    run('source',['clang-18','-O2','-g','-target','bpf','-emit-llvm','-c',source,'-o',a.out/'source.bc'])
    results={};texts={};tags={}
    for arm,plugin in [('before',a.before),('after',a.after)]:
        env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'native.o').resolve()))
        results[arm]=json.loads(run(arm+'-lower',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-btf-native-object-arguments,verify',a.out/'source.bc','-o',a.out/(arm+'.bc')],env))
        texts[arm]=run(arm+'-text',['llvm-dis-18',a.out/(arm+'.bc'),'-o','-']).decode()
        run(arm+'-atomic-isolate',['llvm-extract-18','--func=atomic_slot',a.out/(arm+'.bc'),'-o',a.out/(arm+'-atomic.bc')])
        run(arm+'-emit-filter',['llvm-extract-18','--delete','--func=atomic_slot',a.out/(arm+'.bc'),'-o',a.out/(arm+'-emitted.bc')])
        run(arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(arm+'-emitted.bc'),'-o',a.out/(arm+'.o')])
        types=m.btf_types(a.out/(arm+'.o'));names={id:t['name']for id,t in types.items()if t['kind']==12}
        tags[arm]={(names.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0])for t in types.values()if t['kind']==17}
    assert (a.out/'before-atomic.bc').read_bytes()==(a.out/'after-atomic.bc').read_bytes()
    rows=[]
    for name in ('direct','guarded','nested','repeat','observed','self','annotated','wrong_type','interior','indexed','atomic_slot','scalar_slot','reader'):
        changed=name in ('direct','guarded','nested','repeat','observed')
        before=(name,'arg:trusted',1)in tags['before'];after=(name,'arg:trusted',1)in tags['after']
        assert after==(before or changed),(name,tags)
        if changed:
            assert not before and (name,'arg:nullable',1)in tags['after'],name
        else:
            assert {x for x in tags['before']if x[0]==name}=={x for x in tags['after']if x[0]==name},name
        run(name+'-body',['llvm-diff-18',a.out/'before.bc',a.out/'after.bc',name])
        rows.append(dict(function=name,new_publication=changed,before_trusted=before,after_trusted=after,body_equal=True,executed=False))
    # Link-time strengthening may revise only a compiler-inferred read role.
    # An explicit source untrusted annotation remains an obligation, even
    # when the newly recognized publication would require a stronger input.
    for arm,plugin in [('before',a.before),('after',a.after)]:
        env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'native.o').resolve()))
        run('explicit-publication-'+arm,['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-btf-publication-arguments,verify',a.out/'source.bc','-o',a.out/('explicit-publication-'+arm+'.bc')],env)
    run('explicit-publication-body',['llvm-diff-18',a.out/'explicit-publication-before.bc',a.out/'explicit-publication-after.bc','annotated'])
    explicit=run('explicit-publication-text',['llvm-dis-18',a.out/'explicit-publication-after.bc','-o','-']).decode()
    header=next(l for l in explicit.splitlines()if l.startswith('define ')and '@annotated('in l)
    assert 'ebpfos.typed.object'not in header,header
    rows.append(dict(function='explicit link-time contract',new_publication=False,before_trusted=False,after_trusted=False,body_equal=True,executed=False))
    previous=run('explicit-global-before-text',['llvm-dis-18',a.out/'explicit-publication-before.bc','-o','-']).decode()
    old_header=next(l for l in previous.splitlines()if l.startswith('define ')and '@explicit_global('in l)
    new_header=next(l for l in explicit.splitlines()if l.startswith('define ')and '@explicit_global('in l)
    assert 'ebpfos.typed.object'in old_header and 'ebpfos.typed.object'not in new_header,(old_header,new_header)
    run('explicit-global-body',['llvm-diff-18',a.out/'explicit-publication-before.bc',a.out/'explicit-publication-after.bc','explicit_global'])
    rows.append(dict(function='explicit global source contract',new_publication=False,before_trusted=True,after_trusted=False,body_equal=True,executed=False))
    original=run('inferred-source-text',['llvm-dis-18',a.out/'source.bc','-o','-']).decode()
    header=next(l for l in original.splitlines()if l.startswith('define ')and '@explicit_global('in l)
    assert '%0'in header,header
    # This is an explicitly constructed compiler-intermediate fixture, not a
    # claim that the source annotation itself proves an inferred profile.
    marked=original.replace(header,header.replace('%0','"ebpfos.inferred.read.object" %0',1))
    (a.out/'inferred.ll').write_text(marked)
    run('inferred-publication',['opt-18','-load-pass-plugin='+str(a.after),'-passes=ebpfos-btf-publication-arguments,verify',a.out/'inferred.ll','-o',a.out/'inferred.bc'],env)
    inferred=run('inferred-result-text',['llvm-dis-18',a.out/'inferred.bc','-o','-']).decode()
    header=next(l for l in inferred.splitlines()if l.startswith('define ')and '@explicit_global('in l)
    assert 'ebpfos.typed.object'in header,header
    run('inferred-body',['llvm-diff-18',a.out/'source.bc',a.out/'inferred.bc','explicit_global'])
    rows.append(dict(function='inferred link-time read profile',new_publication=False,before_trusted=True,after_trusted=True,body_equal=True,executed=False))
    # A mismatch in the destination's source layout must supply no profile.
    bad=SOURCE.replace('struct slot { struct item *pointer; word value; };','struct slot { word value; struct item *pointer; };')
    (a.out/'bad.c').write_text(bad);run('bad-source',['clang-18','-O2','-g','-target','bpf','-emit-llvm','-c',a.out/'bad.c','-o',a.out/'bad.bc'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'native.o').resolve()))
    for arm,plugin in [('before',a.before),('after',a.after)]:
        run('bad-'+arm,['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-btf-native-object-arguments,verify',a.out/'bad.bc','-o',a.out/('bad-'+arm+'.bc')],env)
    run('bad-equal',['llvm-diff-18',a.out/'bad-before.bc',a.out/'bad-after.bc'])
    rows.append(dict(function='mismatching destination',new_publication=False,before_trusted=False,after_trusted=False,body_equal=True,executed=False))
    (a.out/'summary.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))

if __name__=='__main__':main()
