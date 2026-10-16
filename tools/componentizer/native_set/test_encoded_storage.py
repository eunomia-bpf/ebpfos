#!/usr/bin/env python3
"""Describe compressed native integer cells without inventing source decoding."""
import argparse,gzip,json,subprocess,struct,shutil
from pathlib import Path

SOURCE='''static int ordinary;
static int inverse=1;
static int offset=10;
static int negative=-3;
static int wide;
static volatile int direct=9;
int read_ordinary(void){return ordinary;}
int read_inverse(void){return inverse;}
int read_offset(void){return offset;}
int read_negative(void){return negative;}
int read_wide(void){return wide;}
int read_direct(void){return direct;}
void set_ordinary(int x){if(x)ordinary=1;}
void set_inverse(int x){if(x)inverse=0;}
void set_offset(int x){if(x)offset=20;}
void set_negative(int x){if(x)negative=17;}
void set_wide(int x){if(x)wide=10000;}
int main(void){set_ordinary(1);set_inverse(1);set_offset(1);set_negative(1);set_wide(1);return read_ordinary()+read_inverse()+read_offset()+read_negative()+read_wide()+read_direct();}
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['before','after','globals','reader','finalizer','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd,fail=False):
  cmd=list(map(str,cmd));r=subprocess.run(cmd,capture_output=True)
  commands.append(dict(label=label,argv=cmd,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
  (a.out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr))
  if not fail:r.check_returncode()
  return r
 for case in ['poc','alias','wrong-extent','init-data','no-byte','wrong-logical']:
  folder=a.out/case;folder.mkdir(exist_ok=True);text=SOURCE
  if case=='alias':text+='asm(".local encoding_alias\\n.type encoding_alias,@object\\n.set encoding_alias,ordinary\\n.size encoding_alias,1");\n'
  if case=='init-data':text=text.replace('static int ordinary;','static int ordinary __attribute__((section(".init.data")));')
  source=folder/'source.c';source.write_text(text)
  run(case+'-native',['clang-18','-g','-O2','-gdwarf-5','-no-pie',source,'-o',folder/'native'])
  if case=='wrong-extent':
   # Change only the actual ELF symbol size; never run this invalid fixture.
   native=bytearray((folder/'native').read_bytes());header=struct.unpack_from('<16sHHIQQQIHHHHHH',native,0);table,entry,count=header[6],header[11],header[12]
   sections=[struct.unpack_from('<IIQQQQIIQQ',native,table+i*entry)for i in range(count)];changed=0
   for area in sections:
    if area[1]!=2:continue
    strings=sections[area[6]];names=native[strings[4]:strings[4]+strings[5]]
    for off in range(area[4],area[4]+area[5],area[9]):
     name=struct.unpack_from('<I',native,off)[0];end=names.index(0,name)
     if names[name:end]==b'ordinary':struct.pack_into('<Q',native,off+16,2);changed+=1
   assert changed==1;(folder/'native').write_bytes(native)
  run(case+'-types',[a.reader.resolve(),'vocabulary',folder/'native',case,folder/'old.btf'])
  run(case+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(folder/'old.btf'),folder/'native',folder/'image'])
  run(case+'-source',['clang-18','-g','-O2','-target','bpf','-emit-llvm','-c',source,'-o',folder/'source.bc'])
  for arm,encoder in [('before',a.before),('after',a.after)]:
   run(case+'-'+arm,[encoder.resolve(),folder/'image',folder/'old.btf',folder/(arm+'.btf')])
   run(case+'-'+arm+'-image',['llvm-objcopy-18','--update-section=.BTF='+str(folder/(arm+'.btf')),folder/'image',folder/(arm+'-image')])
   values=json.loads(run(case+'-'+arm+'-read',[a.reader.resolve(),'read',folder/(arm+'-image')]).stdout)
   compressed={x['symbol']for x in values if x['encoded_contracts']}
   expected=set()if arm=='before'or case in ['no-byte','wrong-logical']else{'ordinary','inverse','offset','negative','wide'}-({'ordinary'}if case in ['alias','wrong-extent','init-data']else set())
   assert compressed==expected,(case,arm,values,expected)
   assert all(x['encoded_contracts']==1 and x['bytes']==1 and x['unsigned_cell']for x in values if x['symbol']in expected)
   run(case+'-'+arm+'-types-preserved',[a.reader.resolve(),'compare',folder/'image',folder/(arm+'-image')])
   result=run(case+'-'+arm+'-binding',[a.globals.resolve(),folder/'source.bc',folder/(arm+'-image'),folder/(arm+'.bc')]);bindings=json.loads(result.stdout)
   byname={x['symbol']:x for x in bindings if'symbol'in x}
   for name in expected:assert byname[name]['status']=='uncomposed variable contract',(name,byname[name])
   assert not any(x['status']=='typed kernel symbol'for x in bindings if x.get('symbol')in {'ordinary','inverse','offset','negative','wide'})
   functions=['read_ordinary','read_inverse','read_offset','read_negative','read_wide','read_direct','set_ordinary','set_inverse','set_offset','set_negative','set_wide','main']
   run(case+'-'+arm+'-bodies',['llvm-diff-18',folder/'source.bc',folder/(arm+'.bc'),*functions])
   result=run(case+'-'+arm+'-strict',[a.globals.resolve(),folder/'source.bc',folder/(arm+'-image'),folder/(arm+'-strict.bc'),'--require-bound'],True)
   assert result.returncode==6 and not(folder/(arm+'-strict.bc')).exists()
   run(case+'-'+arm+'-repeat',[encoder.resolve(),folder/(arm+'-image'),folder/'old.btf',folder/(arm+'-repeat.btf')])
   assert (folder/(arm+'-repeat.btf')).read_bytes()==(folder/(arm+'.btf')).read_bytes()
   finalized=case=='poc'and arm=='after'
   if finalized:
    shutil.copyfile(folder/(arm+'.btf'),folder/'finalized.btf')
    run('finalize-poc',[a.finalizer.resolve(),folder/(arm+'-image'),folder/'finalized.btf','--typed-storage'])
    run('finalize-image',['llvm-objcopy-18','--update-section=.BTF='+str(folder/'finalized.btf'),folder/(arm+'-image'),folder/'finalized-image'])
    described=json.loads(run('finalize-read',[a.reader.resolve(),'read',folder/'finalized-image']).stdout)
    assert {x['symbol']for x in described if x['encoded_contracts']==1}==expected
    result=run('finalize-binding',[a.globals.resolve(),folder/'source.bc',folder/'finalized-image',folder/'finalized.bc'])
    bindings=json.loads(result.stdout)
    assert all(x['status']=='uncomposed variable contract'for x in bindings if x.get('symbol')in expected)
   rows.append(dict(case=case,arm=arm,described_encoded_cells=len(compressed),unproved_encoded_bindings=0,source_bodies_preserved=12,strict_rc=6,finalization_checked=finalized,executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
