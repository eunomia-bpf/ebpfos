// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
struct request {unsigned int function,seed;};
#ifndef ASM_ANSWER_WORDS
#define ASM_ANSWER_WORDS 1024
#endif
struct answer {int result;unsigned int untouched;unsigned long values[ASM_ANSWER_WORDS];};
static char log_buffer[4*1024*1024];
int main(int argc,char **argv) {
  bool loadOnly=argc==2 && !std::strcmp(argv[1],"--load-only");
  if (argc!=1 && !loadOnly) return 2;
  bpf_object_open_opts options{};options.sz=sizeof(options);options.kernel_log_level=1;
  auto *object=bpf_object__open_file("/closure.o",&options);
  if (!object || libbpf_get_error(object)) return 1;
  bpf_program *program;
  bpf_object__for_each_program(program,object) bpf_program__set_log_buf(program,log_buffer,sizeof(log_buffer));
  int error=bpf_object__load(object);
  if (FILE *log=std::fopen("/verifier.log","w")) {std::fputs(log_buffer,log);std::fclose(log);}
  if (error) {std::printf("WRITE_REJECT status=%d errno=%d\n",error,errno);return 1;}
  program=bpf_object__find_program_by_name(object,"write_closure_driver");
  bpf_map *map,*answerMap=nullptr;
  bpf_object__for_each_map(map,object) if (std::strstr(bpf_map__name(map),".answer")) answerMap=map;
  if (!program || !answerMap || bpf_map__value_size(answerMap)!=sizeof(answer)) return 1;
  int fd=bpf_program__fd(program);bpf_prog_info info{};unsigned size=sizeof(info);
  if (bpf_obj_get_info_by_fd(fd,&info,&size)) return 1;
  // Retain evidence of actual source subprograms. A previous experiment saw
  // libbpf discard invalid optional BTF and still load the bytecode.
  if (!info.btf_id || !info.nr_func_info) {std::fputs("WRITE_MISSING_BTF\n",stderr);return 1;}
  auto *functions=static_cast<bpf_func_info *>(std::calloc(info.nr_func_info,sizeof(bpf_func_info)));
  auto *types=btf__load_from_kernel_by_id(info.btf_id);
  if (!functions || !types || libbpf_get_error(types)) return 1;
  bpf_prog_info bodies{};bodies.nr_func_info=info.nr_func_info;bodies.func_info_rec_size=sizeof(*functions);
  bodies.func_info=reinterpret_cast<unsigned long>(functions);size=sizeof(bodies);
  if (bpf_obj_get_info_by_fd(fd,&bodies,&size)) return 1;
  for (unsigned i=0;i<bodies.nr_func_info;++i) {
    auto *type=btf__type_by_id(types,functions[i].type_id);
    if (!type || !btf_is_func(type)) return 1;
    std::printf("WRITE_BODY name=%s\n",btf__name_by_offset(types,type->name_off));
  }
  btf__free(types);std::free(functions);
  std::printf("WRITE_ADMITTED jited_len=%u subprograms=%u\n",info.jited_prog_len,info.nr_jited_func_lens);
  if (loadOnly) {bpf_object__close(object);return 0;}
  for (unsigned function=0;function<2;++function) for (unsigned seed=0;seed<512;++seed) {
    request input{function,seed};bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=&input;run.ctx_size_in=sizeof(input);
    error=bpf_prog_test_run_opts(fd,&run);
    if (error || run.retval) {std::printf("WRITE_RUN_ERROR function=%u seed=%u error=%d result=%u\n",function,seed,error,run.retval);return 1;}
    unsigned key=0;answer output{};
    if (bpf_map_lookup_elem(bpf_map__fd(answerMap),&key,&output)) return 1;
    std::printf("CASE %u %u %d %u",function,seed,output.result,output.untouched);
    for (auto value:output.values) std::printf(" %lu",value);
    std::puts("");
  }
  bpf_object__close(object);std::puts("WRITE_EXECUTED selections=2 cases=1024");return 0;
}
