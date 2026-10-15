// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <fstream>
#include <vector>
int main(){FILE *rows=fopen("/output/negative.csv","w");fputs("control,load_rc\n",rows);for(auto name:{"store32","store64","wide32"}){std::vector<char> log(2<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;auto *o=bpf_object__open_file((std::string("/")+name+".o").c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);std::ofstream(std::string("/output/")+name+".verifier")<<log.data();fprintf(rows,"%s,%d\n",name,rc);fflush(rows);if(!libbpf_get_error(o))bpf_object__close(o);if(rc>=0)return 2;}fclose(rows);return 0;}
