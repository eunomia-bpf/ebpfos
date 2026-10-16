#!/usr/bin/env python3
"""Read ordinary JIT exports and matching native ELF; never execute a body."""
import argparse,bisect,csv,gzip,io,re,subprocess
from pathlib import Path

def read(path):
    data=path.read_bytes()
    return gzip.decompress(data) if path.suffix=='.gz' else data

def instructions(text):
    for line in text.splitlines():
        match=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\s*([a-z][^\n]*)$',line)
        if match and not re.fullmatch(r'[0-9a-f]{2}(?:\s+[0-9a-f]{2})*',match[3].strip()):
            yield int(match[1],16),''.join(match[2].split()),match[3].strip()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['exports','jit','kallsyms','native','out']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--version',default='1')
    p.add_argument('--function',action='append',required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    exports=list(csv.DictReader(io.StringIO(read(a.exports).decode())))
    exports=[r for r in exports if r['version']==a.version]
    symbols={int(r['address'],0):r['function'] for r in exports}
    for line in read(a.kallsyms).decode().splitlines():
        cells=line.split()
        if len(cells)>=3 and cells[1].lower()=='t':symbols.setdefault(int(cells[0],16),cells[2])
    addresses=sorted(symbols)
    def target(address):
        i=bisect.bisect_right(addresses,address)-1
        if i<0:return hex(address)
        base=addresses[i];return symbols[base]+('+'+hex(address-base) if address!=base else '')
    def disassemble(args):
        return subprocess.check_output(['objdump','--insn-width=16',*map(str,args)],text=True)
    jit=read(a.jit);offset=0;code={};selected=set(a.function)
    for row in exports:
        length=int(row['jit_bytes']);body=jit[offset:offset+length];offset+=length
        if row['function'] in selected:
            binary=a.out/(row['function']+'.bin');binary.write_bytes(body)
            code[('jit',row['function'])]=disassemble(['-D','-b','binary','-m','i386:x86-64','--adjust-vma='+row['address'],binary])
    if offset!=len(jit):raise ValueError('JIT extents do not cover export buffer')
    # Include the actual native callees of the selected compiled bodies.
    native=set(selected)
    for (form,name),text in code.items():
        for _,_,insn in instructions(text):
            call=re.match(r'(?:call|jmp)\s+(0x[0-9a-f]+)',insn)
            if call:
                dest=int(call[1],16)
                if dest in symbols and dest not in {int(r['address'],0) for r in exports}:
                    native.add(symbols[dest])
    for name in sorted(native):
        code[('native',name)]=disassemble(['-d','--disassemble='+name,a.native])
    with (a.out/'instructions.csv').open('w') as f,(a.out/'calls.csv').open('w') as g:
        writer=csv.writer(f,lineterminator='\n');writer.writerow(['form','function','address','bytes','instruction'])
        calls=csv.writer(g,lineterminator='\n');calls.writerow(['form','caller','address','instruction','target'])
        for (form,name),text in sorted(code.items()):
            (a.out/(form+'-'+name+'.asm')).write_text(text)
            for address,raw,insn in instructions(text):
                writer.writerow([form,name,hex(address),raw,insn])
                match=re.match(r'(call|jmp)\s+(?:0x)?([0-9a-f]{8,})\b',insn)
                if match:calls.writerow([form,name,hex(address),insn,target(int(match[2],16))])
    print('JIT globals',len(exports),'selected JIT bodies',len(selected&{r['function']for r in exports}),
          'native bodies',len(native),'bytes',len(jit),'no source invocation')

if __name__=='__main__':main()
