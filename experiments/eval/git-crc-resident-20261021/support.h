// SPDX-License-Identifier: GPL-2.0-only
#include "api.h"
#include "manager.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <fstream>
#include <iterator>
#include <map>
#include <sched.h>
#include <sstream>
#include <string>
#include <sys/mman.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <vector>
#include <zlib.h>
static unsigned long long now(){timespec t={};if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(90);return t.tv_sec*1000000000ULL+t.tv_nsec;}
[[noreturn]] static void fail(const char *s){perror(s);_exit(91);}
static std::string read(const std::string &path){std::ifstream in(path,std::ios::binary);if(!in)fail("read file");return {std::istreambuf_iterator<char>(in),{}};}
static int state_map(bpf_object *object,unsigned size){bpf_map *map;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")&&bpf_map__value_size(map)==size)return bpf_map__fd(map);return -1;}
static bpf_object *load(const char *path,const char *label){
 static char log[16<<20];log[0]=0;bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=4;
 auto *object=bpf_object__open_file(path,&options);if(libbpf_get_error(object))fail("object open");int rc=bpf_object__load(object);std::ofstream(std::string("/output/")+label+"-verifier.log")<<log;if(rc)fail("object load");return object;
}
static void invoke(int fd,void *ctx,unsigned size){bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=ctx;options.ctx_size_in=size;if(bpf_prog_test_run_opts(fd,&options)||options.retval)fail("program run");}
