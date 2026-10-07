/* SPDX-License-Identifier: GPL-2.0-only */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
struct request { unsigned int function,seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
static char log_buffer[4*1024*1024];
int main(void) {
  LIBBPF_OPTS(bpf_object_open_opts, options,
    .kernel_log_buf=log_buffer,.kernel_log_size=sizeof(log_buffer),.kernel_log_level=1);
  struct bpf_object *object=bpf_object__open_file("/closure.o",&options);
  if (!object || libbpf_get_error(object)) return 1;
  int error=bpf_object__load(object);
  FILE *log=fopen("/verifier.log","w");
  if (log) { fputs(log_buffer,log); fclose(log); }
  printf("VERIFIER_SAVED bytes=%zu\n",strlen(log_buffer));
  if (error) { printf("WRITE_REJECT status=%d errno=%d\n",error,errno); return 1; }
  struct bpf_program *program=bpf_object__find_program_by_name(object,"write_closure_driver");
  struct bpf_map *map,*answer_map=NULL;
  bpf_object__for_each_map(map,object)
    if (strstr(bpf_map__name(map),".answer")) answer_map=map;
  if (!program || !answer_map || bpf_map__value_size(answer_map)!=sizeof(struct answer)) return 1;
  int fd=bpf_program__fd(program);
  struct bpf_prog_info info={}; unsigned int size=sizeof(info);
  if (bpf_obj_get_info_by_fd(fd,&info,&size)) return 1;
  printf("WRITE_ADMITTED jited_len=%u subprograms=%u\n",info.jited_prog_len,info.nr_jited_func_lens);
  for (unsigned int function=0;function<2;++function)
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
      printf("CASE %u %u %d %u %lu %lu %lu %lu\n",function,seed,answer.result,
          answer.untouched,answer.values[0],answer.values[1],answer.values[2],answer.values[3]);
    }
  bpf_object__close(object);
  puts("WRITE_EXECUTED functions=2 cases=1024");
  return 0;
}
