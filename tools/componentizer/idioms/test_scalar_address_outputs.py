from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Address observations in scalar outputs retain checked input reads."""
import argparse,json,os,re,subprocess
from pathlib import Path

SOURCE=r'''
typedef unsigned long word;
struct input { word prefix,value; };
struct record { word value; };
enum number { ZERO,ONE };
word full(const struct input *p,word *out) { *out=(word)&p->value;return p->value; }
word narrow(const struct input *p,unsigned *out) { *out=(unsigned)(word)p;return p->value; }
word signed_bits(const struct input *p,long *out) { *out=(long)p;return p->value; }
word enumeration(const struct input *p,enum number *out) { *out=(enum number)(word)p;return p->value; }
word volatile_bits(const struct input *p,volatile word *out) { *out=(word)p;return p->value; }
word subword(const struct input *p,word *out) { ((unsigned *)out)[1]=(unsigned)(word)p;return p->value; }
word optional(const struct input *p,word *out) { if(out)*out=(word)p;return p->value; }
word nonnull_slot(const struct input *p,word *out __attribute__((btf_decl_tag("arg:nonnull")))) { *out=(word)p;return p->value; }
word const_slot(const struct input *p,const word *out) { *(word *)out=(word)p;return p->value; }
word untyped(const struct input *p,void *out) { *(word *)out=(word)p;return p->value; }
word pointer_slot(const struct input *p,void **out) { *(word *)out=(word)p;return p->value; }
word owner(const struct input *p,word *out __attribute__((btf_decl_tag("owner")))) { *out=(word)p;return p->value; }
word untrusted_slot(const struct input *p,word *out __attribute__((btf_decl_tag("arg:untrusted")))) { *out=(word)p;return p->value; }
word record_slot(const struct input *p,struct record *out) { out->value=(word)p;return p->value; }
word negative(const struct input *p,word *out) { out[-1]=(word)p;return p->value; }
word outside(const struct input *p,word *out) { out[1]=(word)p;return p->value; }
word partial_outside(const struct input *p,word *out) { *(word *)((char *)out+1)=(word)p;return p->value; }
word dynamic(const struct input *p,word *out,word n) { out[n]=(word)p;return p->value; }
word atomic(const struct input *p,word *out) { __atomic_store_n(out,(word)p,__ATOMIC_SEQ_CST);return p->value; }
word rebuild(const struct input *p,word *out) { *out=(word)p;return *(word *)((word)p^8); }
extern void unknown(word);
word escape(const struct input *p,word *out) { *out=(word)p;unknown((word)p);return p->value; }
'''

def main():
    parser=argparse.ArgumentParser(__doc__)
    for name in ('plugin','baseline-plugin','packet-plugin','units','btf','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    a=parser.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,args,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
        commands.append(dict(label=label,argv=args,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'native.bc'])
    run('retarget',['opt-18','-mtriple=bpf','-passes=verify',a.out/'native.bc','-o',a.out/'source.bc'])
    positive=('full','narrow','signed_bits','enumeration','volatile_bits','subword','optional','nonnull_slot')
    excluded=('const_slot','untyped','pointer_slot','owner','untrusted_slot','record_slot','negative','outside','partial_outside','dynamic','atomic','rebuild','escape')
    texts={}
    for label,plugin in [('baseline',a.baseline_plugin),('repaired',a.plugin)]:
        run(label,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',a.out/'source.bc','-o',a.out/(label+'.bc')])
        texts[label]=run(label+'-ir',['llvm-dis-18',a.out/(label+'.bc'),'-o','-'])
        for name in (*positive,*excluded):
            body=re.search(r'^define[^\n]*@'+name+r'\(.*?^}',texts[label],re.M|re.S).group()
            assert ('call i64 @__ebpfos_read_' in body)==(label=='repaired' and name in positive),(label,name,body)
            header=body.splitlines()[0]
            assert not re.search(r'\b(?:nonnull|dereferenceable)\b',header),header
    run('repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',a.out/'repaired.bc','-o',a.out/'twice.bc'])
    assert assert_same_ir(a.out/'repaired.bc', a.out/'twice.bc') is None
    # Read replacement must preserve the original output stores, including
    # volatility and the excluded atomic operation.
    original=run('source-ir',['llvm-dis-18',a.out/'source.bc','-o','-'])
    def stores(text):return [re.sub(r'!\d+', '!DI',re.sub(r'%\d+', '%SSA',line.strip())) for line in text.splitlines() if re.match(r'\s*store ',line)]
    assert stores(original)==stores(texts['repaired'])
    for source in ('source','repaired'):
        run(source+'-packet',['opt-18','-load-pass-plugin='+str(a.packet_plugin.resolve()),
            '-passes=ebpfos-scalar-arg-packets,verify',a.out/(source+'.bc'),'-o',a.out/(source+'-packet.bc')])
        packed=run(source+'-packet-ir',['llvm-dis-18',a.out/(source+'-packet.bc'),'-o','-'])
        for name in (*positive,*excluded):
            header=next(line for line in packed.splitlines() if line.startswith('define ') and '@'+name+'(' in line)
            assert ('%scalar_tail' in header)==(name in positive),(source,name,header)
        assert '"ebpfos.scalar-tail"' in packed
    run('prepare',[a.units.resolve(),'--prepare','--input',a.out/'source.bc','--out',a.out/'prepared'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve()))
    run('btf',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
        '-passes=ebpfos-btf-types,verify',a.out/'prepared/linked.bc','-o',a.out/'btf.bc'],env)
    run('btf-packet',['opt-18','-load-pass-plugin='+str(a.packet_plugin.resolve()),
        '-passes=ebpfos-scalar-arg-packets,verify',a.out/'btf.bc','-o',a.out/'btf-packet.bc'])
    packed=run('btf-packet-ir',['llvm-dis-18',a.out/'btf-packet.bc','-o','-'])
    for name in (*positive,*excluded):
        body=re.search(r'^define[^\n]*@'+name+r'\(.*?^}',packed,re.M|re.S).group()
        # BTF recovery may already expose the closed input through the stock
        # untrusted read ABI. Both representations must retain checked reads.
        assert ('call i64 @__ebpfos_read_' in body)==(name in positive),(name,body)
    summary=dict(checked_scalar_outputs=list(positive),excluded_outputs=list(excluded),
        stores_preserved=True,idempotent=True,address_words_before_and_after_reads=True,
        checked_reads_after_btf_recovery=True,llvm_nonnull_added=False,
        stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
