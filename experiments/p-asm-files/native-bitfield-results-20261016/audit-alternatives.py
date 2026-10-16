from pathlib import Path
import subprocess,re,gzip,struct,csv,argparse
p=argparse.ArgumentParser(__doc__)
p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();raw=a.raw;w=a.out;raw.mkdir(parents=True,exist_ok=True);w.mkdir(parents=True,exist_ok=True);rows=[];alternatives=[];primary=[]
def command(label,args):
 out=subprocess.check_output(list(map(str,args)));(raw/(label+'.log.gz')).write_bytes(gzip.compress(out));return out.decode()
def decode(text):return [(int(m[1],16),m[2].strip()) for line in text.splitlines() if (m:=re.match(r'^\s*([0-9a-f]+):\s+(.*)',line))]
for role,image,name in [('original',a.before,'choose_new_asid'),('projected',a.after,'__ebpfos_native_abi_choose_new_asid')]:
 symbols=command(role+'-symbols',['readelf','-Ws',image]);entry=next(line.split() for line in symbols.splitlines() if len(line.split())>=8 and line.split()[7]==name);start=int(entry[1],16);size=int(entry[2]);code=decode(command(role+'-instructions',['objdump','-d','--no-show-raw-insn','--disassemble='+name,image]));targets=sorted({int(m[1],16) for _,i in code if (m:=re.match(r'j\w*\s+([0-9a-f]+)\b',i)) and not start<=int(m[1],16)<start+size});assert len(targets)==4
 def norm(i):
  for slot,target in enumerate(targets):i=re.sub(r'\b'+format(target,'x')+r' <[^>]+>',f'AUX{slot}',i)
  i=re.sub(r'\b([0-9a-f]+) <[^>]+>',lambda m:'HOT+'+hex(int(m[1],16)-start) if start<=int(m[1],16)<start+size else m[0],i)
  i=re.sub(r'0x[0-9a-f]+\(%rip\)','GLOBAL(%rip)',i);return i.replace('__ebpfos_native_abi_choose_new_asid','choose_new_asid')
 primary.append([norm(i) for _,i in code])
 for slot,target in enumerate(targets):
  instructions=decode(command(role+'-aux-'+str(slot),['objdump','-d','--no-show-raw-insn','--start-address='+hex(target),'--stop-address='+hex(target+64),image]))[:3]
  assert len(instructions)==3 and instructions[-1][1].startswith('jmp')
  for _,i in instructions[1:]:
   m=re.match(r'j\w*\s+([0-9a-f]+)',i);assert m and start<=int(m[1],16)<start+size,i
  rows.append(dict(role=role,auxiliary=slot,instructions=3,normalized='; '.join(norm(i) for _,i in instructions)))
 # Read Linux's existing 14-byte alternative records in place; retain only
 # records belonging to this actual function, including replacement targets.
 section_text=command(role+'-sections',['readelf','-WS',image]);sections=[]
 for line in section_text.splitlines():
  m=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+\S+\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)',line)
  if m:sections.append((m[1],int(m[2],16),int(m[3],16),int(m[4],16)))
 section=next(s for s in sections if s[0]=='.altinstructions');assert section[3]%14==0
 with image.open('rb') as f:
  f.seek(section[2]);data=f.read(section[3])
  for pos in range(0,len(data),14):
   old,rep,feature,oldlen,replen=struct.unpack_from('<iiIBB',data,pos);site=section[1]+pos+old;replacement=section[1]+pos+4+rep
   if not start<=site<start+size:continue
   sec=next((s for s in sections if s[1]<=replacement<s[1]+s[3]),None);assert sec
   f.seek(sec[2]+replacement-sec[1]);payload=f.read(replen);replacement_description=payload.hex()
   if replen==5 and payload[:1]==b'\xe9':
    dest=replacement+5+struct.unpack_from('<i',payload,1)[0];assert start<=dest<start+size;replacement_description='jmp HOT+'+hex(dest-start)
   elif replen:assert False,('unhandled real replacement',replen,payload.hex())
   alternatives.append(dict(role=role,site_offset=site-start,feature=feature,original_bytes=oldlen,replacement_bytes=replen,replacement=replacement_description))
assert primary[0]==primary[1]
assert [x['normalized'] for x in rows if x['role']=='original']==[x['normalized'] for x in rows if x['role']=='projected']
a=[{k:v for k,v in x.items() if k!='role'} for x in alternatives if x['role']=='original'];z=[{k:v for k,v in x.items() if k!='role'} for x in alternatives if x['role']=='projected'];assert a==z and len(a)==8,(a,z)
for name,data in [('auxiliary.csv',rows),('alternatives.csv',alternatives)]:
 with (w/name).open('w') as f:writer=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');writer.writeheader();writer.writerows(data)
print('primary72_with_aux_equal',len(primary[0])+12,'alternative_records_each',len(a),flush=True)
