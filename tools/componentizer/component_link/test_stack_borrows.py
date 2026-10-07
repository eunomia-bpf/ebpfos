#!/usr/bin/env python3
"""Check caller-frame placement without deleting the pointer construction."""
import argparse
import subprocess
import tempfile
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin',type=Path,required=True)
    plugin=parser.parse_args().plugin.resolve()
    with tempfile.TemporaryDirectory(prefix='stack-borrows-') as directory:
        build=Path(directory)
        for name,local,contract,recurse,allocation,selected,projection in (
            ('caller_frame',True,True,False,True,True,True),
            ('direct_self',True,True,False,True,True,False),
            ('other_argument',True,True,False,True,True,False),
            ('wrong_source',True,True,False,True,False,False),
            ('wrong_destination',True,True,False,True,False,False),
            ('uncontracted',True,False,False,True,False,True),
            ('export',False,True,False,True,False,True),
            ('unknown_recursion',True,True,True,True,False,True),
            ('placement_noinline',True,True,False,True,True,True),
            ('global_storage',True,True,False,False,False,True)):
            linkage='internal ' if local else ''
            metadata=' !ebpfos.source.write.fields !0' if contract else ''
            attribute=' norecurse' if not recurse else ''
            ir='''target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"
@storage = internal global [3 x i64] zeroinitializer, align 8
define '''+linkage+'void @construct(ptr %object)'+attribute+metadata+''' {
 %self = getelementptr inbounds i8, ptr %object, i64 8
 store volatile ptr %self, ptr %self, align 8
 ret void
}
define i64 @entry() {
 %local = alloca [3 x i64], align 8
 call void @construct(ptr '''+('%local' if allocation else '@storage')+''')
 %slot = getelementptr inbounds i8, ptr '''+('%local' if allocation else '@storage')+''', i64 8
 %pointer = load ptr, ptr %slot, align 8
 %result = load i64, ptr %pointer, align 8
 ret i64 %result
}
!0 = !{!1}
!1 = !{i64 0, !"record", !"head.next", i64 8, i64 8, i64 0, i64 0, i64 8}
'''
            if not projection:
                ir=ir.replace('store volatile ptr %self, ptr %self','store volatile ptr %object, ptr %self')
                ir=ir.replace('i64 0, i64 0, i64 8}','i64 0, i64 0}')
            if name in ('other_argument','wrong_source','wrong_destination'):
                ir=ir.replace('@construct(ptr %object)','@construct(ptr %object,ptr %borrowed)')
                ir=ir.replace('store volatile ptr %object','store volatile ptr %borrowed')
                ir=ir.replace('call void @construct(ptr %local)','call void @construct(ptr %local,ptr @storage)')
                ir=ir.replace('i64 8, i64 0, i64 0}','i64 8, i64 0, i64 1}')
                if name=='wrong_source':ir=ir.replace('i64 8, i64 0, i64 1}','i64 8, i64 0, i64 0}')
                if name=='wrong_destination':ir=ir.replace('!1 = !{i64 0','!1 = !{i64 1')
            if name=='placement_noinline':ir=ir.replace(' norecurse',' noinline norecurse')
            if name=='caller_frame':
                ir=ir.replace(' !ebpfos.source.write.fields !0 {',' !ebpfos.source.write.fields !0 !ebpfos.source.write.bitfields !2 {')
                ir+='!2=!{!"bits-declaration"}\n'
            (build/'input.ll').write_text(ir)
            subprocess.run(['opt-18','-load-pass-plugin='+str(plugin),
                '-passes=ebpfos-inline-stack-borrows,verify',build/'input.ll',
                '-S','-o',build/'output.ll'],check=True)
            ir=(build/'output.ll').read_text()
            entry=ir.split('define i64 @entry()',1)[1].split('\n}',1)[0]
            assert ('call void @construct' not in entry)==selected,(name,ir)
            if selected:
                assert 'store volatile ptr '+('@storage' if name=='other_argument' else '%self.i' if projection else '%local')+', ptr %self.i, align 8' in entry,ir
                assert 'load ptr, ptr %slot, align 8' in entry,ir
                assert '!ebpfos.source.write.function' in entry and '!"construct"' in ir,ir
            if name=='caller_frame':assert '!"bits-declaration"' in ir,ir
            print(name,'PASS',flush=True)


if __name__=='__main__':
    main()
