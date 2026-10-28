// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
extern unsigned int wait_flag(volatile unsigned int *flag);
static int flag_fd;
static void *release_flag(void *unused)
{
 unsigned int key=0,value=0;
 usleep(5000);
 return (void *)(long)bpf_map_update_elem(flag_fd,&key,&value,BPF_ANY);
}
static int arm(pthread_t *thread)
{
 unsigned int key=0,value=1;
 return bpf_map_update_elem(flag_fd,&key,&value,BPF_ANY) || pthread_create(thread,0,release_flag,0);
}
int main(void)
{
 char *log=calloc(1,8<<20);
 if(!log)return 2;
 printf("case,loaded,return_value\n");
 for(int tagged=0;tagged<2;++tagged) {
  const char *path=tagged?"/tagged.o":"/plain.o";
  memset(log,0,8<<20);
  LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=8<<20,.kernel_log_level=2);
  struct bpf_object *object=bpf_object__open_file(path,&options);
  int error=libbpf_get_error(object);
  if(!error)error=bpf_object__load(object);
  char file[80];snprintf(file,sizeof(file),"/output/%s.verifier",tagged?"tagged":"plain");
  FILE *out=fopen(file,"w");if(!out)return 2;fputs(log,out);fclose(out);
  if(!tagged) {
   printf("plain,%d,0\n",!error);
   if(!error)return 3;
   if(!libbpf_get_error(object))bpf_object__close(object);
   continue;
  }
  if(error){printf("tagged,0,0\n");return 4;}
  flag_fd=bpf_object__find_map_fd_by_name(object,"flag_map");
  long page=sysconf(_SC_PAGESIZE);
  void *mapping=mmap(0,page,PROT_READ|PROT_WRITE,MAP_SHARED,flag_fd,0);
  if(mapping==MAP_FAILED){perror("mmap flag");return 5;}
  pthread_t thread;void *producer;
  if(arm(&thread))return 6;
  unsigned int native=wait_flag((volatile unsigned int *)mapping);
  pthread_join(thread,&producer);if(producer)return 7;
  printf("native,1,%u\n",native);
  if(arm(&thread))return 8;
  LIBBPF_OPTS(bpf_test_run_opts,run);
  struct bpf_program *program=bpf_object__next_program(object,0);
  int executed=bpf_prog_test_run_opts(bpf_program__fd(program),&run);
  pthread_join(thread,&producer);if(producer)return 9;
  printf("tagged,1,%u\n",run.retval);
  munmap(mapping,page);bpf_object__close(object);
  if(executed || native!=7 || run.retval!=native)return 10;
 }
 free(log);return 0;
}
