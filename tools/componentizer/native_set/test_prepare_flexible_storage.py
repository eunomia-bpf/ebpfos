#!/usr/bin/env python3
"""Check the default native-image preparer's real flexible allocations."""
import argparse,ctypes as c,gzip,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ['before','after','fixtures','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 lib=c.CDLL('libbpf.so.1');lib.btf__parse.argtypes=[c.c_char_p,c.c_void_p];lib.btf__parse.restype=c.c_void_p;lib.btf__type_cnt.argtypes=[c.c_void_p];lib.btf__type_cnt.restype=c.c_uint;lib.btf__type_by_id.argtypes=[c.c_void_p,c.c_uint];lib.btf__type_by_id.restype=c.c_void_p;lib.btf__name_by_offset.argtypes=[c.c_void_p,c.c_uint];lib.btf__name_by_offset.restype=c.c_char_p;lib.btf__resolve_size.argtypes=[c.c_void_p,c.c_uint];lib.btf__resolve_size.restype=c.c_longlong;lib.btf__free.argtypes=[c.c_void_p]
 lib.btf__raw_data.argtypes=[c.c_void_p,c.POINTER(c.c_uint)];lib.btf__raw_data.restype=c.c_void_p
 def ordered(path):
  # The projector fixture deliberately has unsorted cells. This consumer
  # receives pahole's normal ordered DATASECs, as the kernel requires.
  b=lib.btf__parse(str(path).encode(),None);assert b and b<2**63
  for i in range(1,lib.btf__type_cnt(b)):
   v=c.cast(lib.btf__type_by_id(b,i),c.POINTER(c.c_uint))
   if (v[1]>>24)&31!=15:continue
   cells=sorted((tuple(v[3+3*j:6+3*j])for j in range(v[1]&65535)),key=lambda x:x[1])
   for j,cell in enumerate(cells):
    for k,value in enumerate(cell):v[3+3*j+k]=value
  size=c.c_uint();data=lib.btf__raw_data(b,c.byref(size));result=c.string_at(data,size.value);lib.btf__free(b);return result
 def allocated(path):
  b=lib.btf__parse(str(path).encode(),None);assert b and b<2**63
  def words(i):return c.cast(lib.btf__type_by_id(b,i),c.POINTER(c.c_uint))
  def name(i):return lib.btf__name_by_offset(b,words(i)[0]).decode()
  found={}
  for i in range(1,lib.btf__type_cnt(b)):
   v=words(i)
   if (v[1]>>24)&31!=15:continue
   for j in range(v[1]&65535):
    ident,offset,size=v[3+3*j:6+3*j];var=words(ident);symbol=name(ident)
    found[symbol]=dict(section=name(i),offset=offset,allocation=size,nominal=lib.btf__resolve_size(b,var[2]),linkage=var[3])
  lib.btf__free(b);return found
 def run(label,args,expected=0):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);commands.append(dict(label=label,argv=args,rc=r.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));assert r.returncode==expected,(label,r.returncode,r.stderr);return r.returncode
 def contracts(path):
  b=lib.btf__parse(str(path).encode(),None);assert b and b<2**63;tags=set()
  for i in range(1,lib.btf__type_cnt(b)):
   v=c.cast(lib.btf__type_by_id(b,i),c.POINTER(c.c_uint))
   if (v[1]>>24)&31!=17:continue
   target=c.cast(lib.btf__type_by_id(b,v[2]),c.POINTER(c.c_uint))
   tags.add((lib.btf__name_by_offset(b,v[0]).decode(),lib.btf__name_by_offset(b,target[0]).decode(),c.c_int(v[3]).value))
  lib.btf__free(b);return tags
 rows=[];all_names={'one','two','four','narrow','signed_tail','nested'}
 for case in ['positive','fixed-tail','misplaced-tail','wrong-offset','wrong-extent','wrong-section','init-storage','extern','variable-contract','pointer-tail','ambiguous-root','alias']:
  native=a.fixtures/('alias'if case=='alias'else'native');fresh=a.fixtures/(case+'.fresh');before={};after={}
  for arm,tool,table in [('before',a.before,before),('after',a.after,after)]:
   out=a.out/(case+'-'+arm+'.btf');out.write_bytes(ordered(fresh));rc=run(case+'-'+arm,[tool,native,out,'--typed-storage'],7 if case=='variable-contract'and arm=='before'else 0)
   if not rc:table.update(allocated(out))
   if case=='variable-contract'and arm=='after':assert contracts(out)=={('contract',name,-1)for name in all_names}
   rows.append(dict(case=case,arm=arm,rc=rc,kept=len(table),names=';'.join(sorted(table)),executed_original=False))
  if case in ['positive','variable-contract','ambiguous-root','alias']:
   assert not before,(case,before);expected=all_names-({'two'}if case=='alias'else set());assert set(after)==expected,(case,after)
   for cell in after.values():assert cell['nominal']==8 and cell['allocation']>cell['nominal'],(case,cell)
   assert after['one']['linkage']==0 and all(x['linkage']==1 for k,x in after.items()if k!='one')
  else:
   assert before==after,(case,before,after)
   if case=='fixed-tail':assert set(after)=={'one','narrow'}
   else:assert not after,(case,after)
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
