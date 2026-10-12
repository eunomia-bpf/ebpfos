/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sched.h>
#ifndef WRITE_CPU_INSTANCES
#define WRITE_CPU_INSTANCES 1
#endif
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched;
#ifdef WRITE_VALUE_WORDS
  unsigned long values[WRITE_VALUE_WORDS];
#elif defined(WRITE_BYTE_READ_DRIVER)
  unsigned long values[48];
#elif defined(WRITE_BUFFER_DRIVER)
  unsigned int state[16]; unsigned char output[64];
#elif defined(WRITE_MINMAX_DRIVER)
  unsigned int states[8][7];
#elif defined(WRITE_LOAD_EXPORT_DRIVER)
  unsigned long values[24];
#elif defined(WRITE_LOAD_TICK_DRIVER)
  unsigned long values[16];
#elif defined(WRITE_VMA_DRIVER)
  unsigned long values[40];
#elif defined(WRITE_BITMAP_DRIVER)
  unsigned long values[32];
#elif defined(WRITE_TIME_DRIVER)
  unsigned long values[8];
#else
  unsigned long values[4];
#endif
};
static char log_buffer[4*1024*1024];
int main(int argc, char **argv) {
  int load_only=argc==2 && !strcmp(argv[1],"--load-only");
  if (argc!=1 && !load_only) return 2;
  // A program log must not overwrite libbpf's separate BTF-load diagnostic.
  LIBBPF_OPTS(bpf_object_open_opts, options, .kernel_log_level=1);
  struct bpf_object *object=bpf_object__open_file("/closure.o",&options);
  if (!object || libbpf_get_error(object)) return 1;
  struct bpf_program *program;
  bpf_object__for_each_program(program,object) {
#ifdef WRITE_EBPFOS_COMPONENT
    bpf_program__set_flags(program, bpf_program__flags(program) |
        BPF_F_SLEEPABLE | BPF_F_EBPFOS_COMPONENT);
#endif
    bpf_program__set_log_buf(program,log_buffer,sizeof(log_buffer));
  }
  int error=bpf_object__load(object);
  FILE *log=fopen("/verifier.log","w");
  if (log) { fputs(log_buffer,log); fclose(log); }
  printf("VERIFIER_SAVED bytes=%zu\n",strlen(log_buffer));
  if (error) { printf("WRITE_REJECT status=%d errno=%d\n",error,errno); return 1; }
  program=bpf_object__find_program_by_name(object,"write_closure_driver");
  struct bpf_map *map,*answer_map=NULL;
  bpf_object__for_each_map(map,object)
    if (strstr(bpf_map__name(map),".answer")) answer_map=map;
  if (!program || !answer_map || bpf_map__value_size(answer_map)!=sizeof(struct answer)) {
    fprintf(stderr,"WRITE_OUTPUT_LAYOUT program=%d map=%d actual=%u expected=%zu\n",
        !!program,!!answer_map,answer_map?bpf_map__value_size(answer_map):0,sizeof(struct answer));
    return 1;
  }
  int fd=bpf_program__fd(program);
  struct bpf_prog_info info={}; unsigned int size=sizeof(info);
  if (bpf_obj_get_info_by_fd(fd,&info,&size)) return 1;
  // libbpf may load bytecode after discarding optional, rejected BTF. Record
  // actual loaded function membership rather than crediting a typed object
  // from the input file or its JIT function count alone.
  if (!info.btf_id || !info.nr_func_info) {
    fprintf(stderr,"WRITE_MISSING_BTF btf_id=%u function_records=%u\n",
        info.btf_id,info.nr_func_info);
    return 1;
  }
  struct bpf_func_info *functions=calloc(info.nr_func_info,sizeof(*functions));
  struct btf *types=btf__load_from_kernel_by_id(info.btf_id);
  if (!functions || !types || libbpf_get_error(types)) return 1;
  // Use a fresh request: counts returned by the first query must not request
  // unrelated map/JIT arrays without their corresponding output buffers.
  struct bpf_prog_info bodies={.nr_func_info=info.nr_func_info,
      .func_info_rec_size=sizeof(*functions),.func_info=(unsigned long)functions};
  size=sizeof(bodies);
  if (bpf_obj_get_info_by_fd(fd,&bodies,&size)) {
    perror("loaded function records"); return 1;
  }
  for (unsigned int i=0;i<bodies.nr_func_info;++i) {
    const struct btf_type *type=btf__type_by_id(types,functions[i].type_id);
    if (!type || !btf_is_func(type)) return 1;
    printf("WRITE_BODY name=%s\n",btf__name_by_offset(types,type->name_off));
  }
  btf__free(types); free(functions);
  printf("WRITE_ADMITTED jited_len=%u subprograms=%u\n",info.jited_prog_len,info.nr_jited_func_lens);
  if (load_only) { bpf_object__close(object); return 0; }
  for (unsigned int function=0;function<2*WRITE_CPU_INSTANCES;++function) {
    if (WRITE_CPU_INSTANCES > 1) {
      cpu_set_t affinity; CPU_ZERO(&affinity); CPU_SET(function/2,&affinity);
      if (sched_setaffinity(0,sizeof(affinity),&affinity)) return 1;
    }
    for (unsigned int seed=0;seed<512;++seed) {
      struct request request={function,seed};
      LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=&request,.ctx_size_in=sizeof(request));
      error=bpf_prog_test_run_opts(fd,&run);
      if (error || run.retval) {
        printf("WRITE_RUN_ERROR function=%u seed=%u error=%d result=%u errno=%d\n",function,seed,error,run.retval,errno);
        return 1;
      }
      unsigned int key=0; struct answer answer;
      if (bpf_map_lookup_elem(bpf_map__fd(answer_map),&key,&answer)) return 1;
      printf("CASE %u %u %d %u",function,seed,answer.result,answer.untouched);
#ifdef WRITE_VALUE_WORDS
      for (unsigned int i=0;i<WRITE_VALUE_WORDS;++i) printf(" %lu",answer.values[i]);
#elif defined(WRITE_BYTE_READ_DRIVER)
      for (unsigned int i=0;i<48;++i) printf(" %lu",answer.values[i]);
#elif defined(WRITE_BUFFER_DRIVER)
      for (unsigned int i=0;i<16;++i) printf(" %u",answer.state[i]);
      for (unsigned int i=0;i<64;++i) printf(" %u",answer.output[i]);
#elif defined(WRITE_MINMAX_DRIVER)
      for (unsigned int step=0;step<8;++step)
        for (unsigned int i=0;i<7;++i) printf(" %u",answer.states[step][i]);
#elif defined(WRITE_LOAD_EXPORT_DRIVER)
      for (unsigned int i=0;i<24;++i) printf(" %lu",answer.values[i]);
#elif defined(WRITE_LOAD_TICK_DRIVER)
      for (unsigned int i=0;i<16;++i) printf(" %lu",answer.values[i]);
#elif defined(WRITE_VMA_DRIVER)
      for (unsigned int i=0;i<40;++i) printf(" %lu",answer.values[i]);
#elif defined(WRITE_BITMAP_DRIVER)
      for (unsigned int i=0;i<32;++i) printf(" %lu",answer.values[i]);
#elif defined(WRITE_TIME_DRIVER)
      for (unsigned int i=0;i<8;++i) printf(" %lu",answer.values[i]);
#else
      printf(" %lu %lu %lu %lu",
          answer.values[0],answer.values[1],answer.values[2],answer.values[3]);
#endif
      puts("");
    }
  }
  bpf_object__close(object);
  printf("WRITE_EXECUTED selections=%u cases=%u\n",2*WRITE_CPU_INSTANCES,1024*WRITE_CPU_INSTANCES);
  return 0;
}
