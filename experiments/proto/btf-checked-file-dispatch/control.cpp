// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <linux/capability.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include "abi.h"
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");int fd=-1,map=-1;unsigned key=0;std::vector<char> log(32<<20);bpf_object *object=nullptr;
 if(!strcmp(argv[1],"no-boot")){
  __user_cap_header_struct header={_LINUX_CAPABILITY_VERSION_3,0};__user_cap_data_struct caps[2]={};
  unsigned word=CAP_SYS_BOOT/32,bit=1U<<(CAP_SYS_BOOT%32);
  if(syscall(SYS_capget,&header,caps) || !(caps[word].effective&bit))return 8;
  caps[word].effective&=~bit;caps[word].permitted&=~bit;caps[word].inheritable&=~bit;
  if(syscall(SYS_capset,&header,caps))return 8;
 }
 if(native){fd=open("/dev/proto_dispatch",O_RDWR);if(fd<0)return 3;}else{bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=7;object=bpf_object__open_file("/caller.o",&opts);if(libbpf_get_error(object))return 4;auto *program=bpf_object__next_program(object,nullptr);bpf_program__set_flags(program,BPF_F_SLEEPABLE);int rc=bpf_object__load(object);std::ofstream("/output/verifier.log")<<log.data();if(rc)return 5;fd=bpf_program__fd(program);bpf_map *m;bpf_object__for_each_map(m,object)if(strstr(bpf_map__name(m),".bss")&&bpf_map__value_size(m)==sizeof(Request))map=bpf_map__fd(m);if(map<0)return 6;}
 puts("id,site,offset,whence,mode,result,position,cursor,elapsed_ns,errors");unsigned errors=0,id=0;
 auto enter=[&](Request &r){if(native)return ioctl(fd,PROTO_RUN,&r);if(bpf_map_update_elem(map,&key,&r,BPF_ANY))return -1;bpf_test_run_opts t={};t.sz=sizeof(t);if(bpf_prog_test_run_opts(fd,&t))return -1;
#ifdef PROTO_CHECKED_STATUS
 unsigned expected=r.mode ? unsigned(-91) : 0;if(t.retval!=expected)return -1;
#else
 if(t.retval)return -1;
#endif
return bpf_map_lookup_elem(map,&key,&r);};
 for(unsigned round=0;round<32;round++)for(unsigned site=0;site<3;site++){long long offsets[]={0,1,2,3,8,-1,0,2};Request r={site,(unsigned long long)offsets[round%8],round%5==4?2ULL:0ULL,0,0,0,0,0};int rc=enter(r);long long expected=site==0?-21:site==2?0:((long long)r.offset<0||r.whence>1)?-22:(long long)r.offset;unsigned bad=rc||((long long)r.result!=expected)||r.cursor!=1;errors+=bad;printf("%u,%llu,%lld,%llu,%llu,%lld,%lld,%llu,%llu,%u\n",id++,r.site,(long long)r.offset,r.whence,r.mode,(long long)r.result,(long long)r.position,r.cursor,r.elapsed,bad);
 if(!native)for(unsigned mode=1;mode<4;mode++){Request invalid=r;invalid.mode=mode;unsigned long long before=invalid.position;rc=enter(invalid);bad=rc||((long long)invalid.result!=-91)||invalid.position!=before||invalid.cursor!=1;errors+=bad;printf("%u,%llu,%lld,%llu,%llu,%lld,%lld,%llu,%llu,%u\n",id++,invalid.site,(long long)invalid.offset,invalid.whence,invalid.mode,(long long)invalid.result,(long long)invalid.position,invalid.cursor,invalid.elapsed,bad);}}
 if(object)bpf_object__close(object);else close(fd);return errors?7:0;}
