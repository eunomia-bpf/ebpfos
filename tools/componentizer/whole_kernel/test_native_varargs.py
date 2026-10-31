"""Native integer argument lists retain their ABI through BPF selection."""
import os
import subprocess
from pathlib import Path

import pytest
from tests.toolchain import build


@pytest.mark.parametrize('features,convention,described', [
    ('-sse,-sse2,-mmx,-x87', '', True),
    ('+sse,+sse2,-mmx,-x87', '', False),
    ('-sse,-sse2,-mmx,-x87,+avx', '', False),
    ('', '', False),
    ('-sse,-sse2,-mmx,-x87', 'win64cc ', False),
])
def test_native_varargs_source_abi(tmp_path, features, convention, described):
    source, lowered = tmp_path / 'source.ll', tmp_path / 'lowered.ll'
    source.write_text('target triple = "x86_64-pc-linux-gnu"\n'
        'target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"\n'
        f'define {convention}i64 @unused(i64 %value, ...) #0 {{ ret i64 %value }}\n'
        f'attributes #0 = {{ "target-features"="{features}" }}\n')
    plugin = build('plan/x86_ir_pass.cpp', plugin=True)
    subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
        '-passes=p-x86-lower,verify', source, '-S', '-o', lowered], check=True)
    assert ('"bpf-native-varargs"="sysv-gpr"' in lowered.read_text()) == described


