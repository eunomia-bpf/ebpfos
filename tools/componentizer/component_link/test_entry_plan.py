#!/usr/bin/env python3
"""Exercise callback holders and mismatched table layouts with real image BTF."""
import json,subprocess,sys,tempfile
from pathlib import Path
def main():
 tool=Path(sys.argv[1]);checks=[]
 with tempfile.TemporaryDirectory(prefix='entry-plan-') as directory:
  work=Path(directory)
  image=work/'image.o'
  (work/'image.c').write_text('struct uart_ops {void *a,*b,*c,*d;};\nstruct driver_ops {void *setup_irq,*release_irq,*setup_timer;};\nstruct driver_ops univ8250_driver_ops;\nstruct uart_ops wrong_layout;\nenum irqresult {IRQ_NONE,IRQ_HANDLED};\nvoid *serial8250_type(void *p){return p;}\nenum irqresult serial8250_interrupt(int n,void *p){return IRQ_HANDLED;}\nint serial8250_verify_port(void *p,void *q){return 0;}\nvoid serial8250_rpm_get(void *p){}\nint main(void){return 0;}\n')
  subprocess.run(['clang-18','-g','-O0','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',work/'image.c','-o',image],check=True)
  subprocess.run(['/workspaces/canonical/20261006-2d3e88d9f/native-encoder/pahole','-J','--btf_features=var,global_var',image],check=True)
  (work/'members').write_text('serial8250_type\nserial8250_interrupt\nserial8250_verify_port\nserial8250_rpm_get\ninstall\n')
  (work/'fixture.ll').write_text('''target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
%struct.uart_ops = type { ptr }
%struct.wrong_alias = type { ptr, ptr, ptr }
@wrong_layout = constant %struct.uart_ops { ptr @serial8250_type }
@univ8250_driver_ops = constant %struct.wrong_alias { ptr @serial8250_verify_port, ptr @serial8250_type, ptr @serial8250_interrupt }
@void_result = constant ptr @serial8250_rpm_get
@table = constant { ptr, [2 x ptr] } { ptr @serial8250_type, [2 x ptr] [ptr @serial8250_interrupt, ptr @serial8250_verify_port] }
declare ptr @serial8250_type(ptr)
declare i32 @serial8250_interrupt(i32, ptr)
declare i32 @serial8250_verify_port(ptr, ptr)
declare void @serial8250_rpm_get(ptr)
declare i32 @request_threaded_irq(i32, ptr, ptr, i64, ptr, ptr)
declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1)
define void @install(ptr %destination, ptr %dynamic_source, ptr %callback) {
 store ptr @table, ptr %destination
 %r = call i32 @request_threaded_irq(i32 4, ptr @serial8250_interrupt, ptr null, i64 0, ptr null, ptr null)
 call void @llvm.memcpy.p0.p0.i64(ptr %destination, ptr @table, i64 24, i1 false)
 call void @llvm.memcpy.p0.p0.i64(ptr %destination, ptr %dynamic_source, i64 24, i1 false)
 call void %callback()
 ret void
}
''')
  records=[json.loads(line) for line in subprocess.check_output([str(tool.resolve()),str(work/'fixture.ll'),str(image.resolve()),str(work/'members')],text=True).splitlines()]
  def check(name,value):
   checks.append((name,int(bool(value))))
   if not value:raise AssertionError((name,records))
  table=[r for r in records if r['kind']=='entry' and r['holder']=='table']
  check('nested callback offsets',[(r['slot'],r['byte_offset']) for r in table]==[('index:0',0),('index:1.0',8),('index:1.1',16)])
  check('pointer result refused',all(not r['replacement_result_supported'] for r in table if r['function']=='serial8250_type'))
  check('integer result supported',any(r['replacement_result_supported'] for r in table if r['function']=='serial8250_verify_port'))
  check('enum result supported',any(r['result']=='enum' and r['replacement_result_supported'] for r in table if r['function']=='serial8250_interrupt'))
  check('void result supported',any(r['result']=='void' and r['replacement_result_supported'] for r in records if r['kind']=='entry' and r['holder']=='void_result'))
  check('folded name cannot replace variable BTF',[(r['slot'],r['byte_offset']) for r in records if r['kind']=='entry' and r['holder']=='univ8250_driver_ops']==[('setup_irq',0),('release_irq',8),('setup_timer',16)])
  check('wrong table layout never names a BTF field',any(r['kind']=='entry' and r['holder']=='wrong_layout' and r['slot']=='index:0' for r in records))
  check('IRQ callback argument retained',any(r['kind']=='entry' and r['origin']=='callback_argument' and r['slot']=='request_threaded_irq:1' for r in records))
  for kind in ['table_reference','table_copy','unresolved_copy','unresolved_call']:
   check(kind+' retained',any(r['kind']==kind for r in records))
 print('check,pass')
 for name,value in checks:print(name+','+str(value))
