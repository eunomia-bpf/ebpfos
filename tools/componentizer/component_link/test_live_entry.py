#!/usr/bin/env python3
"""Exercise the generic source/native ABI boundary with synthetic C types."""
import argparse,json,subprocess,tempfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('tool',type=Path);p.add_argument('--pahole',default='pahole');a=p.parse_args();tool=a.tool.resolve();checks=[]
 def check(name,value):
  checks.append((name,int(bool(value))))
  if not value:raise AssertionError(name)
 with tempfile.TemporaryDirectory(prefix='live-entry-') as d:
  w=Path(d)
  schema='''typedef unsigned long word;
struct object { word value; struct object *next; };
__attribute__((noinline)) long number(long x){return x-3;}
__attribute__((noinline)) _Bool boolean(_Bool x){return !x;}
__attribute__((noinline)) word read_object(struct object *p){return p->value;}
__attribute__((noinline)) void no_result(word x){(void)x;}
__attribute__((noinline)) void *address(void *p){return p;}
__attribute__((noinline)) word byte_read(word i){return i;}
__attribute__((noinline)) word native_signature(struct object *p){return p->value;}
__attribute__((noinline)) long packed_sum(long a,int b,word c){return a+b+c;}
__attribute__((noinline)) long sum_signature(long a,int b,word c){return a+b+c;}
struct scalar_record {word value;};
__attribute__((noinline)) struct scalar_record record_result(word x){return (struct scalar_record){x};}
'''
  # One scalar-result family, covering both BTF enum kinds and every native
  # register width. The oracle is the same C source compiled for the host.
  enum_functions=[]
  for bits,base in [(8,'char'),(16,'short'),(32,'int'),(64,'long long')]:
   for signed in [False,True]:
    name='enum_result_'+('s' if signed else 'u')+str(bits)
    low='(-'+str((1 << (bits-1))-1)+'LL-1LL)' if signed else '0ULL'
    high=str((1 << (bits-int(signed)))-1)+('LL' if signed else 'ULL')
    schema+=f'enum {name}_type : {"signed" if signed else "unsigned"} {base} {{ {name}_low={low}, {name}_high={high} }};\n'
    schema+=f'__attribute__((noinline)) enum {name}_type {name}(word x){{return x&1?{name}_high:{name}_low;}}\n'
    enum_functions.append(name)
  (w/'native.c').write_text(schema+'int main(void){return 0;}\n')
  subprocess.run(['clang-18','-O0','-g','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',w/'native.c','-o',w/'native'],check=True,capture_output=True)
  subprocess.run([a.pahole,'-J',w/'native'],check=True,capture_output=True)
  def run(label,source,symbol,expected,unnamed=False,packet=None,writes=False,inlined=True,witnesses=None):
   (w/(label+'.c')).write_text(source)
   subprocess.run(['clang-18','-target','bpf','-O1','-g','-fno-eliminate-unused-debug-types','-emit-llvm','-c',w/(label+'.c'),'-o',w/(label+'.bc')],check=True,capture_output=True)
   if unnamed or packet or writes:
    text=subprocess.check_output(['llvm-dis-18',w/(label+'.bc'),'-o','-'],text=True)
    if unnamed:text='\n'.join(line.replace('local_unnamed_addr ','').replace('unnamed_addr ','').replace(' constant [4',' unnamed_addr constant [4') if line.startswith('@missing_bytes = ') else line for line in text.splitlines())
    if packet:
     import re
     logical_name,description=packet
     definition=next(line for line in text.splitlines() if line.startswith('define ') and '@'+logical_name+'(' in line)
     scope=re.search(r'!dbg !(\d+)',definition)[1]
     metadata=next(line for line in text.splitlines() if line.startswith('!'+scope+' ='))
     signature=re.search(r'type: !(\d+)',metadata)[1]
     text='\n'.join(line.replace(' !dbg',' "ebpfos.scalar-tail"="'+description+'" !dbg').replace(' {',' !ebpfos.source.value-abi !999999 {') if line.startswith('define ') and '@'+symbol+'(' in line else line for line in text.splitlines())
     text+='\n!999999 = !{!'+signature+'}\n'
    if writes:
     text='\n'.join(line.replace(' {',' !ebpfos.source.write.fields !999998 !ebpfos.source.write.ranges !999997 !ebpfos.source.write.globals !999996 {') if line.startswith('define ') and '@'+symbol+'(' in line else line for line in text.splitlines())
     text+='\n!999998 = !{}\n!999997 = !{}\n!999996 = !{}\n'
    (w/(label+'.ll')).write_text(text)
    subprocess.run(['llvm-as-18',w/(label+'.ll'),'-o',w/(label+'.bc')],check=True,capture_output=True)
   r=subprocess.run([tool,w/(label+'.bc'),w/'native',symbol,w/(label+'-out.bc'),w/(label+'.json')],capture_output=True)
   report=json.loads((w/(label+'.json')).read_text());check(label+' verdict',report['status']==expected)
   if witnesses is not None:
    names={r['symbol'] for r in report['kernel_storage'] if r['status']=='source initializer only'}
    check(label+' erased initializer names remain owned',names==set(witnesses))
   if expected=='prepared_for_entry_verification':
    check(label+' is not execution evidence',not report['verified'] and not report['activated'])
    subprocess.run(['llvm-diff-18',w/(label+'.bc'),w/(label+'-out.bc'),symbol],check=True,capture_output=True)
    check(label+' source body preserved',r.returncode==0)
    text=subprocess.check_output(['llvm-dis-18',w/(label+'-out.bc'),'-o','-'],text=True)
    check(label+' adapter argument named','define i64 @ebpfos_live_entry(ptr %ctx)' in text)
    adapter=text.split('define i64 @ebpfos_live_entry(',1)[1].split('\n}',1)[0]
    check(label+' entry call follows input contract',report.get('entry_body_inlined')==inlined and ('@'+symbol+'(' not in adapter)==inlined)
    if writes:
     check(label+' copied store retains source write owner','store i64 ' in adapter and '!ebpfos.source.write.function' in adapter)
    if packet:
     adapter=text.split('define i64 @ebpfos_live_entry(',1)[1].split('\n}',1)[0]
     fields=1 if packet[0]=='native_signature' else 2
     driver='''#include <stdint.h>
extern unsigned long ebpfos_live_entry(unsigned long *);
int main(void){struct object {unsigned long value;struct object *next;} object={42,0};
unsigned long context[]={(uintptr_t)&object};return ebpfos_live_entry(context)!=42;}
''' if fields==1 else '''extern unsigned long ebpfos_live_entry(unsigned long *);
int main(void){unsigned long context[]={(unsigned long)-3,7,11};return ebpfos_live_entry(context)!=15;}
'''
     (w/(label+'-driver.c')).write_text(driver)
     subprocess.run(['clang-18','-target','x86_64-unknown-linux-gnu','-O2',w/(label+'-out.bc'),w/(label+'-driver.c'),'-o',w/(label+'-host')],check=True,capture_output=True)
     comparison=subprocess.run([w/(label+'-host')],capture_output=True)
     check(label+f' native ABI differential rc {comparison.returncode}',comparison.returncode==0)
     check(label+' physical packet constructed',f'alloca [{fields} x i64]' in adapter)
     if fields==1:check(label+' native pointer stored with authority','store ptr ' in adapter and 'ptrtoint' not in adapter)
     else:check(label+' reordered register and packet indices','getelementptr i64, ptr %ctx, i64 1' in adapter and 'getelementptr i64, ptr %ctx, i64 2' in adapter and adapter.count('store i64 ')==2)
   return report
  for symbol in ['number','boolean','read_object','no_result']:
   run(symbol,schema,symbol,'prepared_for_entry_verification')
  for symbol in enum_functions:
   run(symbol,schema,symbol,'prepared_for_entry_verification')
  # Compare every adapter against native C over both branches and high input
  # bits, including negative enums and enum64's top bit. This is a host ABI
  # diagnostic; real kernel admission and execution require the shared runner.
  import re
  functions=re.findall(r'__attribute__\(\(noinline\)\)\s+[^\n{]+?\b(\w+)\(',schema)
  oracle='\n'.join('#define '+name+' oracle_'+name for name in functions)+'\n'+schema
  oracle+='\nextern unsigned long ebpfos_live_entry(unsigned long *);\n'
  for symbol in enum_functions:
   driver=oracle+'int main(void){unsigned long values[]={0,1,2,3,~0UL,1UL<<63};for(unsigned i=0;i<sizeof(values)/sizeof(values[0]);++i){unsigned long context[]={values[i]};if(ebpfos_live_entry(context)!=(unsigned long)oracle_'+symbol+'(values[i]))return 1;}return 0;}\n'
   path=w/(symbol+'-differential.c');path.write_text(driver)
   subprocess.run(['clang-18','-target','x86_64-unknown-linux-gnu','-O2',w/(symbol+'-out.bc'),path,'-o',w/(symbol+'-differential')],check=True,capture_output=True)
   check(symbol+' native C differential',subprocess.run([w/(symbol+'-differential')],capture_output=True).returncode==0)
  run('pointer-result',schema,'address','native_result_contract')
  run('aggregate-result',schema,'record_result','physical_argument_count')
  run('changed-enum-width',schema.replace('enum enum_result_s64_type enum_result_s64(', 'enum enum_result_s32_type enum_result_s64('),'enum_result_s64','physical_result_width')
  run('changed-result',schema.replace('long number(long x)','int number(long x)'),'number','physical_result_width')
  run('changed-parameter',schema.replace('long number(long x)','long number(int x)'),'number','source_prototype_layout')
  run('changed-field',schema.replace('word value;','unsigned value;'),'read_object','source_prototype_layout')
  run('renamed-record',schema.replace('struct object','struct other'),'read_object','source_prototype_layout')
  run('unbound-instruction',schema.replace('return x-3;','__asm__ volatile(".byte 0x00"); return x-3;'),'number','native_instruction_binding')
  run('unbound-branch-instruction',schema.replace('return x-3;','__asm__ goto(".byte 0x00" : : : : alternate); return x-3; alternate: return x+3;'),'number','native_instruction_binding')
  run('anonymous-bytes',schema.replace('return i;','return "abcd"[i%4];'),'byte_read','prepared_for_entry_verification')
  witnesses=['source_initializer_global_'+str(i)+'_retained_in_report' for i in range(64)]
  run('initializer-report','\n'.join('const unsigned long '+name+' = 7;' for name in witnesses)+'\n'+schema,'number','prepared_for_entry_verification',witnesses=witnesses)
  run('write-owner',schema.replace('return p->value;','p->value=7; return p->value;'),'read_object','prepared_for_entry_verification',writes=True)
  run('native-pointer-contract','extern void consume(struct object *);\n'+schema.replace('return p->value;','consume(p); return p->value;'),'read_object','prepared_for_entry_verification',inlined=False)
  run('named-bytes','const unsigned char missing_bytes[4]={1,2,3,4};\n'+schema.replace('return i;','return missing_bytes[i%4];'),'byte_read','kernel_storage_contract',unnamed=True)
  run('physical-packet','struct frame {unsigned long address;};\n'+schema.replace('word read_object(struct object *p){return p->value;}','word read_object(struct frame *p){return ((struct object *)p->address)->value;}'),'read_object','prepared_for_entry_verification',packet=('native_signature','r;0:i64;'))
  run('reordered-packet','struct pair {long first;unsigned long second;};\n'+schema.replace('long packed_sum(long a,int b,word c){return a+b+c;}','long packed_sum(int b,struct pair *p){return p->first+b+p->second;}'),'packed_sum','prepared_for_entry_verification',packet=('sum_signature','r1,;0:i64s;2:i64;'))
 print('check,pass')
 for name,value in checks:print(name+','+str(value))
if __name__=='__main__':main()