@pytest.mark.parametrize('native', [True, False])
def test_native_varargs_backend(tmp_path, native):
    codegen = os.environ.get('WK_NATIVE_CODEGEN')
    if not codegen:
        pytest.skip('set WK_NATIVE_CODEGEN to the upstream BPF target under test')
    source, lowered, obj = (tmp_path / name for name in ['source.bc', 'lowered.bc', 'program.o'])
    fixture = Path(__file__).with_name('native_varargs_fixture.c')
    flags = ['-mno-sse', '-mno-sse2', '-mno-mmx', '-mno-80387'] if native else []
    subprocess.run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', *flags,
        fixture, '-o', source], check=True)
    plugin = build('plan/x86_ir_pass.cpp', plugin=True)
    subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
        '-passes=p-x86-lower,default<O2>,verify', source, '-o', lowered], check=True)
    result = subprocess.run([codegen, lowered, '-o', obj], capture_output=True)
    if native:
        result.check_returncode()
        symbols = subprocess.check_output(['llvm-nm-18', obj], text=True)
        assert all(name in symbols for name in ['native_va_sum', 'native_va_six',
            'native_va_eight', 'native_va_unused', 'native_va_mixed'])
        # The production entry preparation must preserve the logical C
        # prototype, including its ellipsis, rather than a load-only caller.
        from runtime.link.image import compile_trusted
        from tests.toolchain import ROOT, WORK, libbpf
        compiled = compile_trusted([dict(ir=str(lowered), function=name,
            target=name, tier='auto') for name in ['native_va_sum', 'native_va_six',
            'native_va_eight', 'native_va_unused', 'native_va_mixed', 'native_empty_argument', 'native_empty_result', 'native_int128', 'native_int128_stack', 'native_int128_rollback']], tmp_path/'entries',
            driver=build('whole_kernel/batch_driver.cpp'), codegen=codegen)
        check = tmp_path/'prototype.c'
        check.write_text('''#include <assert.h>
#include <stdio.h>
#include <stdbool.h>
#include <string.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
int main(int argc,char **argv) {
 struct btf *btf=btf__parse(argv[1],NULL);assert(!libbpf_get_error(btf));
 const char *names[]={"native_va_sum","native_va_six","native_va_eight","native_va_unused","native_va_mixed"};
 unsigned named[]={1,6,8,1,1};
 for(unsigned i=0;i<5;i++) {
  int id=btf__find_by_name_kind(btf,names[i],BTF_KIND_FUNC);assert(id>0);
  const struct btf_type *fn=btf__type_by_id(btf,id),*proto=btf__type_by_id(btf,fn->type);
  assert(btf_kind(proto)==BTF_KIND_FUNC_PROTO&&btf_vlen(proto)==named[i]+1);
  const struct btf_param *args=btf_params(proto);assert(!args[named[i]].type);
  for(unsigned j=0;j<named[i];j++)assert(args[j].type);
  assert(btf_kind(btf__type_by_id(btf,args[0].type))==(i==4?BTF_KIND_PTR:BTF_KIND_INT));
 }
 int arg=btf__find_by_name_kind(btf,"native_empty_argument",BTF_KIND_FUNC);
 int ret=btf__find_by_name_kind(btf,"native_empty_result",BTF_KIND_FUNC);assert(arg>0&&ret>0);
 const struct btf_type *ap=btf__type_by_id(btf,btf__type_by_id(btf,arg)->type);
 const struct btf_type *rp=btf__type_by_id(btf,btf__type_by_id(btf,ret)->type);
 assert(btf_vlen(ap)==2&&btf_vlen(rp)==2);
 const struct btf_type *empty=btf__type_by_id(btf,btf_params(ap)[0].type);
 assert(btf_kind(empty)==BTF_KIND_STRUCT&&empty->size==0&&btf_vlen(empty)==0);
 empty=btf__type_by_id(btf,rp->type);
 assert(btf_kind(empty)==BTF_KIND_STRUCT&&empty->size==0&&btf_vlen(empty)==0);
 int wide=btf__find_by_name_kind(btf,"native_int128",BTF_KIND_FUNC);assert(wide>0);
 const struct btf_type *wp=btf__type_by_id(btf,btf__type_by_id(btf,wide)->type);
 assert(btf_vlen(wp)==2);
 const struct btf_type *wt=btf__type_by_id(btf,wp->type);
 assert(btf_kind(wt)==BTF_KIND_INT&&wt->size==16);
 for(unsigned i=0;i<2;i++) {
  wt=btf__type_by_id(btf,btf_params(wp)[i].type);
  assert(btf_kind(wt)==BTF_KIND_INT&&wt->size==16);
 }
 const char *stack_names[]={"native_int128_stack","native_int128_rollback"};
 unsigned incoming[]={32,24};
 for(unsigned i=0;i<2;i++) {
  int fn=btf__find_by_name_kind(btf,stack_names[i],BTF_KIND_FUNC);assert(fn>0);
  bool found=false;
  for(unsigned j=1;j<btf__type_cnt(btf);j++) {
   const struct btf_type *tag=btf__type_by_id(btf,j);
   if(btf_kind(tag)!=BTF_KIND_DECL_TAG||tag->type!=fn)continue;
   unsigned bytes;
   if(sscanf(btf__name_by_offset(btf,tag->name_off),"bpf:stack-args:%u:",&bytes)==1) {
    assert(bytes==incoming[i]);found=true;
   }
  }
  assert(found);
 }
 btf__free(btf);return 0;
}
''')
        subprocess.run(['clang-18', '-O2', '-I'+str(WORK/'uapi'),
            '-I'+str(ROOT/'kernel/tools/lib'), check, libbpf(), '-lelf', '-lz', '-lzstd',
            '-o', tmp_path/'prototype'], check=True)
        subprocess.run([tmp_path/'prototype', compiled[0]['object']], check=True)
    else:
        assert result.returncode and b'variadic argument list requires a supported source ABI' in result.stderr
        assert not obj.exists()


@pytest.mark.parametrize('packed,prefix,incoming', [(True, 5, 16), (False, 7, 24)])
def test_native_record_stack_slots_from_compiler(tmp_path, packed, prefix, incoming):
    from tools.aot.elf import ELF
    codegen = os.environ.get('WK_NATIVE_CODEGEN')
    if not codegen:
        pytest.skip('set WK_NATIVE_CODEGEN for native record frame emission')
    source, original, lowered, obj = (tmp_path/name for name in
        ('source.c', 'source.bc', 'lowered.bc', 'program.o'))
    record = ('struct __attribute__((packed)) record{unsigned long first;unsigned short second;};'
              if packed else 'struct record{unsigned long first,second;};')
    arguments = ','.join('unsigned long a'+str(i) for i in range(prefix))
    expression = '+'.join('a'+str(i) for i in range(prefix))
    source.write_text(record+'\nunsigned long record_frame('+arguments+',struct record value){'
                      'return '+expression+'+value.first+value.second;}\n')
    subprocess.run(['clang-18', '-O2', '-g', '-mno-sse', '-mno-sse2', '-mno-mmx', '-mno-80387',
                    '-emit-llvm', '-c', source, '-o', original], check=True)
    subprocess.run(['opt-18', '-load-pass-plugin='+str(build('plan/x86_ir_pass.cpp', plugin=True)),
                    '-passes=p-x86-lower,default<O2>,verify', original, '-o', lowered], check=True)
    subprocess.run([codegen, '-stack-size-section', lowered, '-o', obj], check=True)
    btf = next(section.data for section in ELF(obj, machine=247).sections if section.name == '.BTF')
    assert ('bpf:stack-args:'+str(incoming)+':').encode() in btf


