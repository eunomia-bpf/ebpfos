// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <vector>
#include <fstream>
#include <cerrno>
#include <cstdio>
#include <cstdarg>
static int diagnostic(libbpf_print_level,const char *fmt,va_list a){return vfprintf(stderr,fmt,a);}
int main(){libbpf_set_print(diagnostic);std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=4;auto *o=bpf_object__open_file("/0.o",&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/verifier.log")<<log.data();std::ofstream("/output/admission.csv")<<"rc,errno\n"<<rc<<','<<saved<<'\n';bpf_object__close(o);return rc?0:3;}
