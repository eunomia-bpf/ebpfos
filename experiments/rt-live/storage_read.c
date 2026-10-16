// SPDX-License-Identifier: GPL-2.0-only
// Execute generated read-only allocation diagnostics; never attach a source entry.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 int reject=!strcmp(argv[3],"reject");char *end;
 unsigned long long expected=reject?0:strtoull(argv[3],&end,0);
 if(!reject && *end)return 2;
 unsigned count=strtoul(argv[4],&end,0);if(*end || count>4096 || !count)return 2;
 size_t capacity=8U<<20;char *buffer=calloc(1,capacity);if(!buffer)return 2;
 LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=buffer,.kernel_log_size=capacity,.kernel_log_level=2);
 struct bpf_object *object=bpf_object__open_file(argv[1],&opts);int rc=libbpf_get_error(object);const char *stage="open";
 if(!rc) {
  struct bpf_program *program;struct bpf_map *map;
  bpf_object__for_each_map(map,object)if(bpf_map__is_internal(map))bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE);
  bpf_object__for_each_program(program,object)bpf_program__set_flags(program,BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT);
  stage="load";rc=bpf_object__load(object);
 }
 char path[4096];snprintf(path,sizeof(path),"%s.verifier",argv[2]);FILE *log=fopen(path,"w");if(!log)return 2;fwrite(buffer,1,strnlen(buffer,capacity),log);fclose(log);
 int load_rc=rc;unsigned executed=0,differences=0;
 if(!rc && !reject) {
  struct bpf_program *program=bpf_object__find_program_by_name(object,"__v_scalar_driver");
  if(!program){stage="program";rc=-ENOENT;}
  else for(unsigned i=0;i<count;++i) {
   uint64_t frame[6]={i,~(uint64_t)i,0x12345678,17,0x9abcdef0,~UINT64_C(0)};
   LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=frame,.ctx_size_in=sizeof(frame));
   stage="execute";rc=bpf_prog_test_run_opts(bpf_program__fd(program),&run);if(rc)break;
   ++executed;
   differences+=run.retval!=0 || frame[5]!=expected || frame[0]!=i || frame[1]!=~(uint64_t)i || frame[2]!=0x12345678 || frame[3]!=17 || frame[4]!=0x9abcdef0;
  }
 }
 int bounds=strstr(buffer,"access beyond struct")!=NULL || strstr(buffer,"invalid access to memory")!=NULL;
 int pass=reject?(!strcmp(stage,"load") && load_rc==-EACCES && bounds):(!rc && executed==count && !differences);
 snprintf(path,sizeof(path),"%s.json",argv[2]);FILE *record=fopen(path,"w");if(!record)return 2;
 fprintf(record,"{\"stage\":\"%s\",\"rc\":%d,\"load_rc\":%d,\"expected\":%llu,\"executed\":%u,\"differences\":%u,\"bounds_refusal\":%s,\"pass\":%s,\"original_function_executed\":false}\n",stage,rc,load_rc,expected,executed,differences,bounds?"true":"false",pass?"true":"false");fclose(record);
 printf("storage read %s rc=%d calls=%u differences=%u\n",pass?"PASS":"FAIL",rc,executed,differences);
 if(object && !libbpf_get_error(object))bpf_object__close(object);free(buffer);return pass?0:1;
}
