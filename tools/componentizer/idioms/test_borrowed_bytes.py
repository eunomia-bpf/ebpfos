#!/usr/bin/env python3
"""A pointer field declares the source access path, never a payload extent."""
import argparse
import csv
import resource
import subprocess
import tempfile
from pathlib import Path


def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool',type=Path,required=True)
    tool=parser.parse_args().tool.resolve()
    cases=(
        ('void_bytes','void *data;','((unsigned char *)r->data)[n]=n;',True,'data'),
        ('char_bytes','unsigned char *data;','r->data[n]=n;',True,'data'),
        ('volatile_store','unsigned char *data;','((volatile unsigned char *)r->data)[n]=n;',True,'data'),
        ('nested','struct { void *data; } cells[2];','((unsigned char *)r->cells[1].data)[n]=n;',True,'cells[1].data'),
        ('integer_pointer','unsigned long *data;','((unsigned char *)r->data)[n]=n;',False,''),
        ('wider_store','void *data;','((unsigned int *)r->data)[n]=n;',False,''),
        ('partial_cell','void *data;','unsigned char *p=*(unsigned char **)((char *)r+1);p[n]=n;',False,''),
        ('union','union { void *data; unsigned long bits; } cell;','((unsigned char *)r->cell.data)[n]=n;',False,''),
        ('volatile_cell','void *volatile data;','((unsigned char *)r->data)[n]=n;',False,''),
        ('atomic_cell','void *data;','unsigned char *p=__atomic_load_n(&r->data,__ATOMIC_ACQUIRE);p[n]=n;',False,''),
        ('function_pointer','void (*data)(void);','((unsigned char *)r->data)[n]=n;',False,''),
        ('integer_address','unsigned long data;','((unsigned char *)r->data)[n]=n;',False,''),
    )
    with tempfile.TemporaryDirectory(prefix='borrowed-bytes-') as directory:
        build=Path(directory)
        for name,members,body,accepted,field in cases:
            declaration='struct record {'+members+'};\n'
            prototype='void write(struct record *r,unsigned long n)'
            (build/'reference.c').write_text(declaration+prototype+'{}\n')
            (build/'source.c').write_text(declaration+prototype+'{'+body+'}\n')
            subprocess.run(['clang-18','-target','bpf','-O1','-g','-c',build/'reference.c','-o',build/'reference.o'],check=True)
            subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',build/'source.c','-o',build/'source.bc'],check=True)
            result=subprocess.run([tool,'--input',build/'source.bc','--out',build/'output.bc',
                '--report',build/'writes.tsv','--btf',build/'reference.o'],capture_output=True,text=True)
            if accepted:
                assert result.returncode==0,(name,result.stderr)
                rows=list(csv.DictReader((build/'writes.tsv').read_text().splitlines(),delimiter='\t'))
                assert len(rows)==1 and rows[0]['type']=='borrowed-bytes' and rows[0]['field']==field,rows
                assert rows[0]['pointer_clear']=='0' and rows[0]['pointer_argument']=='-1',rows
                operations=[]
                for path in ('source.bc','output.bc'):
                    ir=subprocess.check_output(['llvm-dis-18',build/path,'-o','-'],text=True)
                    operations.append([line.strip().split(', !')[0] for line in ir.splitlines()
                        if line.lstrip().startswith(('store ','%')) and any(op in line for op in ('load ptr','store i8','getelementptr'))])
                assert operations[0]==operations[1],(name,operations)
                assert '!ebpfos.source.write.borrowed' in ir,ir
            else:
                assert result.returncode and 'write has no exact argument/extent contract' in result.stderr,(name,result)
            print(name,'PASS',flush=True)


if __name__=='__main__':
    main()
