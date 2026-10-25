#!/usr/bin/env python3
"""Check typed packet elimination, native C writes/results and strict refusals."""
import argparse,gzip,json,re,subprocess,sys,struct
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--plugin',type=Path);p.add_argument('--abi',type=Path);a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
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
 # Preserve an erased integer formal when every original use is debug. The
 # native pointer is passed in the same register without adding a capability.
 # A used scalar address must still refuse.
 unused_native=native.replace('long delta','void *ignored').replace('o->value+=delta;','')
 (o/'unused-native.c').write_text(unused_native+'int main(void){return 0;}\n');run('unused-native',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',o/'unused-native.c','-o',o/'unused-native']);run('unused-btf',['pahole','-J',o/'unused-native'])
 unused_source=physical.replace('logical(struct object *o,long delta)','logical(struct object *o,void *ignored)').replace('o->value+=delta;','')
 (o/'unused.c').write_text(unused_source);run('unused-source',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-emit-llvm','-c',o/'unused.c','-o',o/'unused.bc']);unused=run('unused-source-ir',['llvm-dis-18',o/'unused.bc','-o','-']).decode()
 line=next(x for x in unused.splitlines()if x.startswith('define ')and'@logical('in x);scope=re.search(r'!dbg !(\d+)',line)[1];meta=next(x for x in unused.splitlines()if x.startswith('!'+scope+' ='));signature=re.search(r'type: !(\d+)',meta)[1]
 unused='\n'.join(x.replace(' !dbg',' "ebpfos.scalar-tail"="r1,;0:i64;" !dbg').replace(' {',' !ebpfos.source.value-abi !99999 {')if x.startswith('define ')and'@root('in x else x for x in unused.splitlines())+'\n!99999 = !{!'+signature+'}\n'
 restored_unused=transform('unused-pointer',unused,'registers_restored',o/'unused-native')
 inspect=run('unused-restored-ir',['llvm-dis-18',restored_unused,'-o','-']).decode();assert re.search(r'define i64 @root\(ptr %native0, i64(?: noundef)? %native1\)',inspect)
 # Check emitted BTF as well as IR: a stale pointer debug type would recreate
 # the live-loader failure even if the LLVM register stayed integer.
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
 from test_abi_frame_types import btf_types
 run('unused-object',['llc-18','-mtriple=bpf','-filetype=obj',restored_unused,'-o',o/'unused.o'])
 types=btf_types(o/'unused.o');root_btf=next(t for t in types.values()if t['kind']==12 and t['name']=='root')
 prototype=types[root_btf['target']];argument_type=struct.unpack_from('<II',prototype['payload'],8)[1]
 assert types[argument_type]['kind']==1 and types[argument_type]['target']==8,types[argument_type]
 if a.abi:run('unused-pointer-abi',[a.abi.resolve(),restored_unused,o/'unused-native',o/'members',o/'unused-pointer-abi.json'])
 unused_driver=driver.replace('*,long);','*,void *);').replace('ENTRY(&o,d)','ENTRY(&o,(void*)(unsigned long)d)')
 (o/'unused-driver.c').write_text(unused_driver);run('unused-oracle-obj',['clang-18','-O2','-c',o/'unused-native.c','-Dmain=unused_main','-o',o/'unused-native.o']);run('unused-oracle-link',['clang-18','-O2',o/'unused-native.o',o/'unused-driver.c','-DENTRY=root','-o',o/'unused-oracle']);run('unused-restored-link',['clang-18','-O2',restored_unused,o/'unused-driver.c','-DENTRY=root','-o',o/'unused-restored']);assert run('unused-oracle-run',[o/'unused-oracle'])==run('unused-restored-run',[o/'unused-restored'])
 # Even an unused register cannot discard a declared caller obligation.
 definition=next(x for x in unused.splitlines()if x.startswith('define ')and'@root('in x)
 root_scope=re.search(r'!dbg !(\d+)',definition)[1]
 variable=next(x for x in unused.splitlines()if '!DILocalVariable('in x and 'arg: 1,'in x and 'scope: !'+root_scope+','in x)
 contracted=unused.replace(variable,variable[:-1]+', annotations: !99994)')+'!99994 = !{!99993}\n!99993 = !{!"btf_decl_tag", !"arg:max:7"}\n'
 transform('unused-pointer-contract',contracted,'erased_argument_contract',o/'unused-native')
 used=unused
 # Add a real arithmetic use to the otherwise erased physical integer formal.
 definition=next(x for x in used.splitlines()if x.startswith('define ')and'@root('in x);first=re.search(r'@root\(i64(?: [^%,]+)* (%[0-9A-Za-z_.]+),',definition)[1]
 start=used.index(definition);end=used.index('\n}',start);part=used[start:end];ret=re.search(r'ret i64 (%[0-9A-Za-z_.]+)',part)
 part=part[:ret.start()]+f'%used = add i64 {ret[1]}, {first}\n  ret i64 %used'+part[ret.end():];used=used[:start]+part+used[end:]
 transform('used-pointer-bits',used,'register_type',o/'unused-native')

 # This payload was already an address word in the checked source body.
 # Restoring a native entry must preserve its scalar register representation.
 address=text.replace(' !ebpfos.source.value-abi !99999',
     ' !ebpfos.scalar-tail.addresses !99995 !ebpfos.source.value-abi !99999')+'!99995 = !{i32 0}\n'
 word=transform('address-word',address,'registers_restored')
 word_ir=run('address-word-ir',['llvm-dis-18',word,'-o','-']).decode()
 header=next(line for line in word_ir.splitlines()if line.startswith('define ')and'@root('in line)
 assert re.search(r'@root\(i64 "ebpfos.address.word" %native0, i64(?: noundef)? %native1\)',header),header
 assert 'inttoptr i64 %native0' in word_ir
 run('address-word-link',['clang-18','-O2',word,o/'driver.c','-DENTRY=root','-o',o/'address-word'])
 assert run('address-word-oracle',[o/'oracle'])==run('address-word-run',[o/'address-word'])
 # An address word needs only the source/native fields actually embedded in
 # its complete use graph. Renaming an unused field preserves the accessed
 # value field; renaming or moving that value field must refuse the draft.
 field_view=address.replace('name: "guard"','name: "unused_source_guard"')
 checked_word=transform('address-used-field',field_view,'registers_restored')
 checked_report=json.loads((o/'address-used-field.json').read_bytes())[0]
 assert checked_report['address_field_layout_formals']==1
 run('address-used-field-link',['clang-18','-O2',checked_word,o/'driver.c','-DENTRY=root','-o',o/'address-used-field'])
 assert run('address-used-field-oracle',[o/'oracle'])==run('address-used-field-run',[o/'address-used-field'])
 if a.abi:run('address-used-field-abi',[a.abi.resolve(),checked_word,o/'native',o/'members',o/'address-used-field-abi.json'])
 # Retain an already typed pointer while packing the scalar argument.
 prefix_source=physical.replace('long root(long delta,const struct frame *p){struct object *o=(struct object*)read_packet(p);',
     'long root(struct object *o,const struct frame *p){long delta=(long)read_packet(p);')
 def prefix_fixture(label,source):
  (o/(label+'.c')).write_text(source)
  run(label+'-source',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-emit-llvm','-c',o/(label+'.c'),'-o',o/(label+'.bc')])
  ir=run(label+'-ir',['llvm-dis-18',o/(label+'.bc'),'-o','-']).decode()
  header=next(line for line in ir.splitlines()if line.startswith('define ')and'@logical('in line)
  scope=re.search(r'!dbg !(\d+)',header)[1]
  node=next(line for line in ir.splitlines()if line.startswith('!'+scope+' ='))
  signature=re.search(r'type: !(\d+)',node)[1]
  ir='\n'.join(line.replace(' !dbg',' "ebpfos.scalar-tail"="r0,;1:i64;" !dbg').replace(' {',' !ebpfos.source.value-abi !99999 {')
      if line.startswith('define ')and'@root('in line else line for line in ir.splitlines())+'\n!99999 = !{!'+signature+'}\n'
  return ir.replace('name: "guard"','name: "unused_source_guard"')
 prefix=prefix_fixture('prefix',prefix_source)
 for label,ctype in [('void','void'),('byte','unsigned char')]:
  erased_prefix=prefix_fixture(label+'-prefix',prefix_source.replace(
      'root(struct object *o,const struct frame *p){',
      'root('+ctype+' *raw,const struct frame *p){struct object *o=(struct object*)raw;'))
  transform(label+'-prefix-refused',erased_prefix,'source_prototype_layout')
 # Packet reconstruction uses the same per-field ABI comparison as ordinary
 # registers. Extra unused storage supplies no memory capability.
 for label,fields,accepted in [
     ('smaller','long value;',True),
     ('larger','long value;long guard;long tail;',True),
     ('moved','long guard;long value;long tail;',False),
     ('narrow','int value;long guard;long tail;',False)]:
  name='address-native-'+label;image=o/(name+'-native')
  native_source=native.replace(schema,'struct object {'+fields+'};\n')
  (o/(name+'-native.c')).write_text(native_source+'int main(void){return 0;}\n')
  run(name+'-native',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',o/(name+'-native.c'),'-o',image])
  run(name+'-btf',['pahole','-J',image])
  output=transform(name,field_view,'registers_restored'if accepted else'address_field_layout',image)
  pointer_output=transform(name+'-pointer',prefix,'registers_restored'if accepted else'address_field_layout',image)
  if not accepted:continue
  inspect=run(name+'-ir',['llvm-dis-18',output,'-o','-']).decode()
  header=next(line for line in inspect.splitlines()if line.startswith('define ')and'@root('in line)
  assert 'i64 "ebpfos.address.word" %native0'in header,header
  if a.abi:run(name+'-abi',[a.abi.resolve(),output,image,o/'members',o/(name+'-abi.json')])
  pointer_ir=run(name+'-pointer-ir',['llvm-dis-18',pointer_output,'-o','-']).decode()
  pointer_header=next(line for line in pointer_ir.splitlines()if line.startswith('define ')and'@root('in line)
  assert re.search(r'@root\(ptr[^,]* %native0,',pointer_header),pointer_header
  if a.abi:run(name+'-pointer-abi',[a.abi.resolve(),pointer_output,image,o/'members',o/(name+'-pointer-abi.json')])
  harness='''#include <stdio.h>
struct object {FIELDS};extern long root(struct object*,long);
int main(void){for(long v=-64;v<=64;v++)for(long d=-16;d<=16;d++){
struct {long before;struct object object;long after;} s={0x4321,{0},0x1234};
s.object.value=v;long r=root(&s.object,d);printf("%ld",r);
for(unsigned long i=0;i<sizeof s;i++)printf(",%02x",((unsigned char*)&s)[i]);puts("");}return 0;}
'''.replace('FIELDS',fields)
  (o/(name+'-driver.c')).write_text(harness)
  run(name+'-oracle-obj',['clang-18','-O2','-c',o/(name+'-native.c'),'-Dmain=unused_main','-o',o/(name+'-native.o')])
  run(name+'-oracle',['clang-18','-O2',o/(name+'-native.o'),o/(name+'-driver.c'),'-o',o/(name+'-oracle')])
  run(name+'-host',['clang-18','-O2',output,o/(name+'-driver.c'),'-o',o/(name+'-host')])
  run(name+'-pointer-host',['clang-18','-O2',pointer_output,o/(name+'-driver.c'),'-o',o/(name+'-pointer-host')])
  assert run(name+'-oracle-run',[o/(name+'-oracle')])==run(name+'-host-run',[o/(name+'-host')])
  assert run(name+'-pointer-oracle',[o/(name+'-oracle')])==run(name+'-pointer-run',[o/(name+'-pointer-host')])
  if a.plugin:
   run(name+'-automatic',['env','EBPFOS_TYPE_BTF='+str(image),'opt-18','-mtriple=bpf','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-native-register-arguments',o/(name+'.bc'),'-o',o/(name+'-automatic.bc')])
   run(name+'-automatic-equal',['llvm-diff-18',output,o/(name+'-automatic.bc')])
   checks.append(dict(control=name+'-automatic',status='registers_restored'))
   run(name+'-pointer-automatic',['env','EBPFOS_TYPE_BTF='+str(image),'opt-18','-mtriple=bpf','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-native-register-arguments',o/(name+'-pointer.bc'),'-o',o/(name+'-pointer-automatic.bc')])
   run(name+'-pointer-automatic-equal',['llvm-diff-18',pointer_output,o/(name+'-pointer-automatic.bc')])
   checks.append(dict(control=name+'-pointer-automatic',status='registers_restored'))
 refused=transform('address-changed-field',field_view.replace('name: "value"','name: "different_value"'),'address_field_layout')
 refused_ir=run('address-changed-field-ir',['llvm-dis-18',refused,'-o','-']).decode()
 assert '"ebpfos.scalar-tail"'in refused_ir and '@root.packed'not in refused_ir
 for label,descriptor in [('duplicate','i32 0, i32 0'),('outside','i32 2'),
                          ('register','i32 1'),('nonnumeric','!"0"')]:
  transform('address-'+label,address.replace('!99995 = !{i32 0}','!99995 = !{'+descriptor+'}'),
      'packet_address_descriptor')
 if a.abi:
  run('address-word-abi',[a.abi.resolve(),word,o/'native',o/'members',o/'address-word-abi.json'])
  stripped=word_ir.replace(' "ebpfos.address.word"','')
  (o/'unmarked-address.ll').write_text(stripped)
  run('unmarked-address-assemble',['llvm-as-18',o/'unmarked-address.ll','-o',o/'unmarked-address.bc'])
  run('unmarked-address-abi',[a.abi.resolve(),o/'unmarked-address.bc',o/'native',o/'members',o/'unmarked-address-abi.json'],ok=False)

 # A retained scalar slot carries a checked caller bound and the source
 # scope can carry synchronization effects. Neither belongs to the temporary
 # packet ABI, and neither may disappear when restoring native registers.
 tagged=physical.replace('long root(long delta,',
     'long root(long delta __attribute__((btf_decl_tag("arg:max:7"))),')
 tagged=tagged.replace('long root(', '__attribute__((btf_decl_tag("context_acquire:o"))) long root(',1)
 (o/'tagged.c').write_text(tagged)
 run('tagged-source',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-emit-llvm','-c',o/'tagged.c','-o',o/'tagged.bc'])
 tagged=run('tagged-ir',['llvm-dis-18',o/'tagged.bc','-o','-']).decode()
 line=next(x for x in tagged.splitlines()if x.startswith('define ')and'@logical('in x)
 ident=re.search(r'!dbg !(\d+)',line)[1];node=next(x for x in tagged.splitlines()if x.startswith('!'+ident+' ='));signature=re.search(r'type: !(\d+)',node)[1]
 tagged='\n'.join(x.replace(' !dbg',' "ebpfos.scalar-tail"="r1,;0:i64;" !dbg').replace(' {',' !ebpfos.source.value-abi !99999 {')if x.startswith('define ')and'@root('in x else x for x in tagged.splitlines())+'\n!99999 = !{!'+signature+'}\n'
 result=transform('retained-contracts',tagged,'registers_restored')
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
 from test_abi_frame_types import btf_types
 run('tagged-object',['llc-18','-mtriple=bpf','-filetype=obj',result,'-o',o/'tagged.o'])
 types=btf_types(o/'tagged.o');functions={i:t['name']for i,t in types.items()if t['kind']==12}
 tags={(functions.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0])for t in types.values()if t['kind']==17}
 assert ('root','arg:max:7',1)in tags and ('root','arg:max:7',0)not in tags,tags
 assert ('root','context_acquire:o',-1)in tags,tags
 restored_text=run('tagged-restored-ir',['llvm-dis-18',result,'-o','-']).decode()
 header=next(x for x in restored_text.splitlines()if x.startswith('define ')and'@root('in x)
 scope=re.search(r'!dbg !(\d+)',header)[1];nodes={m[1]:m[2]for m in re.finditer(r'^!(\d+) = (.*)$',restored_text,re.M)}
 signature=re.search(r'type: !(\d+)',nodes[scope])[1]
 transport=re.search(r'!ebpfos.source.transport-abi !(\d+)',header)[1]
 assert nodes[transport]=='!{!'+signature+'}',(nodes[transport],signature)
 # An argument-size tag names a physical register before restoration; its
 # count must follow the same permutation as that register.
 sized_native=schema+'long root(struct object *o,unsigned n,long delta){if(n<sizeof(*o))return 0;o->value+=delta;return o->value;}\nint main(void){return 0;}\n'
 (o/'sized-native.c').write_text(sized_native);run('sized-native',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',o/'sized-native.c','-o',o/'sized-native']);run('sized-btf',['pahole','-J',o/'sized-native'])
 sized=schema+'struct frame{unsigned long slot;};\n__attribute__((noinline)) unsigned long read_packet(const struct frame *p){return p->slot;}\nlong logical(struct object *o,unsigned n,long delta){if(n<sizeof(*o))return 0;o->value+=delta;return o->value;}\nlong root(unsigned n,struct object *o __attribute__((btf_decl_tag("arg:sz:0"))),const struct frame *p){long delta=read_packet(p);if(n<sizeof(*o))return 0;o->value+=delta;return o->value;}\n'
 (o/'sized.c').write_text(sized);run('sized-source',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-emit-llvm','-c',o/'sized.c','-o',o/'sized.bc']);sized=run('sized-ir',['llvm-dis-18',o/'sized.bc','-o','-']).decode()
 line=next(x for x in sized.splitlines()if x.startswith('define ')and'@logical('in x);ident=re.search(r'!dbg !(\d+)',line)[1];node=next(x for x in sized.splitlines()if x.startswith('!'+ident+' ='));signature=re.search(r'type: !(\d+)',node)[1]
 sized='\n'.join(x.replace(' !dbg',' "ebpfos.scalar-tail"="r1,0,;2:i64;" !dbg').replace(' {',' !ebpfos.source.value-abi !99999 {')if x.startswith('define ')and'@root('in x else x for x in sized.splitlines())+'\n!99999 = !{!'+signature+'}\n'
 result=transform('permuted-size-contract',sized,'registers_restored',o/'sized-native')
 run('sized-object',['llc-18','-mtriple=bpf','-filetype=obj',result,'-o',o/'sized.o']);types=btf_types(o/'sized.o');functions={i:t['name']for i,t in types.items()if t['kind']==12};tags={(functions.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0])for t in types.values()if t['kind']==17}
 assert ('root','arg:sz:1',0)in tags and ('root','arg:sz:0',0)not in tags,tags
 transform('count-in-packet',sized.replace('!"arg:sz:0"','!"arg:sz:2"'),'packet_size_contract',o/'sized-native')
 # Packet restoration must apply the same unused-address rule as the cold
 # entry audit. Neither an incomplete pointee nor unobserved nested field
 # layout grants a capability to a wholly unused integer register.
 for kind in ['opaque','record']:
  native_record='struct hidden;' if kind=='opaque' else 'struct hidden {long a,b;};'
  source_record='struct hidden;' if kind=='opaque' else 'struct hidden {long b,a;};'
  native_source=native_record+'\nlong root(struct hidden *ignored,long a,long b,long c,long d,long unused){return a+b+c+d;}\nint main(void){return 0;}\n'
  (o/(kind+'-native.c')).write_text(native_source)
  run(kind+'-native',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',o/(kind+'-native.c'),'-o',o/(kind+'-native')])
  run(kind+'-native-btf',['pahole','-J',o/(kind+'-native')])
  packet_source=source_record+'\nstruct frame {unsigned long first,second;};\nlong logical(struct hidden *ignored,long a,long b,long c,long d,long unused){return a+b+c+d;}\nlong root(unsigned long ignored,long a,long b,long c,const struct frame *p){return a+b+c+p->first;}\n'
  (o/(kind+'-packet.c')).write_text(packet_source)
  run(kind+'-packet',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-emit-llvm','-c',o/(kind+'-packet.c'),'-o',o/(kind+'-packet.bc')])
  source=run(kind+'-packet-ir',['llvm-dis-18',o/(kind+'-packet.bc'),'-o','-']).decode()
  definition=next(line for line in source.splitlines()if line.startswith('define ')and'@logical('in line)
  ident=re.search(r'!dbg !(\d+)',definition)[1]
  node=next(line for line in source.splitlines()if line.startswith('!'+ident+' ='))
  signature=re.search(r'type: !(\d+)',node)[1]
  source='\n'.join(line.replace(' !dbg',' "ebpfos.scalar-tail"="r0,1,2,3,;4:i64;5:i64;" !dbg').replace(' {',' !ebpfos.source.value-abi !99999 {')if line.startswith('define ')and'@root('in line else line for line in source.splitlines())+'\n!99999 = !{!'+signature+'}\n'
  lowered=transform('unused-'+kind+'-register',source,'registers_restored',o/(kind+'-native'))
  native_ir=run(kind+'-lowered-ir',['llvm-dis-18',lowered,'-o','-']).decode()
  header=next(line for line in native_ir.splitlines()if line.startswith('define ')and'@root('in line)
  assert header.count(',')==4 and re.search(r'@root\(i64(?: noundef)? %native0,',header),header
  (o/(kind+'-driver.c')).write_text('''#include <stdio.h>
struct hidden;extern long root(struct hidden*,long,long,long,long,long);
int main(void){for(long i=0;i<4096;++i)printf("%ld\\n",root(0,i%31-15,i%37-18,i%41-20,i%43-21,i));return 0;}
''')
  run(kind+'-oracle-object',['clang-18','-O2','-c',o/(kind+'-native.c'),'-Dmain=unused_main','-o',o/(kind+'-oracle.o')])
  run(kind+'-oracle-link',['clang-18','-O2',o/(kind+'-oracle.o'),o/(kind+'-driver.c'),'-o',o/(kind+'-oracle')])
  run(kind+'-restored-link',['clang-18','-O2',lowered,o/(kind+'-driver.c'),'-o',o/(kind+'-restored')])
  assert run(kind+'-oracle-run',[o/(kind+'-oracle')])==run(kind+'-restored-run',[o/(kind+'-restored')])
  # A live word with that source pointer spelling must keep refusing.
  header=next(line for line in source.splitlines()if line.startswith('define ')and'@root('in line)
  ignored=re.search(r'@root\(i64[^%,]*(%[0-9A-Za-z_.]+),',header)[1]
  start=source.index(header);end=source.index('\n}',start);body=source[start:end]
  ret=re.search(r'ret i64 (%[0-9A-Za-z_.]+)',body)
  body=body[:ret.start()]+f'%observed.address = add i64 {ret[1]}, {ignored}\n  ret i64 %observed.address'+body[ret.end():]
  refused=transform('used-'+kind+'-register',source[:start]+body+source[end:],'source_prototype_layout',o/(kind+'-native'))
  before_ir=run(kind+'-refused-before',['llvm-dis-18',o/('used-'+kind+'-register.bc'),'-o','-']).decode()
  after_ir=run(kind+'-refused-after',['llvm-dis-18',refused,'-o','-']).decode()
  assert before_ir.splitlines()[1:]==after_ir.splitlines()[1:]
 if a.plugin:
  import os
  # The automatic producer applies the identical checked restoration and
  # refuses an existing packed caller without publishing a partial draft.
  for label in ['positive','unused-pointer','used-pointer-bits','address-word','address-duplicate','address-outside',
                'address-register','address-nonnumeric',
                'retained-contracts','permuted-size-contract','existing-caller',
                'unused-opaque-register','used-opaque-register',
                'unused-record-register','used-record-register']:
   image=o/('sized-native'if label=='permuted-size-contract'else'native')
   if label in ['unused-pointer','used-pointer-bits']:image=o/'unused-native'
   if label.startswith(('unused-','used-')) and label.endswith('-register'):image=o/(label.split('-')[1]+'-native')
   refused=label=='existing-caller' or label.startswith('used-') or (label.startswith('address-') and label!='address-word')
   output=o/(label+'-plugin.bc');command=['opt-18','-mtriple=bpf','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-native-register-arguments,verify',str(o/(label+'.bc')),'-o',str(output)]
   process=subprocess.run(command,env={**os.environ,'EBPFOS_TYPE_BTF':str(image)},capture_output=True)
   (o/(label+'-plugin.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=process.returncode)).encode()+b'\n'+process.stdout+process.stderr));assert process.returncode==0,process.stderr.decode()
   report=json.loads(process.stdout);assert report['native_register_arguments']==(0 if refused else 1),report
   actual=run(label+'-plugin-ir',['llvm-dis-18',output,'-o','-']).decode()
   assert ('@root.packed('not in actual)
   if refused:
    assert 'ebpfos.scalar-tail'in actual
    if label=='existing-caller':assert '@caller('in actual
   else:assert '"ebpfos.scalar-tail"='not in actual
   checks.append(dict(control=label+'-automatic',status='refused_without_mutation'if refused else'registers_restored'))
 result=dict(controls=checks,host_state_pairs=9*129*33+2*4096,return_and_state_match=True,eliminated_control_packet_allocas_after=0,eliminated_control_packet_casts_after=0,eliminated_control_extra_calls_after=0,retained_control_packet_allocas_after=retained_report['packet_allocas_remaining'],kvm=False);(o/'summary.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()));print(json.dumps(result))
if __name__=='__main__':main()
