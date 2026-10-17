#!/usr/bin/env python3
"""Check native code, metadata and the newly measured source bodies in place."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,subprocess,re
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work';raw=out/'code';raw.mkdir(exist_ok=True)
 spec=importlib.util.spec_from_file_location('audit',HERE / '../sched-linked-body-cost/audit.py');audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
 spec=importlib.util.spec_from_file_location('report',HERE/'report.py');report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report)
 selected=list(csv.DictReader((HERE/'selection.csv').open()));audit.NAMES={r['function'] for r in selected}
 image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image']);base=ROOT/'.build/rt-scheduler-switch-20261015-05/native-build/image';old,_,oldsecs=audit.section_map(w/'rt-machine.o');new,_,newsecs=audit.section_map(w/'with-carrier.o');rows=[]
 for n,s in oldsecs.items():
  if s[2]&4 and s[5]:
   t=newsecs[n];assert t[5]>=s[5] and old[s[4]:s[4]+s[5]]==new[t[4]:t[4]+s[5]],n;rows.append(dict(section=n,bytes=s[5],prefix_identical=1))
 (out/'native-section-prefixes.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));report.write('native-sections.csv',[dict(original_executable_sections=len(rows),original_executable_bytes=sum(r['bytes'] for r in rows),identical_prefixes=len(rows))])
 before=audit.functions(base/'vmlinux');after=audit.functions(image/'vmlinux');masks=audit.relocation_bytes(w/'rt-machine.o');code=[]
 for n,b in before.items():
  mask=masks[n];assert len(b)==len(after[n]) and all(x==after[n][i] for i,x in enumerate(b) if i not in mask),n
  jit=gzip.decompress((out/'attempts/03-compiled/03-compiled'/('copy0-'+n+'.body.gz')).read_bytes());body=w/(n+'.bin');body.write_bytes(jit);jasm=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',body]);nasm=subprocess.check_output(['objdump','-dw','--disassemble='+n,image/'vmlinux']);(raw/(n+'-jit.asm.gz')).write_bytes(gzip.compress(jasm));(raw/(n+'-native.asm.gz')).write_bytes(gzip.compress(nasm));(raw/(n+'-native-bytes.json.gz')).write_bytes(gzip.compress(json.dumps(dict(before=b.hex(),after=after[n].hex(),relocation_bytes=sorted(mask))).encode()))
  code.append(dict(function=n,native_bytes=len(b),jit_bytes=len(jit),native_unchanged_outside_relocations=1,native_link_relocation_bytes=len(mask),jit_direct_calls=len(re.findall(rb'\bcall\s',jasm)),native_direct_calls=len(re.findall(rb'\bcall\s',nasm)),jit_conditional_branches=len(re.findall(rb'\bj(?:e|ne|a|ae|b|be|g|ge|l|le)\s',jasm)),native_conditional_branches=len(re.findall(rb'\bj(?:e|ne|a|ae|b|be|g|ge|l|le)\s',nasm))))
 assert len(code)==10;report.write('code.csv',code)
 a1,_,s1=audit.section_map(base/'vmlinux');a2,_,s2=audit.section_map(image/'vmlinux');s1=s1['.BTF'];s2=s2['.BTF'];btf=a1[s1[4]:s1[4]+s1[5]];assert btf==a2[s2[4]:s2[4]+s2[5]];report.write('btf.csv',[dict(existing_btf_bytes=len(btf),retained_byte_for_byte=1,sha256=hashlib.sha256(btf).hexdigest())]);print('Identical native executable prefixes',len(rows),'selected functions',len(code),'BTF bytes',len(btf))
if __name__=='__main__':main()
