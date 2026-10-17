#!/usr/bin/env python3
"""Check typed packet elimination, native C writes/results and strict refusals."""
import argparse,gzip,json,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
 def run(label,args,ok=True):
  cmd=list(map(str,args));r=subprocess.run(cmd,capture_output=True);(o/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=cmd,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));assert(r.returncode==0)==ok,(label,r.stderr.decode());return r.stdout
 schema='struct object {long value;long guard;};\n';native=schema+'__attribute__((noinline)) long root(struct object *o,long delta){o->value+=delta;return o->value*7;}\n'
 (o/'native.c').write_text(native+'int main(void){return 0;}\n');run('native',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',o/'native.c','-o',o/'native']);run('btf',['pahole','-J',o/'native'])
 physical=schema+'struct frame {unsigned long slot;};\n__attribute__((noinline)) unsigned long read_packet(const struct frame *p){return p->slot;}\nlong logical(struct object *o,long delta){o->value+=delta;return o->value*7;}\nlong root(long delta,const struct frame *p){struct object *o=(struct object*)read_packet(p);o->value+=delta;return o->value*7;}\n'
 (o/'packed.c').write_text(physical);run('source',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-emit-llvm','-c',o/'packed.c','-o',o/'packed.bc']);text=run('source-ir',['llvm-dis-18',o/'packed.bc','-o','-']).decode();line=next(x for x in text.splitlines()if x.startswith('define ')and'@logical('in x);scope=re.search(r'!dbg !(\d+)',line)[1];meta=next(x for x in text.splitlines()if x.startswith('!'+scope+' ='));signature=re.search(r'type: !(\d+)',meta)[1]
 text='\n'.join(x.replace(' !dbg',' "ebpfos.scalar-tail"="r1,;0:i64;" !dbg').replace(' {',' !ebpfos.source.value-abi !99999 !ebpfos.source.write.fields !99996 !ebpfos.source.write.ranges !99997 !ebpfos.source.write.globals !99998 {')if x.startswith('define ')and'@root('in x else x for x in text.splitlines())+'\n!99999 = !{!'+signature+'}\n!99996 = !{}\n!99997 = !{}\n!99998 = !{}\n'
 checks=[]
 def transform(label,source,expected,image=None):
  (o/(label+'.ll')).write_text(source);run(label+'-assemble',['llvm-as-18',o/(label+'.ll'),'-o',o/(label+'.bc')]);(o/'members').write_text('root\n');out=o/(label+'-out.bc');run(label+'-restore',[a.tool.resolve(),o/(label+'.bc'),image or o/'native',o/'members',out,o/(label+'.json')]);report=json.loads((o/(label+'.json')).read_bytes())[0];assert report['status']==expected,report;checks.append(dict(control=label,status=report['status']));return out
 restored=transform('positive',text,'registers_restored');after=run('restored-ir',['llvm-dis-18',restored,'-o','-']).decode();root=re.search(r'^define [^\n]*@root\([^\n]*\{\n(.*?)^}',after,re.M|re.S)[1];owner=re.search(r'!ebpfos.source.write.function !(\d+)',root)[1];assert re.search(r'^!'+owner+r' = !\{!"root",',after,re.M)
 machine='\n'.join(line for line in root.splitlines()if '@llvm.dbg.'not in line);assert 'alloca 'not in machine and 'inttoptr 'not in machine and 'ptrtoint 'not in machine and 'call 'not in machine and 'root.packed'not in after
 driver='''#include <stdio.h>
struct object {long value;long guard;};extern long ENTRY(struct object*,long);
int main(void){for(long v=-64;v<=64;v++)for(long d=-16;d<=16;d++){struct object o={v,0x1234};long r=ENTRY(&o,d);printf("%ld,%ld,%ld\\n",r,o.value,o.guard);}return 0;}
''';(o/'driver.c').write_text(driver)
 # Native and restored entry are compiled independently from original C and
 # transformed IR; compare complete return and both writable/guard words.
 run('oracle',['clang-18','-O2','-g','-c',o/'native.c','-Dmain=unused_main','-o',o/'native.o']);run('oracle-link',['clang-18','-O2',o/'native.o',o/'driver.c','-DENTRY=root','-o',o/'oracle']);run('restored-link',['clang-18','-O2',restored,o/'driver.c','-DENTRY=root','-o',o/'restored']);assert run('oracle-run',[o/'oracle'])==run('restored-run',[o/'restored'])
 # A declared readonly consumer can retain the private storage without
 # changing the public ABI. Its loads must survive for ordinary verification.
 opaque=re.sub(r'^define [^\n]*@read_packet\([^\n]*\{\n.*?^}',
               'declare i64 @read_packet(ptr nocapture readonly)',text,flags=re.M|re.S)
 retained=transform('retained-private-packet',opaque,'registers_restored')
 retained_report=json.loads((o/'retained-private-packet.json').read_bytes())[0]
 assert not retained_report['packet_eliminated'] and retained_report['packet_allocas_remaining']>0
 retained_ir=run('retained-private-ir',['llvm-dis-18',retained,'-o','-']).decode()
 assert 'root.packed'not in retained_ir and 'call i64 @read_packet' in retained_ir
 (o/'consumer.c').write_text('struct frame {unsigned long slot;}; unsigned long read_packet(const struct frame *p){return p->slot;}\n')
 run('retained-link',['clang-18','-O2',retained,o/'consumer.c',o/'driver.c','-DENTRY=root','-o',o/'retained'])
 assert run('oracle-repeat',[o/'oracle'])==run('retained-run',[o/'retained'])
 narrow=re.sub(r'target datalayout = "[^"]*"', 'target datalayout = "e-p:32:32-i64:64"',text)
 run('native32',['clang-18','-target','i386-unknown-linux-gnu','-g','-O1','-fno-eliminate-unused-debug-types','-nostdlib','-fno-pie','-no-pie','-Wl,-e,root',o/'native.c','-o',o/'native32']);run('btf32',['pahole','-J',o/'native32'])
 transform('pointer-width',narrow,'pointer_storage_size',o/'native32')
 transform('duplicate-index',text.replace('r1,;0:i64;','r0,;0:i64;'),'packet_descriptor')
 transform('wrong-width',text.replace('r1,;0:i64;','r1,;0:i32;'),'packet_native_type')
 transform('wrong-record',text.replace('name: "object"','name: "other"'),'source_prototype_layout')
 # A real existing caller must not silently continue through a private copy.
 extra='\ndefine i64 @caller(i64 %delta,ptr %packet){ %v=call i64 @root(i64 %delta,ptr %packet)\n ret i64 %v\n}\n';transform('existing-caller',text+extra,'existing_packed_callers')
 transform('no-packet',text.replace(' "ebpfos.scalar-tail"="r1,;0:i64;"',''),'already_registers')
 # An erased integer formal may receive a native pointer only when every
 # original use is debug. A used scalar address must still refuse.
 unused_native=native.replace('long delta','void *ignored').replace('o->value+=delta;','')
 (o/'unused-native.c').write_text(unused_native+'int main(void){return 0;}\n');run('unused-native',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',o/'unused-native.c','-o',o/'unused-native']);run('unused-btf',['pahole','-J',o/'unused-native'])
 unused_source=physical.replace('logical(struct object *o,long delta)','logical(struct object *o,void *ignored)').replace('o->value+=delta;','')
 (o/'unused.c').write_text(unused_source);run('unused-source',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-emit-llvm','-c',o/'unused.c','-o',o/'unused.bc']);unused=run('unused-source-ir',['llvm-dis-18',o/'unused.bc','-o','-']).decode()
 line=next(x for x in unused.splitlines()if x.startswith('define ')and'@logical('in x);scope=re.search(r'!dbg !(\d+)',line)[1];meta=next(x for x in unused.splitlines()if x.startswith('!'+scope+' ='));signature=re.search(r'type: !(\d+)',meta)[1]
 unused='\n'.join(x.replace(' !dbg',' "ebpfos.scalar-tail"="r1,;0:i64;" !dbg').replace(' {',' !ebpfos.source.value-abi !99999 {')if x.startswith('define ')and'@root('in x else x for x in unused.splitlines())+'\n!99999 = !{!'+signature+'}\n'
 restored_unused=transform('unused-pointer',unused,'registers_restored',o/'unused-native')
 inspect=run('unused-restored-ir',['llvm-dis-18',restored_unused,'-o','-']).decode();assert re.search(r'define i64 @root\(ptr %native0, ptr %native1\)',inspect)
 unused_driver=driver.replace('*,long);','*,void *);').replace('v++)for(long d=-16;d<=16;d++)','v++)').replace('ENTRY(&o,d)','ENTRY(&o,(void*)0)')
 (o/'unused-driver.c').write_text(unused_driver);run('unused-oracle-obj',['clang-18','-O2','-c',o/'unused-native.c','-Dmain=unused_main','-o',o/'unused-native.o']);run('unused-oracle-link',['clang-18','-O2',o/'unused-native.o',o/'unused-driver.c','-DENTRY=root','-o',o/'unused-oracle']);run('unused-restored-link',['clang-18','-O2',restored_unused,o/'unused-driver.c','-DENTRY=root','-o',o/'unused-restored']);assert run('unused-oracle-run',[o/'unused-oracle'])==run('unused-restored-run',[o/'unused-restored'])
 used=unused
 # Add a real arithmetic use to the otherwise erased physical integer formal.
 definition=next(x for x in used.splitlines()if x.startswith('define ')and'@root('in x);first=re.search(r'@root\(i64(?: [^%,]+)* (%[0-9A-Za-z_.]+),',definition)[1]
 start=used.index(definition);end=used.index('\n}',start);part=used[start:end];ret=re.search(r'ret i64 (%[0-9A-Za-z_.]+)',part)
 part=part[:ret.start()]+f'%used = add i64 {ret[1]}, {first}\n  ret i64 %used'+part[ret.end():];used=used[:start]+part+used[end:]
 transform('used-pointer-bits',used,'register_type',o/'unused-native')
 result=dict(controls=checks,host_state_pairs=2*129*33+129,return_and_state_match=True,eliminated_control_packet_allocas_after=0,eliminated_control_packet_casts_after=0,eliminated_control_extra_calls_after=0,retained_control_packet_allocas_after=retained_report['packet_allocas_remaining'],kvm=False);(o/'summary.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()));print(json.dumps(result))
if __name__=='__main__':main()
