#!/usr/bin/env python3
"""Source-write controls for bounded subobject borrows and numeric zero storage."""
import argparse
import csv
import resource
import subprocess
import tempfile
from pathlib import Path

PREFIX = '''struct link { struct link *next,*prev; };
struct other { struct other *next,*prev; };
struct record { union { unsigned int bits; struct { unsigned short low,high; }; } state;
struct link head,items[2]; struct other *other; };
'''
CASES = {
    'self': ('r->head.next=&r->head; r->head.prev=&r->head;', [('head.next',8),('head.prev',8)]),
    'array': ('r->head.next=&r->items[1];', [('head.next',40)]),
    'byte_projection': ('r->head.next=(struct link *)((char *)r+8);', [('head.next',8)]),
    'middle': ('r->head.next=(struct link *)((char *)&r->head+1);', None),
    'one_past': ('r->head.next=r->items+2;', None),
    'adjacent': ('r->head.next=(struct link *)(r+1);', None),
    'negative': ('r->head.next=(struct link *)(r-1);', None),
    'dynamic': ('r->head.next=&r->items[x];', None),
    'wrong_pointee': ('r->other=(struct other *)&r->head;', None),
    'wrong_root': ('r->head.next=(struct link *)r;', None),
}
UNIONS = {
    'zero': ('unsigned int bits; struct { unsigned short low,high; };', 'r->u.bits=0;', True),
    'bitfield_zero': ('unsigned int bits; struct { unsigned int a:3,b:29; };', 'r->u.bits=0;', True),
    'array_zero': ('unsigned long bits; unsigned short values[4];', 'r->u.bits=0;', True),
    'nonzero': ('unsigned int bits,other;', 'r->u.bits=1;', False),
    'partial': ('unsigned int bits; unsigned short half;', 'r->u.half=0;', False),
    'pointer': ('unsigned long bits; void *pointer;', 'r->u.bits=0;', False),
    'nested_pointer': ('unsigned long bits; struct { void *pointer; } nested;', 'r->u.bits=0;', False),
    'atomic': ('unsigned int bits,other;', '__atomic_store_n(&r->u.bits,0,__ATOMIC_RELEASE);', False),
}


def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool',type=Path,required=True)
    tool=parser.parse_args().tool.resolve()
    with tempfile.TemporaryDirectory(prefix='write-subobjects-') as directory:
        build=Path(directory)

        def check(prefix,body):
            signature='void write(struct record *r,unsigned long x)'
            (build/'reference.c').write_text(prefix+signature+'{}\n')
            (build/'source.c').write_text(prefix+signature+'{'+body+'}\n')
            subprocess.run(['clang-18','-target','bpf','-O1','-g','-c',build/'reference.c',
                '-o',build/'reference.o'],check=True)
            subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',build/'source.c',
                '-o',build/'source.bc'],check=True)
            result=subprocess.run([tool,'--input',build/'source.bc','--out',build/'output.bc',
                '--report',build/'writes.tsv','--btf',build/'reference.o'],capture_output=True,text=True)
            if not result.returncode:
                # Retaining the source store, pointer SSA and volatility is
                # essential; metadata cannot stand in for a checked pointer.
                stores=[]
                for path in ('source.bc','output.bc'):
                    ir=subprocess.check_output(['llvm-dis-18',build/path,'-o','-'],text=True)
                    stores.append([line.strip().split(', !dbg')[0] for line in ir.splitlines()
                        if line.lstrip().startswith('store ')])
                assert stores[0]==stores[1],stores
            return result,list(csv.DictReader((build/'writes.tsv').read_text().splitlines(),delimiter='\t'))

        for name,(body,expected) in CASES.items():
            result,rows=check(PREFIX,body)
            if expected is None:
                assert result.returncode and 'non-scalar write needs a separate contract' in result.stderr,(name,result)
            else:
                assert not result.returncode,(name,result.stderr)
                assert [(r['field'],int(r['pointer_offset'])) for r in rows]==expected,(name,rows)
                assert all(r['pointer_argument']=='0' and r['pointer_clear']=='0' for r in rows)
                ir=subprocess.check_output(['llvm-dis-18',build/'output.bc','-o','-'],text=True)
                assert '!"head.next", i64 8, i64 8, i64 0, i64 0, i64 '+str(expected[0][1]) in ir,ir
            print(name,'PASS',flush=True)
        for name,(members,body,allowed) in UNIONS.items():
            result,rows=check('struct record { union {'+members+'} u; };\n',body)
            if allowed:
                assert not result.returncode,(name,result.stderr)
                assert len(rows)==1 and rows[0]['field']=='u.<zero-storage>' and rows[0]['atomic']=='0',rows
                assert 'pointer_offset' not in rows[0],rows
            else:
                assert result.returncode and 'write is not an exact scalar BTF field' in result.stderr,(name,result)
            print(name,'PASS',flush=True)


if __name__=='__main__':
    main()
