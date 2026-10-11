// SPDX-License-Identifier: GPL-2.0-only
#include "abi.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include <cerrno>
#include <cstring>
#include <fstream>
#include <vector>
static unsigned char initial(unsigned cpu, unsigned round, unsigned page, unsigned byte) {
 return static_cast<unsigned char>(cpu*31 + round*47 + page*13 + byte*7);
}
int main(int argc, char **argv) {
 if (argc != 2) return 2;
 bool compiled = strcmp(argv[1],"native") != 0;
 bpf_object *object=nullptr; bpf_link *link=nullptr; int map=-1;
 unsigned key=0, errors=0; Counts count={};
 long page_size=sysconf(_SC_PAGESIZE);
 if (page_size!=4096) return 9;
 auto *memory=static_cast<unsigned char *>(mmap(nullptr,64*page_size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0));
 if (memory==MAP_FAILED) return 11;
 count.pid=getpid();count.start=reinterpret_cast<unsigned long>(memory);count.end=count.start+64*page_size;
 if (compiled) {
  auto *kernel=btf__load_vmlinux_btf();
  if (!kernel || libbpf_get_error(kernel)) return 3;
  int target=btf__find_by_name_kind(kernel,"ptep_clear_flush",BTF_KIND_FUNC);
  if (target<1) return 3;
  auto *function=btf__type_by_id(kernel,target);
  auto *prototype=btf__type_by_id(kernel,function->type);
  int ptr=btf__resolve_type(kernel,btf_params(prototype)[2].type);
  int pte=btf__resolve_type(kernel,btf__type_by_id(kernel,ptr)->type);
  auto *type=btf__type_by_id(kernel,pte);
  if (!btf_is_struct(type) || type->size!=8) return 3;
  bpf_ebpfos_field_access field={static_cast<__u32>(pte),0,8,0};
  std::vector<char> log(4<<20);
  bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();
  opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  object=bpf_object__open_file(argv[1],&opts);
  if (!object || libbpf_get_error(object)) return 4;
  auto *program=bpf_object__find_program_by_name(object,"preserve");
  if (!program) return 4;
  bpf_map *internal=nullptr;
  bpf_object__for_each_map(internal,object)
   if (bpf_map__is_internal(internal) &&
       bpf_map__set_map_flags(internal,bpf_map__map_flags(internal)&~BPF_F_MMAPABLE)) return 4;
  auto *storage=bpf_object__next_map(object,nullptr);
  if (!storage || bpf_object__next_map(object,storage) || bpf_map__value_size(storage)!=sizeof(count)) return 7;
  if (bpf_map__set_initial_value(storage,&count,sizeof(count))) return 7;
  if (bpf_program__set_attach_target(program,0,"ptep_clear_flush")) return 4;
  if (bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT) ||
      bpf_program__set_ebpfos_field_accesses(program,&field,1)) return 4;
  int rc=bpf_object__load(object);
  std::ofstream("/output/verifier.log")<<log.data();
  fprintf(stderr,"LOAD rc=%d target=%d pte_type=%d field_offset=0 field_bytes=8\n",rc,target,pte);
  if (rc || bpf_object__btf_fd(object)<0) return 5;
  bpf_prog_info info={}; unsigned size=sizeof(info);
  if (bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size) || !info.jited_prog_len) return 6;
  unsigned bytes=info.jited_prog_len, slots=info.xlated_prog_len/8;
  std::vector<char> jit(bytes), xlated(info.xlated_prog_len);
  info={}; info.jited_prog_len=jit.size(); info.jited_prog_insns=reinterpret_cast<unsigned long>(jit.data());
  info.xlated_prog_len=xlated.size();info.xlated_prog_insns=reinterpret_cast<unsigned long>(xlated.data());
  if (bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size)) return 6;
  std::ofstream j("/output/jit.bin",std::ios::binary);j.write(jit.data(),jit.size());j.close();
  std::ofstream x("/output/xlated.bin",std::ios::binary);x.write(xlated.data(),xlated.size());x.close();
  fprintf(stderr,"PROGRAM slots=%u jited_bytes=%u\n",slots,bytes);
  map=bpf_map__fd(storage);
  fprintf(stderr,"MAP name=%s value_bytes=%u fd=%d\n",bpf_map__name(storage),bpf_map__value_size(storage),map);
  if (map<0) return 7;
  link=bpf_program__attach_trace(program);
  if (!link || libbpf_get_error(link)) return 8;
  btf__free(kernel);
 }
 puts("cpu,round,pages,compiled_stores,changed,not_present,writable,parent_errors,child_errors");
 for (unsigned cpu=0;cpu<4;++cpu) {
  cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);
  if (sched_setaffinity(0,sizeof(mask),&mask)) return 10;
  for (unsigned round=0;round<4;++round) {
   Counts prior=count;
   if (mmap(memory,64*page_size,PROT_READ|PROT_WRITE,
            MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)!=memory) return 18;
   for (unsigned page=0;page<64;++page) for (unsigned byte=0;byte<4096;++byte)
    memory[page*4096+byte]=initial(cpu,round,page,byte);
   int release[2],reply[2]; if (pipe(release) || pipe(reply)) return 12;
   pid_t child=fork();if (child<0) return 13;
   if (!child) {
    close(release[1]);close(reply[0]);char token;unsigned child_errors=0;
    if (read(release[0],&token,1)!=1) _exit(14);
    for (unsigned page=0;page<64;++page) for (unsigned byte=0;byte<4096;++byte)
     child_errors+=memory[page*4096+byte]!=initial(cpu,round,page,byte);
    if (write(reply[1],&child_errors,sizeof(child_errors))!=sizeof(child_errors)) _exit(14);
    _exit(child_errors?15:0);
   }
   close(release[0]);close(reply[1]);
   for (unsigned page=0;page<64;++page) {
    memory[page*4096]^=0x5a;memory[page*4096+4095]^=0xa5;
   }
   unsigned parent_errors=0,child_errors=0;
   for (unsigned page=0;page<64;++page) for (unsigned byte=0;byte<4096;++byte) {
    unsigned char expected=initial(cpu,round,page,byte);
    if (!byte) expected^=0x5a; if (byte==4095) expected^=0xa5;
    parent_errors+=memory[page*4096+byte]!=expected;
   }
   if (compiled && bpf_map_lookup_elem(map,&key,&count)) return 7;
   char token=1;if (write(release[1],&token,1)!=1 || read(reply[0],&child_errors,sizeof(child_errors))!=sizeof(child_errors)) return 16;
   int status=0;if (waitpid(child,&status,0)!=child || status) return 17;
   close(release[1]);close(reply[0]);
   printf("%u,%u,64,%llu,%llu,%llu,%llu,%u,%u\n",cpu,round,count.calls-prior.calls,count.changed-prior.changed,count.not_present-prior.not_present,count.writable-prior.writable,parent_errors,child_errors);
   errors+=parent_errors+child_errors;
   if (compiled) errors+=count.calls-prior.calls!=64 || count.changed || count.not_present || count.writable;
  }
 }
 fprintf(stderr,"DONE mode=%s pages=1024 errors=%u\n",compiled?"compiled":"native",errors);
 if (compiled) {bpf_link__destroy(link);bpf_object__close(object);}
 if (munmap(memory,64*page_size)) return 18;
 return errors?19:0;
}
