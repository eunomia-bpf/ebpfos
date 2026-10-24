#!/usr/bin/env python3
"""Follow the captured stock-JIT ABI wrapper to the original implementation."""
import argparse,csv,gzip,json,re,subprocess,tarfile
from pathlib import Path
from tempfile import mkdtemp
HERE=Path(__file__).resolve().parent
def audit(raw,work_root,request_fixture=None):
 out=raw/'body-readback';out.mkdir();work_root.mkdir(parents=True,exist_ok=True);work=Path(mkdtemp(prefix=raw.name+'-readback-',dir=work_root));(out/'work').symlink_to(work,target_is_directory=True);rows=[]
 def command(argv,label):
  result=subprocess.run(list(map(str,argv)),capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr));result.check_returncode();return result.stdout
 for copy in [1,2]:
  overrides=json.loads(gzip.decompress((raw/'copy-overrides.json.gz').read_bytes()))if request_fixture and(raw/'copy-overrides.json.gz').exists()else{}
  guest=(raw if request_fixture else raw/'paired')/overrides.get(str(copy),f'copy-{copy}');prefix=request_fixture+'-'if request_fixture else''
  rc=guest/(prefix+'control.rc.gz')
  if request_fixture and(not rc.exists()or gzip.decompress(rc.read_bytes()).strip()!=b'0'):continue
  with gzip.open(guest/(prefix+'functions.csv.gz'),'rt')as stream:functions=list(csv.DictReader(stream))
  for arm in ([prefix+a for a in ['compiled-a','compiled-b','compiled-c']]if request_fixture else['older','older-copy','latest']):
   group={r['function']:r for r in functions if r['arm']==arm};caller=group['is_mergeable_anon_vma'];body=group['is_mergeable_anon_vma.implementation'];label=f'{copy}-{arm}'
   code=gzip.decompress((guest/(arm+'-'+caller['index']+'.jit.gz')).read_bytes());binary=work/(label+'.bin');binary.write_bytes(code);obj=work/(label+'.o')
   command(['objcopy','-I','binary','-O','elf64-x86-64','-B','i386:x86-64','--rename-section','.data=.text,alloc,load,readonly,code,contents',binary,obj],label+'-elf')
   sections=json.loads(command(['llvm-readobj-18','--elf-output-style=JSON','--sections','--section-data',obj],label+'-readback'))[0]['Sections'];copied=bytes(next(r['Section']['SectionData']['Bytes']for r in sections if r['Section']['Name']['Name']=='.text'))
   if copied!=code:raise ValueError('stock-JIT copy changed')
   text=command(['llvm-objdump-18','-d','--no-show-raw-insn',obj],label+'-disassembly').decode();calls=[]
   for line in text.splitlines():
    match=re.search(r'^\s*([0-9a-f]+):\s+callq?\s+(0x[0-9a-f]+)',line)
    if match:
     target=(int(match[2],16)+int(caller['address']))&((1<<64)-1)
     if int(body['address'])<=target<int(body['address'])+int(body['jit_bytes']):calls.append(int(match[1],16))
   if not calls:raise ValueError('implementation call absent from captured ABI wrapper')
   rows.append(dict(copy=copy,arm=arm,wrapper_jit_bytes=caller['jit_bytes'],implementation_jit_bytes=body['jit_bytes'],source_calls=len(calls),copied_bytes_equal=True))
 with tarfile.open(out/'work.tar.gz','w:gz')as archive:
  for member in work.iterdir():archive.add(member,arcname='work/'+member.name)
 (raw/'implementation-calls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));(raw/'executed-body-audit.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--request-fixture');a=p.parse_args();print(json.dumps(audit(a.raw.resolve(),a.work_root.resolve(),a.request_fixture)))
