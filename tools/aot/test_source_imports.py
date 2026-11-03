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
