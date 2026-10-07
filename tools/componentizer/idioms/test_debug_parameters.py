#!/usr/bin/env python3
"""Direct compiler parameter origins: source layouts, never pointer authority."""
import argparse
import csv
import resource
import subprocess
import tempfile
from pathlib import Path

IR = '''target datalayout="e-p:64:64-i64:64-n8:16:32:64"
declare void @llvm.dbg.value(metadata,metadata,metadata)
define void @write(ptr %r,i64 %x) !dbg !4 {
call void @llvm.dbg.value(metadata ptr %r,metadata !5,metadata !DIExpression()),!dbg !6
call void @llvm.dbg.value(metadata i64 %x,metadata !7,metadata !DIExpression()),!dbg !6
store i64 %x,ptr %r
ret void
}
!llvm.dbg.cu=!{!0}
!llvm.module.flags=!{!2}
!0=distinct !DICompileUnit(language:DW_LANG_C11,file:!1,producer:"control",isOptimized:true,runtimeVersion:0,emissionKind:FullDebug)
!1=!DIFile(filename:"control.c",directory:"/")
!2=!{i32 2,!"Debug Info Version",i32 3}
!4=distinct !DISubprogram(name:"write",scope:!1,file:!1,line:1,type:!8,spFlags:DISPFlagDefinition,unit:!0)
!5=!DILocalVariable(name:"r",arg:2,scope:!4,file:!1,line:1,type:!9)
!6=!DILocation(line:1,scope:!4)
!7=!DILocalVariable(name:"x",arg:3,scope:!4,file:!1,line:1,type:!10)
!8=!DISubroutineType(types:!11)
!9=!DIDerivedType(tag:DW_TAG_pointer_type,baseType:!12,size:64)
!10=!DIBasicType(name:"unsigned long",size:64,encoding:DW_ATE_unsigned)
!11=!{null,!13,!9,!10}
!12=distinct !DICompositeType(tag:DW_TAG_structure_type,name:"record",file:!1,line:1,size:192,elements:!14)
!13=!DIDerivedType(tag:DW_TAG_pointer_type,baseType:!15,size:64)
!14=!{!16,!17}
!15=!DIBasicType(name:"unsigned char",size:8,encoding:DW_ATE_unsigned_char)
!16=!DIDerivedType(tag:DW_TAG_member,name:"value",scope:!12,file:!1,line:1,baseType:!10,size:64)
!17=!DIDerivedType(tag:DW_TAG_member,name:"words",scope:!12,file:!1,line:1,baseType:!18,size:128,offset:64)
!18=!DICompositeType(tag:DW_TAG_array_type,baseType:!19,size:128,elements:!20)
!19=!DIBasicType(name:"unsigned int",size:32,encoding:DW_ATE_unsigned)
!20=!{!21}
!21=!DISubrange(count:4)
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    cases = {'missing_prototype': (False,IR,True), 'eliminated_first': (True,IR,True),
        'missing_origin': (False,IR.replace('metadata ptr %r','metadata ptr poison'),False),
        'expression': (False,IR.replace('!DIExpression()),!dbg !6','!DIExpression(DW_OP_plus_uconst,8)),!dbg !6',1),False),
        'wrong_layout': (False,IR.replace('size:192','size:256'),False),
        'wrong_member': (False,IR.replace('name:"words"','name:"different"'),False),
        'wrong_array': (False,IR.replace('count:4','count:3'),False),
        'wrong_scope': (False,IR.replace('arg:2,scope:!4','arg:2,scope:!22')+'!22=distinct !DISubprogram(name:"other",scope:!1,file:!1,line:2,type:!8,spFlags:DISPFlagDefinition,unit:!0)\n',False),
        'reordered': (True,IR.replace('!11=!{null,!13,!9,!10}','!11=!{null,!13,!10,!9}').replace('arg:2,scope:!4','arg:3,scope:!4').replace('arg:3,scope:!4,file:!1,line:1,type:!10','arg:2,scope:!4,file:!1,line:1,type:!10'),False),
        'conflicting_origin': (False,IR.replace('store i64 %x','call void @llvm.dbg.value(metadata ptr %r,metadata !23,metadata !DIExpression()),!dbg !6\nstore i64 %x')+'!23=!DILocalVariable(name:"other",arg:1,scope:!4,file:!1,line:1,type:!13)\n',False)}
    with tempfile.TemporaryDirectory(prefix='source-parameters-') as directory:
        root = Path(directory)
        for name,(prototype,ir,accepted) in cases.items():
            (root/'types.c').write_text('struct record {unsigned long value;unsigned int words[4];};\n'
                'struct record state;\nvoid '+('write' if prototype else 'keeper')+
                '(unsigned char *unused,struct record *r,unsigned long x){r->value=x;}\n')
            subprocess.run(['clang-18','-target','bpf','-O0','-g','-c',root/'types.c','-o',root/'types.o'],check=True)
            (root/'input.ll').write_text(ir)
            result = subprocess.run([args.tool.resolve(),'--input',root/'input.ll','--out',root/'output.bc',
                '--report',root/'writes.tsv','--btf',root/'types.o'],capture_output=True,text=True)
            assert (result.returncode==0)==accepted,(name,result.stderr)
            if accepted:
                rows=list(csv.DictReader((root/'writes.tsv').open(),delimiter='\t'))
                assert len(rows)==1 and rows[0]['argument']=='0' and rows[0]['field']=='value' and rows[0]['bytes']=='8',rows
                subprocess.run(['llvm-diff-18',root/'input.ll',root/'output.bc'],check=True)
            else:assert 'write has no exact argument/extent contract' in result.stderr,(name,result.stderr)
            print(name,'PASS',flush=True)
        subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',root/'types.c','-o',root/'globals.bc'],check=True)
        subprocess.run([args.tool.resolve(),'--input',root/'globals.bc','--out',root/'output.bc',
            '--report',root/'writes.tsv','--btf',root/'types.o','--header',root/'types.h','--global','state'],check=True)
        header=(root/'types.h').read_text()
        assert 'extern struct record state;' in header and 'SOURCE_SIZE_GLOBAL_state = 24' in header,header
        print('global_layout','PASS',flush=True)
        for name,body,accepted in (
            ('opaque_union_storage','state.value=x;',True),
            ('opaque_union_write','state.view.word=x;',False)):
            (root/'types.c').write_text('struct record {unsigned long value;union {unsigned long word;unsigned char bytes[8];} view;};\nstruct record state;\nvoid write(unsigned long x){'+body+'}\n')
            subprocess.run(['clang-18','-target','bpf','-O1','-g','-c',root/'types.c','-o',root/'types.o'],check=True)
            subprocess.run(['clang-18','-O1','-g','-emit-llvm','-c',root/'types.c','-o',root/'input.bc'],check=True)
            result=subprocess.run([args.tool.resolve(),'--input',root/'input.bc','--out',root/'output.bc',
                '--report',root/'writes.tsv','--btf',root/'types.o','--header',root/'types.h','--global','state'],capture_output=True,text=True)
            assert (result.returncode==0)==accepted,(name,result.stderr)
            if accepted:subprocess.run(['llvm-diff-18',root/'input.bc',root/'output.bc'],check=True)
            else:assert 'global write is not an exact scalar BTF field' in result.stderr,(name,result.stderr)
            print(name,'PASS',flush=True)


if __name__=='__main__':main()
