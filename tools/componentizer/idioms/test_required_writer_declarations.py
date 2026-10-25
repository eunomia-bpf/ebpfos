#!/usr/bin/env python3
"""Retained writer requirements survive extraction without granting effects."""
import argparse,csv,json,os,re,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct child { word value; };
struct outer { void *unused; struct child child; word tail; };
struct pointer_slot { void *value; };
struct qualified { const struct child child; };
struct tagged { struct child child __attribute__((btf_decl_tag("owner"))); };
struct mixed { word value; struct child *link; };
struct mixed_outer { word guard; struct mixed item[2]; word tail; };
struct wrong_mixed { struct child *link; word value; };
struct const_mixed { const struct mixed item; };
struct owned_mixed { struct mixed item __attribute__((btf_decl_tag("owner"))); };
__attribute__((noinline)) void mixed_writer(struct mixed *p,word n) { p->value=n;p->link=0; }
void mixed_forward(struct mixed *p,word n) { mixed_writer(p,n); }
void mixed_member(struct mixed_outer *p,word n) { mixed_writer(&p->item[0],n); }
void mixed_element(struct mixed_outer *p,word n) { mixed_writer(&p->item[1],n); }
void mixed_wrong(struct wrong_mixed *p,word n) { mixed_writer((struct mixed *)p,n); }
void mixed_const(struct const_mixed *p,word n) { mixed_writer((struct mixed *)&p->item,n); }
void mixed_owned(struct owned_mixed *p,word n) { mixed_writer(&p->item,n); }
void mixed_offset(struct mixed *p,word n) { mixed_writer((struct mixed *)((char *)p+8),n); }
void mixed_optional(struct mixed *p,word n) { if(p)mixed_writer(p,n); }
__attribute__((noinline)) word mixed_reader(const struct mixed *p) {
    return p->value ^ (p->link ? p->link->value : 0);
}
word mixed_read_writer(struct mixed *p,word n) { p->value=n;return mixed_reader(p); }
word mixed_read_member(struct mixed_outer *p,word n) { p->guard=n;return mixed_reader(&p->item[0]); }
word mixed_read_element(struct mixed_outer *p,word n) { p->guard=n;return mixed_reader(&p->item[1]); }
word mixed_reader_only(struct mixed *p) { return mixed_reader(p); }
word mixed_read_wrong(struct wrong_mixed *p,word n) { p->value=n;return mixed_reader((struct mixed *)p); }
word mixed_read_const(struct const_mixed *p,word n) { ((struct mixed *)&p->item)->value=n;return mixed_reader(&p->item); }
word mixed_read_owned(struct owned_mixed *p,word n) { p->item.value=n;return mixed_reader(&p->item); }
__attribute__((noinline)) word changed_reader(const struct mixed *p,word n) {
    ((struct mixed *)p)->value=n;return p->value;
}
word mixed_changed_reader(struct mixed *p,word n) { p->value=n;return changed_reader(p,n); }
struct child *saved;
extern void unavailable(word *p,word n);
__attribute__((noinline)) void scalar_writer(word *p,word n) { if(n&1)*p=n; }
__attribute__((noinline)) void record_writer(struct child *p,word n) { if(n&1)p->value=n; }
__attribute__((noinline)) void nullable_writer(struct child *p,word n) { if(p)p->value=n; }
void scalar_forward(word *p,word n) { scalar_writer(p,n); }
void record_forward(struct child *p,word n) { record_writer(p,n); }
void member_scalar(struct outer *p,word n) { scalar_writer(&p->tail,n); }
void member_record(struct outer *p,word n) { record_writer(&p->child,n); }
void pointer_bytes(struct pointer_slot *p,word n) { scalar_writer((word *)&p->value,n); }
void const_member(struct qualified *p,word n) { record_writer((struct child *)&p->child,n); }
void tagged_member(struct tagged *p,word n) { record_writer(&p->child,n); }
void oversized(struct child *p,word n) { record_writer((struct child *)((char *)p+4),n); }
void scalar_interior(word *p,word n) { scalar_writer((word *)((char *)p+1),n); }
void optional(struct child *p,word n) { if(p)record_writer(p,n); }
void optional_callee(struct child *p,word n) { nullable_writer(p,n); }
void unknown(word *p,word n) { unavailable(p,n); }
void escape(struct child *p,word n) { saved=p; record_writer(p,n); }
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--units',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,args,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
        commands.append(dict(argv=args,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
    root=Path(__file__).resolve().parents[1]
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs',
                                  '--libs','core','analysis','irreader','bitwriter','transformutils'],text=True).split()
    run('helper-build',['clang++-18',*flags,'-std=c++17','-O2',root/'idioms/writer_unit_test.cpp',
                        '-I'+str(root.parents[1]/'kernel/tools/lib'),'-l:libbpf.so.1',
                        '-lelf','-lz','-lzstd','-o',a.out/'helper'])
    run('source-layout-enums',[a.out.resolve()/'helper','source-layout'])
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-fno-delete-null-pointer-checks',
                  '-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
    run('image',['clang-18','-target','bpf','-g','-c',a.out/'unrelated.c','-o',a.out/'image.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    accepted=('scalar_forward','record_forward','member_scalar','member_record')
    excluded=('pointer_bytes','const_member','tagged_member','oversized','scalar_interior',
              'optional','optional_callee','unknown','escape')
    for name in (*accepted,*excluded):
        directory=a.out/name;directory.mkdir(exist_ok=True)
        run(name+'-split',[a.out.resolve()/'helper','split',a.out/'source.bc',name,
                           directory/'full.bc',directory/'unit.bc'])
        run(name+'-typed',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
                           '-passes=ebpfos-btf-types,verify',directory/'unit.bc','-o',directory/'typed.bc'],env)
        for stem in ('unit','typed'):
            run(name+'-'+stem+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
                                        directory/(stem+'.bc'),'-o',directory/(stem+'.o')])
        run(name+'-instructions',['llvm-diff-18',directory/'unit.bc',directory/'typed.bc'])
        before=sections((directory/'unit.o').read_bytes())[1]
        after=sections((directory/'typed.o').read_bytes())[1]
        assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
        types=btf_types(directory/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
        tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
        assert ((functions[name],'arg:nonnull',0) in tags)==(name in accepted),name
        ir=run(name+'-ir',['llvm-dis-18',directory/'typed.bc','-o','-'])
        definition=next(line for line in ir.splitlines() if line.startswith('define ') and '@'+name+'(' in line)
        assert 'nonnull' not in definition and 'dereferenceable' not in definition,definition
    # Use production whole-image extraction for mixed records. Strip only the
    # caller's descriptor to reproduce the observed missing-caller-contract
    # case; the original callee requirement and source declaration remain.
    run('prepare',[a.units.resolve(),'--prepare','--input',a.out/'source.bc','--out',a.out/'prepared'])
    run('inventory',[a.units.resolve(),'--inventory','--input',a.out/'prepared/linked.bc','--out',a.out/'inventory'])
    inventory=list(csv.DictReader((a.out/'inventory/functions-0.tsv').open(),delimiter='\t'))
    mixed_accepted=('mixed_forward','mixed_member','mixed_element',
                    'mixed_read_writer','mixed_read_member','mixed_read_element')
    mixed_excluded=('mixed_wrong','mixed_const','mixed_owned','mixed_offset','mixed_optional',
                    'mixed_reader_only','mixed_read_wrong','mixed_read_const','mixed_read_owned',
                    'mixed_changed_reader')
    for name in (*mixed_accepted,*mixed_excluded):
        directory=a.out/name;directory.mkdir(exist_ok=True);row=next(r for r in inventory if r['function']==name)
        run(name+'-extract',[a.units.resolve(),'--input',a.out/'prepared/linked.bc','--start',row['id'],'--count',1,'--out',directory])
        text=run(name+'-disassemble',['llvm-dis-18',directory/(row['id']+'.bc'),'-o','-'])
        text=re.sub(r'(^define [^\n]*@'+name+r'\([^\n]*)',lambda m:re.sub(r' "ebpfos.record.writer.extent"="[0-9]+"','',m[0]),text,flags=re.M)
        (directory/'unit.ll').write_text(text)
        run(name+'-typed',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',directory/'unit.ll','-o',directory/'typed.bc'],env)
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',directory/'typed.bc','-o',directory/'typed.o'])
        types=btf_types(directory/'typed.o');function=next(i for i,t in types.items() if t['kind']==12 and t['name']==name)
        assert any(t['kind']==17 and t['target']==function and t['name']=='arg:nonnull' for t in types.values())==(name in mixed_accepted),name
        run(name+'-instructions',['llvm-diff-18',directory/'unit.ll',directory/'typed.bc'])
    # A declaration must retain both the complete read profile and the exact
    # source view. Const alone cannot describe an unavailable body's behavior.
    text=(a.out/'mixed_read_writer/unit.ll').read_text()
    reader_variants={
        'missing_read_profile':text.replace('"ebpfos.read.graph"="read"',''),
        'wrong_read_profile':text.replace('"ebpfos.read.graph"="read"','"ebpfos.read.graph"="write"'),
        'missing_read_source':re.sub(r'^(declare) !dbg ![0-9]+([^\n]*@mixed_reader)',r'\1\2',text,flags=re.M),
        'interposable_reader':re.sub(r'(declare[^\n]*?) dso_local ([^\n]*@mixed_reader)',r'\1 extern_weak \2',text)}
    for name,text in reader_variants.items():
        (a.out/(name+'.ll')).write_text(text)
        run(name+'-typed',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(name+'.ll'),'-o',a.out/(name+'.bc')],env)
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(name+'.bc'),'-o',a.out/(name+'.o')])
        types=btf_types(a.out/(name+'.o'));function=next(i for i,t in types.items() if t['kind']==12 and t['name']=='mixed_read_writer')
        assert not any(t['kind']==17 and t['target']==function and t['name']=='arg:nonnull' for t in types.values()),name
    # An extent alone must not reinterpret pointer storage as a mixed record.
    text=(a.out/'mixed_forward/unit.ll').read_text()
    variants_mixed={'missing_source':re.sub(r'^(declare) !dbg ![0-9]+([^\n]*@mixed_writer)',r'\1\2',text,flags=re.M),
                    'wrong_record_extent':text.replace('"ebpfos.record.writer.extent"="16"','"ebpfos.record.writer.extent"="15"')}
    # Extraction clones the same named layout. A qualifier change in just
    # one clone must still refuse forwarding that storage to the writer.
    maximum=max(map(int,re.findall(r'^!([0-9]+) =',text,re.M)))+1
    line=next(l for l in text.splitlines() if 'DIDerivedType(tag: DW_TAG_member, name: "link"' in l)
    annotated=text.replace(line,line[:-1]+', annotations: !'+str(maximum)+')')
    annotated+='\n!'+str(maximum)+' = !{!'+str(maximum+1)+'}\n!'+str(maximum+1)+' = !{!"btf_decl_tag", !"owner"}\n'
    variants_mixed['changed_field_annotation']=annotated
    scalar=next(l for l in text.splitlines() if 'DIDerivedType(tag: DW_TAG_member, name: "value"' in l)
    source_id=int(re.search(r'baseType: !([0-9]+)',scalar)[1])
    alias=next(l for l in text.splitlines() if l.startswith('!'+str(source_id)+' = '))
    aliased=text.replace(scalar,re.sub(r'baseType: ![0-9]+','baseType: !'+str(maximum),scalar))
    aliased+='\n'+alias.replace('!'+str(source_id)+' = ','!'+str(maximum)+' = ',1)[:-1]+', annotations: !'+str(maximum+1)+')\n'
    aliased+='!'+str(maximum+1)+' = !{!'+str(maximum+2)+'}\n!'+str(maximum+2)+' = !{!"btf_decl_tag", !"owner"}\n'
    variants_mixed['changed_typedef_annotation']=aliased
    pointer_id=int(re.search(r'baseType: !([0-9]+)',line)[1])
    pointer=next(l for l in text.splitlines() if l.startswith('!'+str(pointer_id)+' = '))
    foreign=text.replace(line,re.sub(r'baseType: ![0-9]+','baseType: !'+str(maximum),line))
    foreign+='\n'+pointer.replace('!'+str(pointer_id)+' = ','!'+str(maximum)+' = ',1)[:-1]+', dwarfAddressSpace: 1)\n'
    variants_mixed['changed_address_space']=foreign
    for name,text in variants_mixed.items():
        (a.out/(name+'.ll')).write_text(text)
        run(name+'-typed',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(name+'.ll'),'-o',a.out/(name+'.bc')],env)
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(name+'.bc'),'-o',a.out/(name+'.o')])
        types=btf_types(a.out/(name+'.o'));function=next(i for i,t in types.items() if t['kind']==12 and t['name']=='mixed_forward')
        assert not any(t['kind']==17 and t['target']==function and t['name']=='arg:nonnull' for t in types.values()),name
    # Malformed/inconsistent extents and interposable declarations supply none.
    unit=run('extent-source',['llvm-dis-18',a.out/'scalar_forward/unit.bc','-o','-'])
    assert '"ebpfos.scalar.writer.extent"="8"' in unit
    variants={'zero':unit.replace('"ebpfos.scalar.writer.extent"="8"','"ebpfos.scalar.writer.extent"="0"'),
              'wrong':unit.replace('"ebpfos.scalar.writer.extent"="8"','"ebpfos.scalar.writer.extent"="7"'),
              'overflow':unit.replace('"ebpfos.scalar.writer.extent"="8"','"ebpfos.scalar.writer.extent"="18446744073709551616"'),
              'conflict':unit.replace('"ebpfos.scalar.writer.extent"="8"','"ebpfos.scalar.writer.extent"="8" "ebpfos.record.writer.extent"="4"'),
              'interposable':unit.replace('declare dso_local','declare extern_weak')}
    for name,ir in variants.items():
        (a.out/(name+'.ll')).write_text(ir)
        run(name+'-variant',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
                            '-passes=ebpfos-btf-types,verify',a.out/(name+'.ll'),'-o',a.out/(name+'.bc')],env)
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(name+'.bc'),'-o',a.out/(name+'.o')])
        types=btf_types(a.out/(name+'.o'));function=next(i for i,t in types.items() if t['kind']==12 and t['name']=='scalar_forward')
        assert not any(t['kind']==17 and t['target']==function and t['name']=='arg:nonnull' for t in types.values()),name
    summary=dict(contracts=len(accepted),mixed_record_contracts=len(mixed_accepted),excluded_mixed_views=len(mixed_excluded),excluded_reader_descriptors=len(reader_variants),excluded_mixed_descriptors=len(variants_mixed),enum_serialization_width_checks=4,excluded_views=len(excluded),excluded_descriptors=len(variants),
                 original_instructions_and_executable_bytes_retained=True,llvm_nonnull_added=False,
                 stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
