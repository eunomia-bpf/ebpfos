#!/usr/bin/env python3
"""Exercise real scalar-packet lowering and capture of a sixth native scalar."""
import argparse,gzip,json,os,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['tool','before','plugin','packet-pass','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);rows=[]
 def run(label,cmd,env=None):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True,env=env)
  (o/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=cmd,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();return q.stdout.decode()
 for name,ctype,count,descriptor,caller in [
   ('u64','unsigned long',6,'unsigned long',False),
   ('u32','unsigned int',6,'unsigned long',False),
   ('s32','int',6,'unsigned long',False),
   ('seven','unsigned long',7,'unsigned long',False),
   ('pointer','void *',6,'unsigned long',False),
   ('missing','unsigned long',6,None,False),
   ('narrow-descriptor','unsigned long',6,'unsigned int',False),
   ('existing-caller','unsigned long',6,'unsigned long',True),
 ]:
  d=o/name;d.mkdir(exist_ok=True);params=','.join('unsigned long a'+str(i)for i in range(count-1))+','+ctype+' last'
  body='return '+ '+'.join('a'+str(i)+'*'+str(3+i*2)for i in range(count-1))+'+(unsigned long)last*37;'
  source='__attribute__((noinline)) unsigned long root('+params+'){'+body+'}\n'
  if caller:source+='unsigned long caller(void){return root('+','.join(str(i+1)for i in range(count))+');}\n'
  (d/'source.c').write_text(source)
  native=source+'int main(void){return 0;}\n'
  if descriptor:native+=descriptor+' bpf_ebpfos_kop_native_argument6(void){return 0;}\n'
  (d/'native.c').write_text(native)
  run(name+'-native',['clang-18','-g','-O1','-fno-pie','-no-pie',d/'native.c','-o',d/'native'])
  run(name+'-btf',['pahole','-J',d/'native'])
  run(name+'-source',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',d/'source.c','-o',d/'source.bc'])
  run(name+'-packet',['opt-18','-load-pass-plugin='+str(a.packet_pass.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',d/'source.bc','-o',d/'packet.bc'])
  (d/'members').write_text('root\n');accepted=name in ['u64','u32','s32']
  for arm,tool in [('before',a.before),('after',a.tool)]:
   run(name+'-'+arm,[tool.resolve(),d/'packet.bc',d/'native',d/'members',d/(arm+'.bc'),d/(arm+'.json')])
   row=json.loads((d/(arm+'.json')).read_text())[0];ok=arm=='after'and accepted
   assert(row['status']=='registers_restored')==ok,(name,arm,row)
   if ok:
    assert row['captured_native_scalar_arguments']==1 and row['erased_native_arguments']==1,row
    ir=run(name+'-ir',['llvm-dis-18',d/(arm+'.bc'),'-o','-'])
    header=next(l for l in ir.splitlines()if l.startswith('define ')and '@root('in l)
    assert len(re.findall(r'%native[0-9]',header))==5,header
    assert '!"native_argument6"' in ir and '!ebpfos.source.value-abi' in header
    run(name+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/(arm+'.bc'),'-o',d/'after.o'])
    run(name+'-repeat',[a.tool.resolve(),d/(arm+'.bc'),d/'native',d/'members',d/'twice.bc',d/'twice.json'])
    run(name+'-idempotent',['llvm-diff-18',d/(arm+'.bc'),d/'twice.bc'])
   else:run(name+'-'+arm+'-unchanged',['llvm-diff-18',d/'packet.bc',d/(arm+'.bc')])
   rows.append(dict(case=name,arm=arm,status=row['status']))
  run(name+'-plugin',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-native-register-arguments,verify',d/'packet.bc','-o',d/'plugin.bc'],dict(os.environ,EBPFOS_TYPE_BTF=str(d/'native')))
  run(name+'-same',['llvm-diff-18',d/'after.bc',d/'plugin.bc'])
 (o/'summary.json').write_text(json.dumps(dict(cases=rows,source_arguments_preserved=True,execution_claim=False),indent=2)+'\n')
 print(json.dumps(dict(cases=len(rows),successful_six_argument_cases=3,refusal_cases=5,pass_matches_CLI=8)))
if __name__=='__main__':main()
