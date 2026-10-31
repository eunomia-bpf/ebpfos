"""Component preparation preserves libbpf's section-defined load contracts."""
import subprocess
from tests.toolchain import ROOT, libbpf


def test_program_context_sections(tmp_path):
    library = libbpf()
    obj = tmp_path/'contexts.o'
    includes = ['-I'+str(library.parent.parent/'uapi'), '-I'+str(ROOT/'kernel/tools/lib')]
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes,
                    '-I/usr/include/x86_64-linux-gnu', '-c',
                    ROOT/'runtime/tests/program_context.bpf.c', '-o', obj], check=True)
    source = tmp_path/'check.c'
    source.write_text(r'''
#include <assert.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
struct btf *__wrap_btf__load_vmlinux_btf(void)
{
 struct btf *types=btf__new_empty();assert(!libbpf_get_error(types));
 int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);assert(integer>0);
 int proto=btf__add_func_proto(types,integer);assert(proto>0);
 assert(btf__add_func(types,"section_present_native",BTF_FUNC_GLOBAL,proto)>0);
 return types;
}
int __wrap_bpf_btf_get_next_id(__u32 start,__u32 *next)
{ errno=ENOENT;return -1; }
static int observe(struct bpf_program *p, struct bpf_prog_load_opts *opts, long cookie)
{ return -ECANCELED; }
int main(int argc, char **argv) {
 assert(argc==2);
 int handler=libbpf_register_prog_handler("component/", BPF_PROG_TYPE_TRACING, BPF_TRACE_REPLACE, NULL);
 assert(handler>=0);
 struct bpf_object *object=bpf_object__open_file(argv[1],NULL);
 assert(!libbpf_get_error(object));
 struct bpf_program *program;
 unsigned types[]={BPF_PROG_TYPE_SYSCALL,BPF_PROG_TYPE_RAW_TRACEPOINT,
                   BPF_PROG_TYPE_TRACING,BPF_PROG_TYPE_TRACING,
                   BPF_PROG_TYPE_TRACING,BPF_PROG_TYPE_TRACING,
                   BPF_PROG_TYPE_XDP,BPF_PROG_TYPE_SOCKET_FILTER};
 unsigned attaches[]={0,0,BPF_TRACE_FENTRY,BPF_TRACE_REPLACE,BPF_MODIFY_RETURN,BPF_TRACE_FSESSION,BPF_XDP,0};
 unsigned i=0;
 bpf_object__for_each_program(program,object) {
  assert(i<8);
  assert(bpf_program__type(program)==types[i]);
  assert(bpf_program__expected_attach_type(program)==attaches[i]);
  size_t bytes=bpf_program__insn_cnt(program)*sizeof(struct bpf_insn);
  void *original=malloc(bytes);assert(original);
  memcpy(original,bpf_program__insns(program),bytes);
  if (i==3) assert(bpf_program__set_attach_target(program,0,"section_missing_native")<0);
  assert(!bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT));
  if (i==3) {
   assert(!bpf_program__set_attach_target(program,0,"section_missing_native"));
   assert(!bpf_program__set_attach_target(program,0,"section_present_native"));
   assert(!bpf_program__set_attach_target(program,0,"section_missing_native"));
  }
  assert(!bpf_program__set_prepare_load_fn(program,observe,17));
  assert(bpf_program__type(program)==types[i]);
  assert(bpf_program__expected_attach_type(program)==attaches[i]);
  assert(bpf_program__flags(program)==BPF_F_EBPFOS_COMPONENT);
  assert(!bpf_program__set_prepare_load_fn(program,NULL,0));
  assert(!memcmp(original,bpf_program__insns(program),bytes));free(original);
  ++i;
 }
 assert(i==8);bpf_object__close(object);
 assert(!libbpf_unregister_prog_handler(handler));
}
''')
    binary = tmp_path/'check'
    subprocess.run(['cc', '-O2', *includes, source, library,
                    '-Wl,--wrap=btf__load_vmlinux_btf', '-Wl,--wrap=bpf_btf_get_next_id', '-lelf', '-lz', '-lzstd',
                    '-o', binary], check=True)
    subprocess.run([binary, obj], check=True)
