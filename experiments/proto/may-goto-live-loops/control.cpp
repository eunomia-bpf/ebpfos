// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <string>
#include <fstream>
#include <sys/wait.h>
#include <unistd.h>
#include <fcntl.h>
#include <linux/bpf.h>
using U64=unsigned long long;
struct Counters{U64 calls,errors,exhausted,reads,edges,max_edges,last_expected,last_actual;};
int main(int argc,char **argv){if(argc!=3)return 2;bool shadow=!strcmp(argv[2],"shadow");std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=7;
 auto *obj=bpf_object__open_file(argv[1],&opts);if(libbpf_get_error(obj))return 3;
 int rc=bpf_object__load(obj);std::ofstream("/output/verifier.log")<<log.data();if(rc)return 4;
 std::vector<bpf_link*> links;bpf_program *prog;unsigned attached=0;bpf_object__for_each_program(prog,obj){auto *link=bpf_program__attach(prog);long error=libbpf_get_error(link);printf("ATTACH,%s,%ld\n",bpf_program__name(prog),error);if(!error){links.push_back(link);attached++;}}
 if(attached<3)return 5;
 int config=-1,map=-1;bpf_map *m;bpf_object__for_each_map(m,obj){if(strstr(bpf_map__name(m),".bss"))config=bpf_map__fd(m);if(!strcmp(bpf_map__name(m),"counters"))map=bpf_map__fd(m);}if(config<0||map<0)return 6;
 unsigned key=0;unsigned settings[2]={1,shadow};if(bpf_map_update_elem(config,&key,settings,BPF_ANY))return 7;
 pid_t child=fork();if(!child){int output=open("/output/workload.txt",O_WRONLY|O_CREAT|O_TRUNC,0600),error=open("/output/workload.err",O_WRONLY|O_CREAT|O_TRUNC,0600);dup2(output,1);dup2(error,2);execl("/bin/busybox","busybox","sh","/workload.sh",(char*)nullptr);_exit(127);}if(child<0||waitpid(child,&rc,0)!=child)return 13;settings[0]=0;if(bpf_map_update_elem(config,&key,settings,BPF_ANY))return 8;
 auto collect=[&](const char *path,bool stress){std::ofstream out(path);out<<"function,calls,errors,exhausted,reads,edges,max_edges,last_expected,last_actual\n";const char *names[]={"strnlen","strcmp","strncmp","strlen"};unsigned errors=0,covered=0;int cpus=libbpf_num_possible_cpus();std::vector<Counters> per(cpus);
 for(key=0;key<4;key++){if(bpf_map_lookup_elem(map,&key,per.data()))return std::pair<unsigned,unsigned>{0,1};Counters sum={};for(auto &r:per){sum.calls+=r.calls;sum.errors+=r.errors;sum.exhausted+=r.exhausted;sum.reads+=r.reads;sum.edges+=r.edges;if(r.max_edges>sum.max_edges)sum.max_edges=r.max_edges;if(r.errors){sum.last_expected=r.last_expected;sum.last_actual=r.last_actual;}}
 out<<names[key]<<','<<sum.calls<<','<<sum.errors<<','<<sum.exhausted<<','<<sum.reads<<','<<sum.edges<<','<<sum.max_edges<<','<<sum.last_expected<<','<<sum.last_actual<<'\n';errors+=stress?(sum.errors!=sum.exhausted):sum.errors;covered+=bool(sum.calls);if(stress && key!=2 && !sum.exhausted)errors++;}
 return std::pair<unsigned,unsigned>{covered,errors};};
 auto normal=collect("/output/counts.csv",false);
 std::vector<Counters> empty(libbpf_num_possible_cpus());for(unsigned k=0;k<4;k++)if(bpf_map_update_elem(map,&k,empty.data(),BPF_ANY))return 14;
 std::ifstream symbols("/proc/kallsyms");std::string line,names2[]={"strnlen","strcmp","strlen"},addresses[3];while(std::getline(symbols,line))for(unsigned i=0;i<3;i++)if(line.size()>names2[i].size()+2 && line.substr(line.size()-names2[i].size()-1)==" "+names2[i])addresses[i]="0x"+line.substr(0,line.find(' '));
 std::string arg0="length_address="+addresses[0],arg1="compare_address="+addresses[1],arg2="unbounded_address="+addresses[2];key=0;settings[0]=1;if(bpf_map_update_elem(config,&key,settings,BPF_ANY))return 15;
 child=fork();if(!child){execl("/bin/busybox","busybox","insmod","/stress.ko",arg0.c_str(),arg1.c_str(),arg2.c_str(),(char*)nullptr);_exit(127);}int stressStatus;if(child<0||waitpid(child,&stressStatus,0)!=child)return 16;settings[0]=0;if(bpf_map_update_elem(config,&key,settings,BPF_ANY))return 17;
 auto stress=collect("/output/stress.csv",shadow);unsigned errors=normal.second+stress.second,covered=normal.first;if(stressStatus)errors++;
 for(auto *link:links)bpf_link__destroy(link);bpf_object__close(obj);printf("VERDICT,%u,%u,%d\n",covered,errors,rc);return errors?10:covered<3?11:rc?12:0;}
