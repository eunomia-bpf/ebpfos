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
 struct contract {const char *name;unsigned type,attach;} contracts[]={
  {"task_entry",BPF_PROG_TYPE_SYSCALL,0},
  {"raw_entry",BPF_PROG_TYPE_RAW_TRACEPOINT,0},
  {"typed_entry",BPF_PROG_TYPE_TRACING,BPF_TRACE_FENTRY},
  {"native_entry",BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE},
  {"native_sleepable",BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE},
  {"sleepable_modify",BPF_PROG_TYPE_TRACING,BPF_MODIFY_RETURN},
  {"sleepable_session",BPF_PROG_TYPE_TRACING,BPF_TRACE_FSESSION},
  {"packet_entry",BPF_PROG_TYPE_XDP,BPF_XDP},
  {"socket_entry",BPF_PROG_TYPE_SOCKET_FILTER,0},
  {"task_input_write",BPF_PROG_TYPE_SYSCALL,0},
  {"task_input_helper",BPF_PROG_TYPE_SYSCALL,0},
  {"task_context_overrun",BPF_PROG_TYPE_SYSCALL,0}
 };
 unsigned seen[sizeof(contracts)/sizeof(contracts[0])]={};
 bpf_object__for_each_program(program,object) {
  unsigned i;
  for(i=0;i<sizeof(contracts)/sizeof(contracts[0]);++i)
   if(!strcmp(bpf_program__name(program),contracts[i].name))break;
  assert(i<sizeof(contracts)/sizeof(contracts[0]) && !seen[i]++);
  assert(bpf_program__type(program)==contracts[i].type);
  assert(bpf_program__expected_attach_type(program)==contracts[i].attach);
  size_t bytes=bpf_program__insn_cnt(program)*sizeof(struct bpf_insn);
  void *original=malloc(bytes);assert(original);
  memcpy(original,bpf_program__insns(program),bytes);
  if (contracts[i].attach==BPF_TRACE_REPLACE) assert(bpf_program__set_attach_target(program,0,"section_missing_native")<0);
  assert(!bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT));
  if (contracts[i].attach==BPF_TRACE_REPLACE) {
   assert(!bpf_program__set_attach_target(program,0,"section_missing_native"));
   assert(!bpf_program__set_attach_target(program,0,"section_present_native"));
   assert(!bpf_program__set_attach_target(program,0,"section_missing_native"));
  }
  assert(!bpf_program__set_prepare_load_fn(program,observe,17));
  assert(bpf_program__type(program)==contracts[i].type);
  assert(bpf_program__expected_attach_type(program)==contracts[i].attach);
  assert(bpf_program__flags(program)==BPF_F_EBPFOS_COMPONENT);
  assert(!bpf_program__set_prepare_load_fn(program,NULL,0));
  assert(!memcmp(original,bpf_program__insns(program),bytes));free(original);
 }
 for(unsigned i=0;i<sizeof(contracts)/sizeof(contracts[0]);++i)assert(seen[i]);
 bpf_object__close(object);
 assert(!libbpf_unregister_prog_handler(handler));
}
''')
    binary = tmp_path/'check'
    subprocess.run(['cc', '-O2', *includes, source, library,
                    '-Wl,--wrap=btf__load_vmlinux_btf', '-Wl,--wrap=bpf_btf_get_next_id', '-lelf', '-lz', '-lzstd',
                    '-o', binary], check=True)
    subprocess.run([binary, obj], check=True)
