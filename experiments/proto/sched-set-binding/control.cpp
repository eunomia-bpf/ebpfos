// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <sys/ioctl.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include <thread>
#include <atomic>
#include "abi.h"
static void need(bool b,const char *s){if(!b){perror(s);exit(2);}}
static std::string clock_name(){std::ifstream f("/sys/devices/system/clocksource/clocksource0/current_clocksource");std::string s;f>>s;return s;}
struct member {unsigned id;std::string name;};
static status observe(int fd){status s={};need(!ioctl(fd,SET_STATUS,&s),"status");return s;}
int main(int argc,char **argv){need(argc==2,"arm");bool compiled=!strcmp(argv[1],"compiled");cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(0,&cpu);need(!sched_setaffinity(0,sizeof(cpu),&cpu),"CPU0");need(clock_name()=="tsc","TSC before");int fd=open("/dev/px2-sched-set",O_RDWR);need(fd>=0,"device");
 std::ifstream input("/selection.txt");std::vector<member> members;member m;while(input>>m.id>>m.name)members.push_back(m);need(members.size()==63,"complete safe scalar set");FILE *samples=fopen("/output/samples.csv","w"),*checks=fopen("/output/checks.csv","w"),*pubs=fopen("/output/publications.csv","w"),*admissions=fopen("/output/admission.csv","w"),*bindings=fopen("/output/bindings.csv","w");fputs("phase,id,function,cohort,direct_native,repetitions,trial,tsc_ticks,result\n",samples);fputs("check,pass\n",checks);fputs("phase,fd,epoch,parked,boundary_ticks,patch_ticks\n",pubs);fputs("generation,result,slots,verified,jit_bytes,functions\n",admissions);fputs("generation,id,function,index,jit_bytes\n",bindings);
 auto check=[&](const char *name,bool b){fprintf(checks,"%s,%u\n",name,b);fflush(checks);need(b,name);};
 const U64 inputs[4][4]={{0,0,0,0},{1,256,512,1},{31,512,768,7},{63,1023,1024,2147483647}};
 auto run=[&](unsigned slot,unsigned cohort,unsigned direct,unsigned reps,U64 *ticks=nullptr){sample s={};s.slot=slot;s.repetitions=reps;s.direct_native=direct;memcpy(s.args,inputs[cohort],sizeof(s.args));need(!ioctl(fd,SET_RUN,&s),"measure");if(ticks)*ticks=s.ticks;return s.result;};
 auto measure=[&](unsigned phase){for(unsigned i=0;i<63;i++)for(unsigned c=0;c<4;c++){U64 expected=run(i,c,1,1);for(unsigned mode:{0U,1U})for(unsigned warm=0;warm<4;warm++)check("warm result",run(i,c,mode,4096)==expected*4096);for(unsigned reps:{1U,1024U})for(unsigned trial=0;trial<(reps==1?127U:31U);trial++)for(unsigned pos=0;pos<2;pos++){unsigned mode=(trial+pos)%2;U64 ticks=0,value=run(i,c,mode,reps,&ticks);check("timed result",value==expected*reps);fprintf(samples,"%u,%u,%s,%u,%u,%u,%u,%llu,%llu\n",phase,members[i].id,members[i].name.c_str(),c,mode,reps,trial,ticks,value);}fflush(samples);}};
 bpf_object *objects[2]={};publication prepared[2]={};
 if(compiled)for(unsigned gen=1;gen<=2;gen++){
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;auto *o=bpf_object__open_file(("/set"+std::to_string(gen)+".o").c_str(),&opts);need(!libbpf_get_error(o),"open linked set");int error=bpf_object__load(o);std::ofstream("/output/set"+std::to_string(gen)+"-verifier.log")<<log.data();check("complete linked scalar set admits",error==0);objects[gen-1]=o;auto &p=prepared[gen-1];p.fd=bpf_program__fd(bpf_object__find_program_by_name(o,"set_root"));bpf_prog_info count={};unsigned size=sizeof(count);need(!bpf_obj_get_info_by_fd(p.fd,&count,&size),"counts");check("all 65 callable/root BTF records retained",count.btf_id&&count.nr_func_info==65);std::vector<bpf_func_info> funcs(count.nr_func_info);std::vector<unsigned> lengths(count.nr_jited_func_lens);std::vector<char> code(count.jited_prog_len);bpf_prog_info info={};info.nr_func_info=funcs.size();info.func_info=(U64)funcs.data();info.func_info_rec_size=sizeof(bpf_func_info);info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(U64)lengths.data();info.jited_prog_len=code.size();info.jited_prog_insns=(U64)code.data();size=sizeof(info);need(!bpf_obj_get_info_by_fd(p.fd,&info,&size),"function info");
  for(unsigned i=0;i<funcs.size();i++){auto *t=btf__type_by_id(bpf_object__btf(o),funcs[i].type_id);std::string name=btf__name_by_offset(bpf_object__btf(o),t->name_off);for(unsigned n=0;n<64;n++)if(name==(n==63?"set_generation":"sched_body_"+std::to_string(members[n].id))){p.indexes[n]=i;fprintf(bindings,"%u,%u,%s,%u,%u\n",gen,n==63?0:members[n].id,name.c_str(),i,lengths[i]);}}
  for(auto index:p.indexes)need(index>0,"all callable exports present");fprintf(admissions,"%u,0,%u,%u,%u,%u\n",gen,count.xlated_prog_len/8,count.verified_insns,count.jited_prog_len,count.nr_func_info);std::ofstream dump("/output/set"+std::to_string(gen)+"-jit.bin",std::ios::binary);dump.write(code.data(),code.size());publication bad=p;bad.indexes[63]=0;auto before=observe(fd);check("last-slot context root refused before publication",ioctl(fd,SET_BIND,&bad)==-1&&errno==EINVAL);check("refusal changes no group epoch",observe(fd).epoch==before.epoch);
 }
 measure(0);
 for(unsigned phase=1;phase<=2;phase++){
  check("start all four callers",!ioctl(fd,SET_START,0));usleep(20000);check("hold one old enclosing call",!ioctl(fd,SET_HOLD,0));bool held=false;for(unsigned i=0;i<10000;i++){if(observe(fd).held){held=true;break;}usleep(1000);}check("old enclosing call reached hold",held);publication p=compiled?prepared[phase-1]:publication{};if(!compiled)p.fd=-1;std::atomic<bool> done(false);int error=-1;std::thread publisher([&](){error=ioctl(fd,SET_BIND,&p);done.store(true);});bool waiting=false;for(unsigned i=0;i<10000;i++){auto s=observe(fd);if(s.ready&&s.parked==3){waiting=true;break;}if(done.load())break;usleep(1000);}check("three callers park while fourth remains held",waiting);check("publisher cannot pass held enclosing call",!done.load());check("release old enclosing call",!ioctl(fd,SET_RELEASE,0));publisher.join();check("one complete publication succeeds",error==0&&p.parked==4);fprintf(pubs,"%u,%d,%llu,%llu,%llu,%llu\n",phase,p.fd,p.epoch,p.parked,p.boundary_ticks,p.patch_ticks);fflush(pubs);usleep(20000);check("stop all callers after group runs",!ioctl(fd,SET_STOP,0));auto s=observe(fd);check("all scalar results and generation boundaries agree",s.bad==0&&s.mixed==0&&s.late==0&&s.calls>0);measure(phase);
  if(compiled){bpf_object__close(objects[phase-1]);objects[phase-1]=nullptr;}
 }
 publication restore={};restore.fd=-1;check("restore complete native group",!ioctl(fd,SET_BIND,&restore));auto s=observe(fd);std::ofstream meta("/output/status.csv");meta<<"epoch,calls,bad,mixed,late,tsc_khz\n"<<s.epoch<<','<<s.calls<<','<<s.bad<<','<<s.mixed<<','<<s.late<<','<<s.tsc_khz<<'\n';check("TSC remains selected",clock_name()=="tsc");fclose(samples);fclose(checks);fclose(pubs);fclose(admissions);fclose(bindings);close(fd);return 0;}
