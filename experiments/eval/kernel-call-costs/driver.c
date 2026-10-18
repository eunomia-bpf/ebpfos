// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include <errno.h>
#include <unistd.h>
struct sample {uint64_t begin,end,first,last,backwards,calls;};

int main(int argc,char **argv){
 if(argc!=2)return 2;char path[4096];snprintf(path,sizeof(path),"%s-verifier.log",argv[1]);FILE *log=fopen(path,"w");char *buffer=calloc(1,1<<20);if(!buffer||!log)return 2;
 LIBBPF_OPTS(bpf_object_open_opts,open_opts,.kernel_log_buf=buffer,.kernel_log_size=1<<20,.kernel_log_level=4);
 struct bpf_object *obj=bpf_object__open_file("/driver.o",&open_opts);int rc=libbpf_get_error(obj);
 if(!rc){struct bpf_program *p;bpf_object__for_each_program(p,obj){bpf_program__set_log_buf(p,buffer,1<<20);bpf_program__set_log_level(p,4);}rc=bpf_object__load(obj);}
 fputs(buffer,log);fclose(log);if(rc){fprintf(stderr,"driver load %d\n",rc);return 3;}
 struct bpf_program *program=bpf_object__next_program(obj,NULL);int fd=bpf_program__fd(program),map=bpf_object__find_map_fd_by_name(obj,"samples");
 uint64_t before=((uint64_t)getpid()<<32)|(uint32_t)syscall(186);LIBBPF_OPTS(bpf_test_run_opts,run);
 rc=bpf_prog_test_run_opts(fd,&run);uint64_t after=before;struct sample sample={0};unsigned key=0;rc=rc?rc:bpf_map_lookup_elem(map,&key,&sample);
 if(rc||run.retval||sample.calls!=8192||sample.backwards||!sample.first||sample.first!=before||sample.last!=after||sample.end<=sample.begin){fprintf(stderr,"driver result %d; calls=%llu backwards=%llu first=%llu [%llu,%llu] last=%llu\n",rc,(unsigned long long)sample.calls,(unsigned long long)sample.backwards,(unsigned long long)sample.first,(unsigned long long)before,(unsigned long long)after,(unsigned long long)sample.last);return 4;}
 snprintf(path,sizeof(path),"%s-kernel-calls.csv",argv[1]);FILE *out=fopen(path,"w");if(!out)return 5;
 fprintf(out,"calls,begin_ns,end_ns,elapsed_ns,first_value,last_value,expected_first,expected_last,backwards,clock\n%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,CLOCK_MONOTONIC\n",(unsigned long long)sample.calls,(unsigned long long)sample.begin,(unsigned long long)sample.end,(unsigned long long)(sample.end-sample.begin),(unsigned long long)sample.first,(unsigned long long)sample.last,(unsigned long long)before,(unsigned long long)after,(unsigned long long)sample.backwards);fclose(out);
 struct bpf_prog_info info={0};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(fd,&info,&size))return 6;
 unsigned length=info.jited_prog_len;unsigned char *code=calloc(1,length);uint64_t address=0;memset(&info,0,sizeof(info));info.jited_prog_len=length;info.jited_prog_insns=(uint64_t)code;info.nr_jited_ksyms=1;info.jited_ksyms=(uint64_t)&address;
 if(bpf_obj_get_info_by_fd(fd,&info,&size)||!length||!address)return 6;
 snprintf(path,sizeof(path),"%s-jit.bin",argv[1]);out=fopen(path,"wb");if(!out)return 6;fwrite(code,1,length,out);fclose(out);
 snprintf(path,sizeof(path),"%s-jit.csv",argv[1]);out=fopen(path,"w");if(!out)return 6;fprintf(out,"address,bytes\n%llu,%u\n",(unsigned long long)address,length);fclose(out);
 bpf_object__close(obj);free(buffer);free(code);return 0;
}
