#!/usr/bin/env python3
"""Compare the fixture's emitted instructions before verifier loading."""
import argparse
import csv
import gzip
import re
from pathlib import Path
SHAPES=['once1','twice1','full1','full4','full16','full40']

def sections(text):
    result={};starts={};section=None
    for line in text.splitlines():
        heading=re.fullmatch(r'Disassembly of section ([^:]+):',line)
        if heading:
            section=heading[1];result[section]=bytearray();continue
        label=re.fullmatch(r'([0-9a-f]+) <(\w+)>:',line)
        if label and label[2].endswith(('_entry','_step','_record')):
            starts[label[2]]=(section,int(label[1],16))
        insn=re.match(r'\s*(\d+):\t((?:[0-9a-f]{2} )+[0-9a-f]{2})\t',line)
        if insn:
            assert int(insn[1])*8==len(result[section])
            result[section].extend(bytes.fromhex(insn[2]))
    return result,starts

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--csv-dir',type=Path,required=True);args=parser.parse_args()
    parsed={s:sections(gzip.decompress((args.out/(s+'-disassembly.gz')).read_bytes()).decode()) for s in SHAPES}
    sizes=[]
    for shape,(code,starts) in parsed.items():
        for name,(section,start) in starts.items():
            next_start=min([offset for sec,offset in starts.values() if sec==section and offset>start]+[len(code[section])])
            sizes.append(dict(entry=shape,name=name,section=section,object_bytes=next_start-start,object_slots=(next_start-start)//8))
    differences=[]
    for left,right in [('twice1','full1'),('full4','full16'),('full4','full40')]:
        lcode=parsed[left][0];rcode=parsed[right][0];assert lcode.keys()==rcode.keys()
        for section,lbytes in lcode.items():
            rbytes=rcode[section];assert len(lbytes)==len(rbytes)
            for slot in range(len(lbytes)//8):
                a=lbytes[slot*8:(slot+1)*8];b=rbytes[slot*8:(slot+1)*8]
                if a!=b:differences.append(dict(left=left,right=right,section=section,slot=slot,left_bytes=a.hex(' '),right_bytes=b.hex(' ')))
    for name,rows in [('object-code.csv',sizes),('code-differences.csv',differences)]:
        with (args.csv_dir/name).open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(differences)
if __name__=='__main__':main()
