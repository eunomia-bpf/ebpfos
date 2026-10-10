#!/usr/bin/env python3
"""Compare the fixture's emitted instructions before verifier loading."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path
SHAPES=['fixed1', 'stop1', 'fixed4', 'stop4', 'fixed16', 'stop16', 'fixed40', 'stop40']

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
    for q in [1,4,16,40]:
        left='fixed'+str(q);right='stop'+str(q)
        lcode=parsed[left][0];rcode=parsed[right][0]
        # Names differ; compare the emitted helper bytes and relocation meaning.
        assert lcode['.text']==rcode['.text']
        def relocations(shape):
            text=gzip.decompress((args.out/(shape+'-disassembly.gz')).read_bytes()).decode()
            helper=text.split('Disassembly of section .text:',1)[1].split('Disassembly of section raw_tp/sys_enter:',1)[0]
            return re.findall(r'([0-9a-f]+):\s+(R_BPF_\w+)\s+(\S+)',helper)
        assert relocations(left)==relocations(right)
        differences.append(dict(quantum=q,fixed_helper_bytes=len(lcode['.text']),stop_helper_bytes=len(rcode['.text']),helper_bytes_equal=1,helper_relocations_equal=1,fixed_entry_slots=len(lcode['raw_tp/sys_enter'])//8,stop_entry_slots=len(rcode['raw_tp/sys_enter'])//8))
    report=json.loads(gzip.decompress((args.out/'results.json.gz').read_bytes()))
    pairs=[]
    for q in [1,4,16,40]:
        fixed='fixed'+str(q);stop='stop'+str(q)
        a=report['verification'][fixed][-1];b=report['verification'][stop][-1]
        complete=int(fixed in report['jit'] and stop in report['jit'])
        pairs.append(dict(quantum=q,both_admitted=complete,fixed_processed=a['processed'],stop_processed=b['processed'],processed_change_if_complete=b['processed']-a['processed'] if complete else '',total_states_change_if_complete=b['total_states']-a['total_states'] if complete else '',peak_states_change_if_complete=b['peak_states']-a['peak_states'] if complete else ''))
    for name,rows in [('object-code.csv',sizes),('code-comparison.csv',differences),('paired-counters.csv',pairs)]:
        with (args.csv_dir/name).open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(differences)
if __name__=='__main__':main()