@pytest.mark.parametrize('count,live,prefix,incoming,value_type', [
    (1, True, 'scalar', 0, 'unsigned long'), (6, True, 'scalar', 8, 'unsigned long'),
    (6, False, 'scalar', 8, 'unsigned long'), (2, True, 'record', 24, 'unsigned long'),
    (5, True, 'sret', 8, 'unsigned long'), (1, True, 'scalar', 0, 'int'),
    (6, True, 'scalar', 8, 'unsigned'),
])
def test_proved_variadic_tail_extent(tmp_path, count, live, prefix, incoming, value_type):
    from tools.aot.elf import ELF
    codegen = os.environ.get('WK_NATIVE_CODEGEN')
    if not codegen:
        pytest.skip('set WK_NATIVE_CODEGEN for native tail emission')
    source, original, lowered, obj = (tmp_path/name for name in
        ('source.c', 'source.bc', 'lowered.ll', 'program.o'))
    prototype='unsigned long proved_tail(unsigned long named,...)'
    result='named'
    if prefix=='record':
        prototype='unsigned long proved_tail(unsigned long a,unsigned long b,unsigned long c,unsigned long d,unsigned long e,struct record named,...)'
        result='named.a'
    if prefix=='sret':
        prototype='struct large proved_tail(unsigned long named,...)'
        result='(struct large){named,2,3}'
    source.write_text('#include <stdarg.h>\nstruct record{unsigned long a,b;};\n'
        'struct large{unsigned long a,b,c;};\n'+prototype+'{'
        'va_list list;va_start(list,named);'+''.join(
        ('volatile ' if live else '')+value_type+' value'+str(i)+'=va_arg(list,'+value_type+');'
        for i in range(count))+'va_end(list);return '+result+';}\n')
    frontend=build('native_set/source_declarations.cpp', plugin=True)
    subprocess.run(['clang-18', '-O2', '-g', '-mno-sse', '-mno-sse2', '-mno-mmx', '-mno-80387',
        '-Xclang', '-load', '-Xclang', str(frontend), '-Xclang', '-add-plugin', '-Xclang',
        'ebpfos-source-declarations', '-Xclang', '-plugin-arg-ebpfos-source-declarations',
        '-Xclang', 'abi-types', '-emit-llvm', '-c', source, '-o', original], check=True)
    subprocess.run(['opt-18', '-load-pass-plugin='+str(build('plan/x86_ir_pass.cpp', plugin=True)),
        '-passes=p-x86-lower,default<O2>,verify', original, '-S', '-o', lowered], check=True)
    assert '"bpf-native-vararg-count"="'+str(count)+'"' in lowered.read_text()
    width='8' if value_type=='unsigned long' else '4'
    assert '"bpf-native-vararg-widths"="'+','.join([width]*count)+'"' in lowered.read_text()
    if not live:
        # Exercise the backend's no-va_start branch with an explicit IR
        # control. Clang retains the intrinsic even after dead va_arg reads.
        lowered.write_text('\n'.join(line for line in lowered.read_text().splitlines()
            if 'call void @llvm.va_start(' not in line)+'\n')
        subprocess.run(['opt-18', '-passes=default<O2>,verify', lowered,
            '-S', '-o', lowered], check=True)
    subprocess.run([codegen, '-stack-size-section', lowered, '-o', obj], check=True)
    btf=next(section.data for section in ELF(obj, machine=247).sections if section.name=='.BTF')
    assert ('bpf:stack-args:'+str(incoming)+':').encode() in btf
    disassembly=subprocess.check_output(['llvm-objdump-18', '-d', obj], text=True)
    if live and count==1:
        # Only r2 is an input after the named word. Saving r3-r5/r12
        # would require undeclared anonymous arguments at normal load.
        assert 'r12' not in disassembly
        assert '= r2' in disassembly
    if not live:
        assert '= r2' not in disassembly and 'r12' not in disassembly
