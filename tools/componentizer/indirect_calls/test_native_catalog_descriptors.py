#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the native catalog CLI with distinct source/native layouts."""
import argparse
import ctypes
import json
import resource
from pathlib import Path
import subprocess
import tempfile


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool',type=Path,required=True)
    args=parser.parse_args();tool=args.tool.resolve()
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    lib=ctypes.CDLL('libbpf.so.1')
    signatures={
        'btf__new_empty':([],ctypes.c_void_p),
        'btf__set_pointer_size':([ctypes.c_void_p,ctypes.c_size_t],ctypes.c_int),
        'btf__add_int':([ctypes.c_void_p,ctypes.c_char_p,ctypes.c_size_t,ctypes.c_int],ctypes.c_int),
        'btf__add_struct':([ctypes.c_void_p,ctypes.c_char_p,ctypes.c_uint32],ctypes.c_int),
        'btf__add_field':([ctypes.c_void_p,ctypes.c_char_p,ctypes.c_int,ctypes.c_uint32,ctypes.c_uint32],ctypes.c_int),
        'btf__add_ptr':([ctypes.c_void_p,ctypes.c_int],ctypes.c_int),
        'btf__add_func_proto':([ctypes.c_void_p,ctypes.c_int],ctypes.c_int),
        'btf__add_func_param':([ctypes.c_void_p,ctypes.c_char_p,ctypes.c_int],ctypes.c_int),
        'btf__add_func':([ctypes.c_void_p,ctypes.c_char_p,ctypes.c_int,ctypes.c_int],ctypes.c_int),
        'btf__add_decl_tag':([ctypes.c_void_p,ctypes.c_char_p,ctypes.c_int,ctypes.c_int],ctypes.c_int),
        'btf__raw_data':([ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)],ctypes.c_void_p),
        'btf__free':([ctypes.c_void_p],None)}
    for name,(inputs,output) in signatures.items():
        fn=getattr(lib,name);fn.argtypes=inputs;fn.restype=output
    with tempfile.TemporaryDirectory(prefix='native-catalog-descriptors-') as directory:
        work=Path(directory)
        def btf(name,size,tag=None,component=-1):
            b=lib.btf__new_empty();assert b
            assert lib.btf__set_pointer_size(b,8)==0
            word=lib.btf__add_int(b,b'long',8,1);assert word>0
            record=lib.btf__add_struct(b,b'object',size);assert record>0
            assert lib.btf__add_field(b,b'value',word,0,0)==0
            pointer=lib.btf__add_ptr(b,record);assert pointer>0
            prototype=lib.btf__add_func_proto(b,0);assert prototype>0
            assert lib.btf__add_func_param(b,b'object',pointer)==0
            function=lib.btf__add_func(b,b'callback_case',1,prototype);assert function>0
            if tag:assert lib.btf__add_decl_tag(b,tag.encode(),function,component)>0
            size=ctypes.c_uint32();data=lib.btf__raw_data(b,ctypes.byref(size));assert data
            path=work/name;path.write_bytes(ctypes.string_at(data,size.value));lib.btf__free(b)
            return path,prototype
        source,prototype=btf('source.btf',8);native,_=btf('native.btf',16);tagged,_=btf('tagged.btf',16,'context_acquire:resource')
        registered,_=btf('registered.btf',16,'bpf_kfunc')
        argument_tag,_=btf('argument-tag.btf',16,'bpf_kfunc',0)
        ir='''target triple = "x86_64-pc-linux-gnu"
target datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"
define void @callback_case(ptr %object) !dbg !3 {
entry:
  ret void, !dbg !9
}
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!10}
!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !1, producer: "control", isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "control.c", directory: "test")
!2 = !DISubroutineType(types: !{null, !4})
!3 = distinct !DISubprogram(name: "callback_case", scope: !1, file: !1, line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)
!4 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !5, size: 64)
!5 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "object", file: !1, line: 1, size: 128, elements: !6)
!6 = !{!7}
!7 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !5, file: !1, line: 1, baseType: !8, size: 64)
!8 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)
!9 = !DILocation(line: 1, column: 1, scope: !3)
!10 = !{i32 2, !"Debug Info Version", i32 3}
'''
        requests=work/'requests.json';requests.write_text(json.dumps(dict(checked_status=True,dispatch=[],references=[dict(symbol='callback_case',prototype=prototype,result='void',parameters=['ptr'])])))
        boundary=work/'boundary.def';boundary.write_text('NATIVE_FUNCTION(callback_case, callback_case, 0)\n')
        cases=0
        def run(text=ir,descriptor=None,restricted=False,extend=None):
            nonlocal cases
            input=work/'input.ll';input.write_text(text)
            output=work/'output.bc';definition=work/'output.def'
            argv=[tool]
            if extend:argv.append('--extend')
            if descriptor:argv.extend(['--native-btf',descriptor])
            if restricted:boundary.write_text('NATIVE_FUNCTION(callback_case, callback_case, KF_ACQUIRE)\n')
            else:boundary.write_text('NATIVE_FUNCTION(callback_case, callback_case, 0)\n')
            argv.extend([extend or input,source,output,requests,definition,boundary])
            result=subprocess.run(argv,capture_output=True,text=True,check=True)
            cases+=1;report=json.loads(result.stdout)
            assert report['exports']['reference_entries']==0,report
            return report,output
        baseline,_=run();assert baseline['callable']==0
        candidate,out=run(descriptor=native);assert candidate['callable']==1
        assert run(descriptor=registered)[0]['callable']==1
        assert run(descriptor=argument_tag)[0]['callable']==0
        assert run(descriptor=registered,restricted=True)[0]['callable']==0
        candidate,out=run(descriptor=native);assert candidate['callable']==1
        saved=work/'saved.bc';saved.write_bytes(out.read_bytes())
        report,_=run(descriptor=native,extend=saved);assert report['callable']==1 and report['added_callable']==0
        for descriptor in (source,tagged):assert run(descriptor=descriptor)[0]['callable']==0
        for replacement in ('define fastcc void','define weak void'):
            assert run(ir.replace('define void',replacement),native)[0]['callable']==0
        assert run(ir.replace('!5 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "object"','!5 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "other"'),native)[0]['callable']==0
        assert run(descriptor=native,restricted=True)[0]['callable']==0
        result=subprocess.run([tool,'--native-btf',work/'absent.btf',work/'input.ll',source,work/'absent.bc'],capture_output=True)
        assert result.returncode;cases+=1
        # A changed descriptor may not grandfather an earlier permission.
        boundary.write_text('NATIVE_FUNCTION(callback_case, callback_case, 0)\n')
        result=subprocess.run([tool,'--extend','--native-btf',source,saved,source,
                               work/'refused.bc',requests,work/'refused.def',boundary],
                              capture_output=True,text=True)
        assert result.returncode and 'remove an existing callable permission' in result.stderr
        cases+=1
        for mode in ('--prototype-only','--retain-boundary'):
            result=subprocess.run([tool,'--native-btf',native,mode,saved,work/'mode.bc'],capture_output=True)
            assert result.returncode==2;cases+=1
        print(json.dumps(dict(controls=cases,native_candidate=1,source_exports=0,kvm=False,admitted=0)))


if __name__=='__main__':main()
