#!/usr/bin/env python3
"""Compose retained two-state value expressions before binding native bytes."""
import argparse,csv,gzip,json,re,subprocess
from pathlib import Path

SOURCE='''static int ordinary;
static int inverse=1;
static int offset=10;
static int negative=-3;
static int wide;
__attribute__((noinline)) int read_ordinary(void){return ordinary;}
__attribute__((noinline)) int read_inverse(void){return inverse;}
__attribute__((noinline)) int read_offset(void){return offset;}
__attribute__((noinline)) int read_negative(void){return negative;}
__attribute__((noinline)) int read_wide(void){return wide;}
void set_ordinary(int x){if(x)ordinary=1;}
void set_inverse(int x){if(x)inverse=0;}
void set_offset(int x){if(x)offset=20;}
void set_negative(int x){if(x)negative=17;}
void set_wide(int x){if(x)wide=10000;}
int via_ordinary(void){return read_ordinary();}
int main(void){set_ordinary(1);set_inverse(1);set_offset(1);set_negative(1);set_wide(1);return read_ordinary()+read_inverse()+read_offset()+read_negative()+read_wide();}
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['encoder','reader','before','after','out']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--fields',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd,fail=False):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr))
  if not fail:q.check_returncode()
  return q
 names={'ordinary','inverse','offset','negative','wide'}
 for case in ['poc','missing-expression','wrong-expression','checksum','logical-type','escape','volatile','no-unwinder','wrong-throw','callback','variable-contract','wrapper-contract','physical-contract']:
  folder=a.out/case;folder.mkdir(exist_ok=True);source=folder/'source.c';source.write_text(SOURCE)
  run(case+'-native',['clang-18','-g','-gdwarf-5','-O2','-no-pie',source,'-o',folder/'native'])
  run(case+'-types',[a.reader.resolve(),'vocabulary',folder/'native','values',folder/'old.btf'])
  # Format markers exercise the host compiler's existing ORC gate only. This
  # fixture is never booted and these markers establish no usable unwinder.
  marker=folder/'orc-marker';marker.write_bytes(b'\0')
  extra=[]if case=='no-unwinder'else['--add-section=.orc_unwind='+str(marker),'--add-section=.orc_unwind_ip='+str(marker)]
  run(case+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(folder/'old.btf'),*extra,folder/'native',folder/'image'])
  run(case+'-encode',[a.encoder.resolve(),folder/'image',folder/'old.btf',folder/'native.btf'])
  run(case+'-encoded-image',['llvm-objcopy-18','--update-section=.BTF='+str(folder/'native.btf'),folder/'image',folder/'typed-image'])
  if case.endswith('-contract'):
   run(case+'-contract',[a.reader.resolve(),'contract',folder/'typed-image',folder/'contract.btf',case.split('-')[0]])
   run(case+'-contract-image',['llvm-objcopy-18','--update-section=.BTF='+str(folder/'contract.btf'),folder/'typed-image',folder/'contract-image'])
   (folder/'typed-image').write_bytes((folder/'contract-image').read_bytes())
  run(case+'-source',['clang-18','-target','bpf','-g','-O2','-S','-emit-llvm',source,'-o',folder/'source.ll'])
  text=(folder/'source.ll').read_text()
  if case=='missing-expression':text=re.sub(r'!DIExpression\(DW_OP_deref_size[^\n]*?\)','!DIExpression()',text)
  if case=='wrong-expression':text=re.sub(r'(DW_OP_mul, DW_OP_constu, )(\d+)',lambda m:m[1]+str(int(m[2])+1),text)
  if case=='checksum':text=re.sub(r'checksum: "[0-9a-f]{32}"','checksum: "'+('d'*32)+'"',text)
  if case=='logical-type':text=text.replace('!DIBasicType(name: "int", size: 32, encoding: DW_ATE_signed)','!DIBasicType(name: "int", size: 32, encoding: DW_ATE_unsigned)')
  if case=='escape':text+='\ndeclare void @sink(ptr)\ndefine void @escape() {\n'+''.join(' call void @sink(ptr @'+name+')\n'for name in sorted(names))+' ret void\n}\n'
  if case=='volatile':text=text.replace('load i1,','load volatile i1,').replace('store i1 ','store volatile i1 ')
  if case=='wrong-throw':text+='\ndeclare void @bpf_throw(i32)\n'
  if case=='callback':text+='\n@callback = global ptr @via_ordinary\n'
  (folder/'input.ll').write_text(text)
  run(case+'-input',['opt-18','-passes=verify',folder/'input.ll','-disable-output'])
  for arm,tool in [('before',a.before),('after',a.after)]:
   q=run(case+'-'+arm,[tool.resolve(),folder/'input.ll',folder/'typed-image',folder/(arm+'.bc')]);bindings=json.loads(q.stdout)
   bound={x['symbol']for x in bindings if x['status']=='typed kernel symbol'and x.get('encoded_value')}
   expected=names if case=='poc'and arm=='after'else names-{'ordinary'}if case in ['callback','variable-contract']and arm=='after'else set()
   assert bound==expected,(case,arm,bindings,expected)
   checks=sum(x.get('checked_loads',0)for x in bindings);writes=sum(x.get('widened_stores',0)for x in bindings)
   assert checks==len(expected) and (not expected or writes>=len(expected))
   run(case+'-'+arm+'-text',['llvm-dis-18',folder/(arm+'.bc'),'-o',folder/(arm+'.ll')]);after=(folder/(arm+'.ll')).read_text()
   if expected:
    assert after.count('kernel.encoding.invalid = icmp ugt i8')==len(expected)
    assert 'call void @bpf_throw(i64 -34)'in after
    assert not re.search(r'^  (?:%[^=]+ = )?store i1 [^\n]*@(?:'+ '|'.join(sorted(expected))+')\b',after,re.M)
    run(case+'-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',folder/(arm+'.bc'),'-o',folder/(arm+'.o')])
   else:
    functions=['read_'+name for name in names]+['set_'+name for name in names]+['via_ordinary','main']
    run(case+'-'+arm+'-bodies',['llvm-diff-18',folder/'input.ll',folder/(arm+'.bc'),*functions])
   strict=run(case+'-'+arm+'-strict',[tool.resolve(),folder/'input.ll',folder/'typed-image',folder/(arm+'-strict.bc'),'--require-bound'],True)
   if case=='poc'and arm=='after':assert strict.returncode==0
   else:assert strict.returncode==6 and not(folder/(arm+'-strict.bc')).exists()
   rows.append(dict(case=case,arm=arm,bound=len(bound),checked_loads=checks,widened_stores=writes,strict_rc=strict.returncode,executed=False))
 # The physical write table revalidates the source/native encoding and each
 # current store. Its destination declarations supply no writer/value facts.
 folder=a.out/'poc';bound=(folder/'after.ll').read_text();writers=[]
 for case in ['bound','missing-witness','checksum','wrong-expression','noncanonical-store','volatile','escape','canonical-dynamic']:
  text=bound
  if case=='missing-witness':text=re.sub(r', !ebpfos.source.encoded.value !\d+','',text)
  if case=='checksum':text=re.sub(r'checksum: "[0-9a-f]{32}"','checksum: "'+('d'*32)+'"',text)
  if case=='wrong-expression':text=re.sub(r'(DW_OP_mul, DW_OP_constu, )(\d+)',lambda m:m[1]+str(int(m[2])+1),text)
  if case=='noncanonical-store':text=text.replace('store i8 1,','store i8 2,')
  if case=='volatile':text=text.replace('store i8 1,','store volatile i8 1,')
  if case=='escape':text+='\ndeclare void @sink(ptr)\ndefine void @escape() {\n'+''.join(' call void @sink(ptr @'+name+')\n'for name in sorted(names))+' ret void\n}\n'
  if case=='canonical-dynamic':
   text=text.replace('store i8 1, ptr @ordinary,','%encoded.new = icmp ne i32 %0, 0\n  %encoded.wide = zext i1 %encoded.new to i8\n  store i8 %encoded.wide, ptr @ordinary,',1)
  source=folder/('writers-'+case+'.ll');source.write_text(text)
  run('writers-'+case+'-verify',['opt-18','-passes=verify',source,'-disable-output'])
  table=folder/('writers-'+case+'.tsv')
  run('writers-'+case,[a.fields.resolve(),'--input',source,'--btf',folder/'typed-image','--table',folder/('facts-'+case+'.tsv'),'--report',folder/('sites-'+case+'.tsv'),'--load-table',table])
  declarations=list(csv.DictReader(table.open(),delimiter='\t'))
  expected={'set_'+name for name in names}|{'main'}if case in ['bound','canonical-dynamic']else set()
  assert {x['function']for x in declarations}==expected,(case,declarations)
  assert all(x['offset']=='0'and x['size']=='1'for x in declarations)
  writers.append(dict(case=case,load_declarations=len(declarations),source_sites=10,writer_facts=0,executed=False))
 run('bound-repeat',[a.after.resolve(),folder/'after.bc',folder/'typed-image',folder/'repeat.bc','--require-bound'])
 run('bound-repeat-bodies',['llvm-diff-18',folder/'after.bc',folder/'repeat.bc'])
 (a.out/'writer-checks.json').write_text(json.dumps(writers,indent=2)+'\n')
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
