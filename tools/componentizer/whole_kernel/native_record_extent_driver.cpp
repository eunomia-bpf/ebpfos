// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
extern "C" unsigned long record_extent(unsigned long);
int main(int argc,char **argv)
{
 if(argc!=3)return 2;
 auto *object=bpf_object__open_file(argv[1],nullptr);
 if(libbpf_get_error(object))return 3;
 auto *program=bpf_object__find_program_by_name(object,"native_record_extent");
 if(!program)return 4;
 std::vector<char> log(4<<20);
 bpf_program__set_log_buf(program,log.data(),log.size());
 bpf_program__set_log_level(program,2);
 int rc=bpf_object__load(object);
 auto *file=fopen(argv[2],"w");if(!file)return 5;
 fputs(log.data(),file);fclose(file);if(rc)return 6;
 unsigned errors=0;
 for(unsigned input=0;input<4096;++input) {
  unsigned long context[38]{};context[0]=input;
  bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&run) || run.retval)return 7;
  errors+=context[22]!=record_extent(input);
 }
 bpf_prog_info info{};unsigned size=sizeof(info);
 if(bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&size))return 8;
 if(info.tier!=BPF_PROG_TIER_VERIFIED)return 9;
 bool independent=strstr(log.data(),"('record_extent') is safe for any args that match its prototype");
 printf("control,verdict,tier,independent\nnative_record_extent,%s,verified,%s\n",
     errors?"fail":"pass",independent?"yes":"no");
 bpf_object__close(object);
 return errors || !independent ? 10:0;
}
