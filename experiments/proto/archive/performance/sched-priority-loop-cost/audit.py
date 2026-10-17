#!/usr/bin/env python3
"""Read native/BPF code in place; count guards, spills and changed bodies."""
from pathlib import Path
from borrow import recover
import argparse,csv,gzip,hashlib,importlib.util,json,re,subprocess,struct
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def function_addresses(a,path):
 b,sh,secs=a.section_map(path);sym=secs['.symtab'];strings=sh[sym[6]];names=b[strings[4]:strings[4]+strings[5]];symbols=[];starts={};ranges={}
 for off in range(sym[4],sym[4]+sym[5],sym[9]):
  n,info,other,index,address,size=struct.unpack_from('<IBBHQQ',b,off);name=names[n:names.index(0,n)].decode();symbols.append((name,info&15,index,address,size))
  if info&15==2 and size and index<len(sh):starts[index,address]=name;ranges[name]=(index,address,size)
 refs={}
 for s in sh:
  if s[1]!=9:continue
  for off in range(s[4],s[4]+s[5],s[9]):
   where,info=struct.unpack_from('<QQ',b,off);kind=info&0xffffffff;name,ty,index,address,size=symbols[info>>32]
   if kind!=1 or ty!=3 or index>=len(sh) or not sh[index][2]&4:continue
   target=sh[s[7]][4]+where;assert b[target]==0x18
   value=struct.unpack_from('<I',b,target+4)[0]|struct.unpack_from('<I',b,target+12)[0]<<32;destination=starts.get((index,address+value));assert destination,(path,where,value)
   for function,(owner,start,size) in ranges.items():
    if owner==s[7] and start<=where<start+size:refs.setdefault(function,[]).append((where-start,destination))
 normalized={}
 for name,body in a.functions(path).items():
  data=bytearray(body)
  for offset,target in refs.get(name,[]):data[offset+4:offset+8]=bytes(4);data[offset+12:offset+16]=bytes(4)
  normalized[name]=(bytes(data),refs.get(name,[]))
 return normalized
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args();out=args.out.resolve();w=out/'work';raw=out/'code';raw.mkdir(exist_ok=True)
 RT,native_btf=recover(out)
 a=module('earlier_audit',HERE / '../sched-linked-body-cost/audit.py');r=module('report',HERE/'report.py');inventory={x['function'] for x in csv.DictReader((HERE / '../sched-linked-body-cost/inventory.csv').open())};a.NAMES=inventory
 variant=sorted((out/'attempts').glob('*-variants'))[-1];candidates={line.split(',')[0] for mode in ['first','step'] for line in gzip.decompress((variant/(mode+'-shape.log.gz')).read_bytes()).decode().splitlines()[1:] if ',' in line}
 original=RT/'final/component.o';before=a.functions(original);normalized_before=function_addresses(a,original);assert set(before)==inventory;changes=[]
 for form in r.FORMS:
  after=a.functions(w/(form+'.o'));normalized_after=function_addresses(a,w/(form+'.o'));assert set(after)==inventory
  for name in sorted(inventory):
   same=before[name]==after[name];normalized=normalized_before[name]==normalized_after[name];assert normalized or name in candidates,(form,name)
   changes.append(dict(form=form,function=name,bytecode_identical=int(same),identical_after_resolving_function_addresses=int(normalized),function_address_relocations=len(normalized_before[name][1]),old_bytes=len(before[name]),new_bytes=len(after[name])))
 r.write('bytecode.csv',changes)
 image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image']);base=ROOT/'.build/rt-scheduler-switch-20261015-05/native-build/image';old,_,ss=a.section_map(w/'rt-machine.o');new,_,ns=a.section_map(w/'with-carrier.o');prefixes=[]
 for name,s in ss.items():
  if s[2]&4 and s[5]:
   n=ns[name];assert n[5]>=s[5] and old[s[4]:s[4]+s[5]]==new[n[4]:n[4]+s[5]];prefixes.append(dict(section=name,bytes=s[5]))
 (raw/'native-prefixes.json.gz').write_bytes(gzip.compress(json.dumps(prefixes).encode()));r.write('native-sections.csv',[dict(original_executable_sections=len(prefixes),original_executable_bytes=sum(x['bytes'] for x in prefixes),identical_prefixes=len(prefixes))])
 a.NAMES={x['function'] for x in csv.DictReader((HERE/'selection.csv').open())};nb=a.functions(native_btf);na=a.functions(image/'vmlinux');masks=a.relocation_bytes(w/'rt-machine.o');assert len(nb)==3
 for name,b in nb.items():
  assert len(b)==len(na[name]) and all(x==na[name][i] for i,x in enumerate(b) if i not in masks[name]);(raw/(name+'-native-bytes.json.gz')).write_bytes(gzip.compress(json.dumps(dict(before=b.hex(),after=na[name].hex(),link_relocations=sorted(masks[name]))).encode()));(raw/(name+'-native.asm.gz')).write_bytes(gzip.compress(subprocess.check_output(['objdump','-dw','--disassemble='+name,image/'vmlinux'])))
 b1,_,s1=a.section_map(native_btf);b2,_,s2=a.section_map(image/'vmlinux');x=s1['.BTF'];y=s2['.BTF'];bt=b1[x[4]:x[4]+x[5]];assert bt==b2[y[4]:y[4]+y[5]];r.write('btf.csv',[dict(existing_bytes=len(bt),identical=1,sha256=hashlib.sha256(bt).hexdigest())])
 code=[];frames=[]
 for form,stage in [('base','compiled'),('clean','clean'),('first','first'),('step','step')]:
  attempt=sorted((out/'attempts').glob('*-'+stage))[-1];path=attempt/attempt.name
  frame_names=a.NAMES|{'cpupri_find.bounded.'+x for x in ['step','callback','group1','group2']}|{'__ebpfos_scalar_computation.cpupri_find.bounded.step'}
  args=list(map(str,['llc-18','-mtriple=bpf','-mcpu=v3','-stop-after=prologepilog',w/(form+'.bc'),'-o','-']));proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);selected=[];block=[];inside=False
  for line in proc.stdout:
   if line.startswith('---'):
    if block and any(re.match(r'name:\s+('+ '|'.join(sorted(frame_names))+r')\s*$',x) for x in block):selected.extend(block)
    block=[];inside=True
   if inside:block.append(line)
  if block and any(re.match(r'name:\s+('+ '|'.join(sorted(frame_names))+r')\s*$',x) for x in block):selected.extend(block)
  stderr=proc.stderr.read();rc=proc.wait();assert rc==0;frame=''.join(selected);(raw/(form+'-frames.mir.gz')).write_bytes(gzip.compress(frame.encode()));(raw/(form+'-frame-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=rc,stderr=stderr,retained='three originals and four CPU-priority helper documents; module preamble streamed past')).encode()))
  for name in sorted(frame_names):
   m=re.search(r'^name:\s+'+name+r'\s*$',frame,re.M);assert m;section=frame[m.start():frame.find('\n...',m.end())];slots=re.findall(r'type: spill-slot[^}]*',section);frames.append(dict(form=form,function=name,stack_bytes=int(re.search(r'stackSize:\s+(\d+)',section).group(1)),spill_slots=len(slots),spill_bytes=sum(int(re.search(r'size:\s+(\d+)',x).group(1)) for x in slots)))
  for name in sorted(a.NAMES):
   b=gzip.decompress((path/('copy0-'+name+'.body.gz')).read_bytes());file=w/(form+'-'+name+'.bin');file.write_bytes(b);asm=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',file]);(raw/(form+'-'+name+'-jit.asm.gz')).write_bytes(gzip.compress(asm))
   code.append(dict(form=form,function=name,native_bytes=len(nb[name]),jit_bytes=len(b),native_code_unchanged_outside_link_relocations=1,protected_read_range_guards=len(re.findall(rb'\$0xffffffffff600000',asm)),multiply_instructions=len(re.findall(rb'\bimul\s',asm)),division_instructions=len(re.findall(rb'\bdiv\s',asm)),direct_calls=len(re.findall(rb'\bcall\s',asm)),callee_saved_pushes=len(re.findall(rb'\bpush\s+%(?:rbx|r13|r14|r15)\b',asm)),conditional_branches=len(re.findall(rb'\bj(?:e|ne|a|ae|b|be|g|ge|l|le|s|ns)\s',asm))))
 r.write('code.csv',code);r.write('frames.csv',frames);
 a.NAMES=inventory;baseline=RT/'entry-component/component.o';prior=function_addresses(a,baseline);old=a.functions(baseline);context_rows=[]
 for context in sorted(out.glob('rt-context-*')):
  cw=w/context.name
  for form in [x['form'] for x in r.read(context/'context/admissions.csv.gz') if x['form'] not in ['base','read']]:
   current=function_addresses(a,cw/(form+'.o'));body=a.functions(cw/(form+'.o'))
   for name in sorted(inventory):
    same=prior[name]==current[name];assert same or name in candidates
    context_rows.append(dict(context=context.name,form=form,function=name,raw_bytes_identical=int(old[name]==body[name]),identical_after_resolving_function_addresses=int(same)))
 r.write('rt-context-bytecode.csv',context_rows);print('Native sections',len(prefixes),'unchanged BTF',len(bt));print('Code',code);print('Frames',frames)
if __name__=='__main__':main()
