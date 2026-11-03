"""Missing native imports use their compiled census bodies and original calls."""
import json
import subprocess


from tests.toolchain import build


def prepare_source_constant_import(tmp_path):
    source, provider = tmp_path/'root.ll', tmp_path/'constants.ll'
    source.write_text('''target triple = "bpf"
@literal = external constant [4 x i8], section ".ksyms"
@another = external constant i64, section ".ksyms"
@shared = external constant i64, section ".ksyms"
define i64 @root(i64 %x) {
 %v = load i8, ptr getelementptr ([4 x i8], ptr @literal, i64 0, i64 2)
 %n = zext i8 %v to i64
 %a = load i64, ptr @another
 %s = load i64, ptr @shared
 %p = add i64 %x, %n
 %q = add i64 %p, %a
 %r = add i64 %q, %s
 ret i64 %r
}
!llvm.module.flags = !{!0}
!0 = !{i32 2, !"Debug Info Version", i32 3}
''')
    provider.write_text('''target triple = "x86_64-pc-linux-gnu"
module asm "ret"
@literal = internal unnamed_addr constant [4 x i8] c"abcd"
@another = private unnamed_addr constant i64 0
@shared = internal constant i64 91
!llvm.module.flags = !{!0}
!0 = !{i32 1, !"Code Model", i32 2}
''')
    providers = tmp_path/'providers.json'
    providers.write_text(json.dumps({'literal':str(provider), 'shared':str(provider)}))
    native = tmp_path/'native.txt'; native.write_text('')
    output = tmp_path/'resolved.bc'
    subprocess.run([build('../aot/source_imports.cpp'), source, output, providers, native], check=True)
    return source, provider, providers, native, output


def prepare_opaque_source_units(tmp_path):
    """Typed retained packets normalize i1 without interpreting opaque data."""
    source = tmp_path/'opaque.c'
    source.write_text('struct opaque;\n'
        '__attribute__((noinline)) long helper(long x,struct opaque *p,_Bool b)'
        '{return x*13+(p?1:0)+(b?0:1);}\n'
        'static __attribute__((noinline)) long *stack_view(long * volatile *p){return *p;}\n'
        '__attribute__((noinline)) long *idle_view(void *p){return (long *)p+1;}\n'
        'long root(long x){long value=x;long *slot=&value;return helper(*stack_view(&slot),0,1)+7;}\n')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18','-O1','-g','-ffunction-sections','-c',source,'-o',native],check=True)
    debug = """
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!1}
!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !2, producer: "retained packet", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !{i32 2, !"Debug Info Version", i32 3}
!2 = !DIFile(filename: "opaque.c", directory: "/source")
!3 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)
!4 = !DICompositeType(tag: DW_TAG_structure_type, name: "opaque", file: !2, line: 1, flags: DIFlagFwdDecl)
!5 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !4, size: 64)
!6 = !DIBasicType(name: "_Bool", size: 8, encoding: DW_ATE_boolean)
!7 = !DISubroutineType(types: !8)
!8 = !{!3, !3, !5, !6}
!9 = !DISubroutineType(types: !13)
!13 = !{!3, !3}
!20 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !3, size: 64)
!21 = !DISubroutineType(types: !22)
!22 = !{!20, !25}
!25 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !20, size: 64)
!26 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!27 = !DISubroutineType(types: !28)
!28 = !{!20, !26}
!11 = distinct !DISubprogram(name: "root", scope: !2, file: !2, line: 2, type: !9, scopeLine: 2, spFlags: DISPFlagDefinition, unit: !0)
!12 = !DILocation(line: 2, column: 1, scope: !11)
"""
    caller = """declare !dbg !10 fastcc i64 @helper(i64, ptr, i1 zeroext)
declare !dbg !23 ptr @stack_view(ptr)
define i64 @root(i64 %x) !dbg !11 {
 %slot = alloca i64
 store i64 %x, ptr %slot
 %holder = alloca ptr
 store ptr %slot, ptr %holder
 %view = call ptr @stack_view(ptr %holder), !dbg !12
 %value = load i64, ptr %view
 %v = call fastcc i64 @helper(i64 %value, ptr null, i1 zeroext true), !dbg !12
 %r = add i64 %v, 7
 ret i64 %r
}
!10 = !DISubprogram(name: "helper", scope: !2, file: !2, line: 1, type: !7, spFlags: 0)
!23 = !DISubprogram(name: "stack_view", scope: !2, file: !2, line: 3, type: !21, spFlags: 0)
"""
    provider = """define fastcc i64 @helper(i64 %x, ptr %p, i1 %b) !dbg !10 {
 %inline = call i64 @inline_add(i64 %x), !dbg !31
 %input = sub i64 %inline, 7
 %v = mul i64 %input, 13
 %nonnull = icmp ne ptr %p, null
 %a = zext i1 %nonnull to i64
 %not = xor i1 %b, true
 %c = zext i1 %not to i64
 %sum = add i64 %v, %a
 %r = add i64 %sum, %c
 ret i64 %r
}
declare i64 @inline_add(i64) alwaysinline
!31 = !DILocation(line: 1, column: 1, scope: !10)
!10 = distinct !DISubprogram(name: "helper", scope: !2, file: !2, line: 1, type: !7, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0)
"""
    pointer = """define ptr @stack_view(ptr %p) !dbg !23 {
 %result = load volatile ptr, ptr %p
 ret ptr %result, !dbg !24
}
!23 = distinct !DISubprogram(name: "stack_view", scope: !2, file: !2, line: 3, type: !21, scopeLine: 3, spFlags: DISPFlagDefinition, unit: !0)
!24 = !DILocation(line: 3, column: 1, scope: !23)
"""
    idle = """define ptr @idle_view(ptr %p) !dbg !29 {
 %end = getelementptr i64, ptr %p, i64 1
 ret ptr %end, !dbg !30
}
!29 = distinct !DISubprogram(name: "idle_view", scope: !2, file: !2, line: 4, type: !27, scopeLine: 4, spFlags: DISPFlagDefinition, unit: !0)
!30 = !DILocation(line: 4, column: 1, scope: !29)
"""
    compiled = tmp_path/'compiled';compiled.mkdir()
    for name,body in [('root',caller),('helper',provider),('stack_view',pointer),('idle_view',idle)]:
        folder=compiled/name;folder.mkdir()
        ir=folder/'input.ll';ir.write_text('target triple = "bpf"\n'
            'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\n'+body+debug)
        subprocess.run(['llvm-as-18',ir,'-o',folder/'lowered.bc'],check=True)
    # A real second compile unit is inlined into the private member before
    # component packaging, as happens in the retained kernel products.
    inline = tmp_path/'inline.c'
    inline.write_text('__attribute__((always_inline)) long inline_add(long x){return x+7;}')
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c', inline,
                    '-o', inline.with_suffix('.bc')], check=True)
    helper = compiled/'helper/lowered.bc'
    joined = compiled/'helper/joined.bc'
    subprocess.run(['llvm-link-18', helper, inline.with_suffix('.bc'), '-o', joined], check=True)
    subprocess.run(['opt-18', '-passes=always-inline', joined, '-o', helper], check=True)
    manifest=compiled/'compilation.json'
    manifest.write_text(json.dumps([dict(id=name,function=name,stage='compiled')
                                   for name in ('root','helper','stack_view','idle_view')]))
    return native, manifest
