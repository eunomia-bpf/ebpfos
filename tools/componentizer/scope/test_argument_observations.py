#!/usr/bin/env python3
"""Observe owned A/B object profiles without inventing contracts or proofs."""
import argparse,gzip,hashlib,json,subprocess,tempfile
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool',type=Path,required=True)
    args=parser.parse_args();tool=args.tool.resolve()
    with tempfile.TemporaryDirectory(prefix='scope-owned-contracts-',dir='/var/tmp/ebpfos-p') as directory:
        work=Path(directory);source=work/'contracts.c';ir=work/'contracts.ll'
        source.write_text('''
struct item { unsigned long value; struct item *next; };
#define TAG(x) __attribute__((btf_decl_tag(x)))
unsigned long inferred_read(struct item *p TAG("arg:untrusted")) { return p->value; }
unsigned long explicit_read(struct item *p TAG("arg:untrusted")) { return p->value; }
unsigned long missing_read_marker(struct item *p TAG("arg:untrusted")) { return p->value; }
unsigned long missing_owner_marker(struct item *p TAG("arg:untrusted")) { return p->value; }
unsigned long required(struct item *p TAG("arg:trusted")) { return p->value; }
unsigned long optional(struct item *p TAG("arg:trusted")) { return p ? p->value : 0; }
unsigned long nullable(struct item *p TAG("arg:trusted") TAG("arg:nullable")) { return p->value; }
unsigned long explicit_required(struct item *p TAG("arg:trusted")) { return p->value; }
unsigned long bounded_read(struct item *p TAG("arg:untrusted") TAG("arg:nonnull")) { return p->value; }
unsigned long conditional(struct item *p TAG("arg:trusted"), int flag) { return flag ? p->value : 0; }
unsigned long unused(struct item *p TAG("arg:untrusted")) { return 3; }
unsigned long mismatched(struct item *p TAG("arg:trusted")) { return p->value; }
__attribute__((nodebug)) unsigned long no_debug(struct item *p) { return p->value; }
unsigned long scalar(unsigned long value) { return value+1; }
''')
        subprocess.run(['clang-18','-target','bpf','-O1','-g','-S','-emit-llvm',str(source),'-o',str(ir)],check=True)
        text=ir.read_text()
        all_markers={'inferred_read','bounded_read','unused','missing_owner_marker'}
        owned={'inferred_read','missing_read_marker','required','optional','nullable',
               'bounded_read','conditional','unused','mismatched'}
        for name in sorted(all_markers|owned):
            marker=('"ebpfos.typed.object" ' if name in owned else '')+('"ebpfos.inferred.read.object" ' if name in all_markers else '')
            old='@'+name+'(ptr ';assert text.count(old)==1
            text=text.replace(old,old+marker,1)
        # An erased/repacked physical signature cannot inherit source slots.
        lines=text.splitlines(True)
        for index,line in enumerate(lines):
            if line.startswith('define ') and '@mismatched(' in line:
                closing=line.index(')');lines[index]=line[:closing]+', i64 %extra'+line[closing:]
        ir.write_text(''.join(lines))
        subprocess.run(['opt-18','-passes=verify',str(ir),'-disable-output'],check=True)
        names=['inferred_read','explicit_read','missing_read_marker','missing_owner_marker',
               'required','optional','nullable','explicit_required','bounded_read','conditional',
               'unused','mismatched','no_debug','scalar']
        source_bytes=ir.read_bytes();packed=work/'contracts.ll.gz';packed.write_bytes(gzip.compress(source_bytes,mtime=0))
        before=hashlib.sha256(packed.read_bytes()).hexdigest();manifest=work/'inputs.tsv'
        manifest.write_text(''.join(f'{index}\t{name}\t{packed}\n' for index,name in enumerate(names)))
        files=set(work.iterdir())
        rows=[json.loads(line) for line in subprocess.check_output([str(tool),'--records',str(manifest)],text=True).splitlines()]
        by={row['function']:row for row in rows}
        for name,row in by.items():
            contract=row['scope_argument_contracts']
            if name=='inferred_read':assert contract['options']==['A'],contract
            elif name=='required':assert contract['options']==['B'],contract
            elif name in ('mismatched','no_debug'):assert contract['options'] is None,contract
            else:assert contract['options']==[],(name,contract)
            assert row['verifier_scope_options'] is None and row['scope_record_status']=='absent'
        assert by['required']['scope_argument_contracts']['arguments'][0]['mandatory_source_access']
        assert by['inferred_read']['scope_argument_contracts']['arguments'][0]['record_bytes']==16
        assert by['mismatched']['scope_argument_contracts']['status']=='physical_signature_mismatch'
        assert by['no_debug']['scope_argument_contracts']['status']=='missing_debug_signature'
        assert packed.read_bytes() and hashlib.sha256(packed.read_bytes()).hexdigest()==before
        assert ir.read_bytes()==source_bytes and set(work.iterdir())==files
    print('14 real LLVM controls: owned read/required profiles observed; explicit, missing-marker, nullable, mixed, conditional, unused and erased signatures excluded; no input changes or scope-metadata invention')


if __name__=='__main__':main()
