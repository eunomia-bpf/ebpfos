// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <sched.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
using U64=unsigned long long;
static void need(bool ok,const char *s){if(!ok){perror(s);exit(2);}}
static std::string clock_name(){std::ifstream f("/sys/devices/system/clocksource/clocksource0/current_clocksource");std::string s;f>>s;return s;}
static void clock_tsc(){for(unsigned i=0;i<50;i++){std::ofstream("/sys/devices/system/clocksource/clocksource0/current_clocksource")<<"tsc\n";if(clock_name()=="tsc")return;usleep(100000);}need(false,"select TSC");}
static void put(const std::string &name,const std::string &value){std::ofstream f("/sys/kernel/tracing/"+name);f<<value;f.close();need(!f.fail(),name.c_str());}
static bpf_object *load(const char *path,const char *root,const std::string &label,bool component){
 std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=1;
 auto *o=bpf_object__open_file(path,&opts);need(!libbpf_get_error(o),"open");bpf_program *p;
 bpf_object__for_each_program(p,o){if(root)bpf_program__set_autoload(p,!strcmp(root,bpf_program__name(p)));if(component&&bpf_program__autoload(p)){bpf_program__set_flags(p,BPF_F_EBPFOS_COMPONENT);bpf_program__set_expected_attach_type(p,BPF_TRACE_REPLACE);}}
 if(component){bpf_map *m;bpf_object__for_each_map(m,o)bpf_map__set_map_flags(m,bpf_map__map_flags(m)&~BPF_F_MMAPABLE);}
 need(!bpf_object__prepare(o),"prepare");if(component)usleep(500000);
 int rc=bpf_object__load(o);std::ofstream("/output/"+label+"-verifier.log")<<log.data();need(!rc,"load");
 FILE *f=fopen("/output/admission.csv","a");
 bpf_object__for_each_program(p,o)if(bpf_program__autoload(p)){bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&info,&size),"info");fprintf(f,"%s,%s,%u,%u,%u,%u\n",label.c_str(),bpf_program__name(p),info.id,info.xlated_prog_len/8,info.jited_prog_len,info.verified_insns);}
 fclose(f);return o;
}
int main(int argc,char **argv){
 bool native=argc>1&&!strcmp(argv[1],"native");cpu_set_t c;CPU_ZERO(&c);CPU_SET(0,&c);need(!sched_setaffinity(0,sizeof(c),&c),"CPU0");need(!prctl(PR_SET_NAME,"px2-outer"),"comm");clock_tsc();
 FILE *ad=fopen("/output/admission.csv","w");fputs("phase,program,id,slots,jit_bytes,verified\n",ad);fclose(ad);
 FILE *samples=fopen("/output/outer.csv","w"),*inner=fopen("/output/inner.csv","w"),*checks=fopen("/output/checks.csv","w");
 fputs("phase,index,task,start,range,value,begin,end\n",samples);fputs("phase,index,task,start,range,value,begin,end\n",inner);fputs("phase,clock_before,clock_after,seen,overflow,count_before,count_after,count_validation\n",checks);
 auto workload=[](){pid_t child=fork();need(child>=0,"fork");if(!child){execl("/bin/busybox","busybox","true",(char*)nullptr);_exit(3);}int status=0;need(waitpid(child,&status,0)==child&&!status,"BusyBox");};
 auto count=[](bpf_program *p){bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&info,&size),"run count");return info.run_cnt;};
 for(unsigned trial=0;trial<3;trial++)for(unsigned pos=0;pos<(native?1U:2U);pos++){
  unsigned version=native?0:(pos+trial)%2;
  std::string phase=(native?"native":version?"bare":"full")+std::to_string(trial);bool graph=argc<3||strcmp(argv[2],"kprobe");bpf_object *probe=nullptr;std::vector<bpf_link*> links;if(!graph)probe=load("/outer.o",nullptr,phase+"-probe",false);
  // The earlier kprobe attempt is retained as a diagnostic mode. The exact
  // historical image has no kprobe event interface; final runs use its
  // existing function-graph tracer around the actual source entry.
  bpf_program *p;if(probe)bpf_object__for_each_program(p,probe){auto *l=bpf_program__attach(p);need(!libbpf_get_error(l),"outer attach");links.push_back(l);}
  bpf_object *body=nullptr;bpf_link *entry=nullptr;
  if(!native){body=load(version?"/bare.o":"/actual.o",version?"bare":"rt_random_link",phase+"-body",true);p=bpf_object__find_program_by_name(body,version?"bare":"rt_random_link");entry=bpf_program__attach_trace(p);need(!libbpf_get_error(entry),"replacement attach");}
  if(graph){put("tracing_on","0");put("current_tracer","nop");put("set_graph_function","randomize_page");put("max_graph_depth","1");put("trace_clock","mono");put("options/funcgraph-duration","1");put("options/funcgraph-proc","1");put("options/funcgraph-tail","1");put("buffer_size_kb","1024");put("current_tracer","function_graph");put("trace","");put("tracing_on","1");}
  std::string before=clock_name();need(before=="tsc","TSC before");U64 counted_before=body?count(p):0;
  for(unsigned i=0;i<80;i++)workload();
  if(graph){put("tracing_on","0");std::ifstream trace("/sys/kernel/tracing/trace");std::ofstream("/output/"+phase+"-graph.txt")<<trace.rdbuf();put("current_tracer","nop");}
  U64 counted_after=body?count(p):0,validated=0;need(counted_before==counted_after,"accounting stayed disabled during timing");
  if(body){int stats=bpf_enable_stats(BPF_STATS_RUN_TIME);need(stats>=0,"validation accounting");workload();validated=count(p);close(stats);need(validated>counted_after,"actual compiled entry executed");}
  if(entry)bpf_link__destroy(entry);for(auto *l:links)bpf_link__destroy(l);
  struct Row{U64 task,start,range,value,begin,end;};struct Captured{U64 seen,missed;Row rows[128];};Captured capture={};unsigned key=0;if(probe){auto *map=bpf_object__find_map_by_name(probe,"capture");need(map&&!bpf_map_lookup_elem(bpf_map__fd(map),&key,&capture),"capture");}
  for(unsigned i=0;i<capture.seen&&i<128;i++){auto &r=capture.rows[i];fprintf(samples,"%s,%u,%llu,%llu,%llu,%llu,%llu,%llu\n",phase.c_str(),i,r.task,r.start,r.range,r.value,r.begin,r.end);}
  if(body&&!version){struct In{U64 task,start,range,value,begin,end,complete;};struct Ins{U64 seen;In rows[64];};Ins found={};int fd=-1;bpf_map *m;bpf_object__for_each_map(m,body)if(bpf_map__value_size(m)==sizeof(found))fd=bpf_map__fd(m);need(fd>=0&&!bpf_map_lookup_elem(fd,&key,&found),"inner capture");for(unsigned i=0;i<found.seen&&i<64;i++){auto &r=found.rows[i];need(r.complete==1,"inner complete");fprintf(inner,"%s,%u,%llu,%llu,%llu,%llu,%llu,%llu\n",phase.c_str(),i,r.task,r.start,r.range,r.value,r.begin,r.end);}}
  fprintf(checks,"%s,%s,%s,%llu,%llu,%llu,%llu,%llu\n",phase.c_str(),before.c_str(),clock_name().c_str(),capture.seen,capture.missed,counted_before,counted_after,validated);fflush(samples);fflush(inner);fflush(checks);need(clock_name()=="tsc","TSC after");
  bpf_object__close(body);bpf_object__close(probe);
 }
 fclose(samples);fclose(inner);fclose(checks);return 0;
}
