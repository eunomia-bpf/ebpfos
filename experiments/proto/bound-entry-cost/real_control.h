// SPDX-License-Identifier: GPL-2.0-only
#include <sys/wait.h>
#include <array>
static std::string clock_name(){std::ifstream f("/sys/devices/system/clocksource/clocksource0/current_clocksource");std::string s;f>>s;return s;}
static void select_clock(const char *name){for(unsigned retry=0;retry<50;retry++){std::ofstream f("/sys/devices/system/clocksource/clocksource0/current_clocksource");f<<name<<'\n';f.close();if(clock_name()==name)return;usleep(100000);}std::ifstream available("/sys/devices/system/clocksource/clocksource0/available_clocksource");std::string line;getline(available,line);fprintf(stderr,"requested=%s current=%s available=%s\n",name,clock_name().c_str(),line.c_str());need(false,"select clock");}
static int words_map(bpf_object *o){bpf_map *m;bpf_object__for_each_map(m,o)if(bpf_map__value_size(m)==8+8192*24)return bpf_map__fd(m);need(false,"word map");return -1;}
static void reset_words(bpf_object *o){if(!o)return;std::vector<char> zero(8+8192*24);unsigned key=0;need(!bpf_map_update_elem(words_map(o),&key,zero.data(),BPF_ANY),"word reset");}
static void real_entry(bool compiled,const char *clock,unsigned observer,bpf_object *word_object,FILE *source,FILE *words){
 std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=1;
 auto *o=bpf_object__open_file("/actual.o",&opts);need(!libbpf_get_error(o),"real open");bpf_program *p;std::vector<bpf_program*> programs;
 bpf_object__for_each_program(p,o){std::string n=bpf_program__name(p);bool enabled=compiled?n=="rt_random_link":n=="rt_random_link_before"||n=="rt_random_link_observe";bpf_program__set_autoload(p,enabled);if(enabled){programs.push_back(p);if(compiled){bpf_program__set_flags(p,BPF_F_EBPFOS_COMPONENT);bpf_program__set_expected_attach_type(p,BPF_TRACE_REPLACE);}}}
 if(compiled){bpf_map *m;bpf_object__for_each_map(m,o)bpf_map__set_map_flags(m,bpf_map__map_flags(m)&~BPF_F_MMAPABLE);}
 need(!bpf_object__prepare(o),"real prepare");usleep(500000);int rc=bpf_object__load(o);std::ofstream("/output/real-verifier-"+std::string(clock)+"-"+std::to_string(observer)+".log")<<log.data();need(!rc,"real load");
 std::vector<bpf_link*> links;for(auto *program:programs){auto *link=bpf_program__attach_trace(program);need(!libbpf_get_error(link),"real attach");links.push_back(link);}
 reset_words(word_object);
 for(unsigned i=0;i<80;i++){pid_t child=fork();need(child>=0,"fork");if(!child){execl("/bin/busybox","busybox","true",(char*)nullptr);_exit(3);}int status=0;need(waitpid(child,&status,0)==child&&!status,"native workload");}
 for(auto *link:links)bpf_link__destroy(link);
 struct Sample{U64 task,start,range,result,begin,end,complete;};struct Samples{U64 seen;Sample records[64];};Samples captured={};unsigned key=0;int map=-1;bpf_map *m;
 bpf_object__for_each_map(m,o)if(bpf_map__value_size(m)==sizeof(captured))map=bpf_map__fd(m);
 need(map>=0&&!bpf_map_lookup_elem(map,&key,&captured)&&captured.seen>=64,"real samples");
 for(unsigned i=0;i<64;i++){auto &s=captured.records[i];need(s.complete==1,"complete sample");fprintf(source,"%s,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu\n",clock,compiled,observer,i,s.task,s.start,s.range,s.result,s.begin,s.end);}
 if(word_object){struct Words{U64 seen;std::array<std::array<U64,3>,8192> records;};Words capture={};need(!bpf_map_lookup_elem(words_map(word_object),&key,&capture)&&capture.seen<=8192,"word samples");for(unsigned i=0;i<capture.seen;i++)fprintf(words,"%s,%u,%u,%u,%llu,%llu,%llu\n",clock,compiled,observer,i,capture.records[i][0],capture.records[i][1],capture.records[i][2]);}
 bpf_object__close(o);
}
