// SPDX-License-Identifier: GPL-2.0-only
// Matched natural application baselines; no runtime or kernel transformation.
#define RT_TASK_SLEEPING_NO_MAIN
#include "task_sleeping_demo.cpp"
#include <sched.h>
#include <sys/stat.h>
#include <sys/vfs.h>
#include <iomanip>

struct AppShared { std::atomic<unsigned> ready[2]{{0},{0}},done[2]{{0},{0}},go{0},failed{0}; };
static uint64_t monotonic_ns() { timespec t{}; if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(70);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec; }
static int execute(const std::string &script,const std::string &output) {
 pid_t p=fork();if(!p){int fd=open(output.c_str(),O_CREAT|O_WRONLY|O_TRUNC,0600);if(fd<0||dup2(fd,1)<0||dup2(fd,2)<0)_exit(71);::close(fd);execl("/bin/busybox","busybox","sh","-c",script.c_str(),nullptr);_exit(72);}
 int status=0;if(p<0||waitpid(p,&status,0)!=p)return -1;return WIFEXITED(status)?WEXITSTATUS(status):128+WTERMSIG(status);
}
static std::string job_script(unsigned kind,const std::string &directory) {
 std::string prefix="set -e; d='"+directory+"'; ";
 if(kind==0)return prefix+"cp /input.dat \"$d/a\"; cp \"$d/a\" \"$d/b\"; cmp \"$d/a\" \"$d/b\"; tar -cf \"$d/archive.tar\" -C \"$d\" a b; mkdir \"$d/unpack\"; tar -xf \"$d/archive.tar\" -C \"$d/unpack\"; cmp /input.dat \"$d/unpack/a\"; cmp /input.dat \"$d/unpack/b\"; test \"$(find \"$d/unpack\" -type f | wc -l)\" -eq 2; echo file-ok";
 if(kind==1)return prefix+"cat /input.dat | sort -nr | sort -n | cmp - /input.dat; echo pipe-ok";
 return prefix+"i=0; while [ \"$i\" -lt 100 ]; do /bin/busybox true; i=$((i+1)); done; echo exec-ok";
}
static int worker(unsigned group,bool compiled,bool reverse,AppShared *shared,rt_task_component_views &component) {
 if(setpgid(0,0))return 24;
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(group,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 20;
 Loaded manager=compiled?load("/task-manager.o",nullptr,nullptr,"/output/manager-g"+std::to_string(group)):Loaded{};if(compiled&&manager.rc)return 21;
 std::ofstream jobs("/output/jobs-g"+std::to_string(group)+".csv"),selection("/output/selection-g"+std::to_string(group)+".csv");
 jobs<<"group,pid,phase,copy,kind,repeat,begin_ns,end_ns,elapsed_ns,result,output_equal\n";selection<<"group,pid,phase,copy,begin_ns,end_ns,elapsed_ns,result\n";
 const char *labels[]={"file","pipe","exec"};int errors=0;shared->ready[group].store(1);
 for(unsigned phase=0;phase<5;++phase){while(shared->go.load()<phase+1)usleep(100);
  int copy=phase%2?int((phase-1)/2):-1;if(reverse&&copy>=0)copy=1-copy;
  uint64_t begin=monotonic_ns();int rc=compiled?rt_task_view_select(manager.object,copy<0?-1:component.views.at(copy)):0;uint64_t end=monotonic_ns();errors+=rc!=0;
  selection<<group<<','<<getpid()<<','<<phase<<','<<copy<<','<<begin<<','<<end<<','<<end-begin<<','<<rc<<'\n';selection.flush();
  for(unsigned k=0;k<3;++k)for(unsigned repeat=0;repeat<3;++repeat){unsigned kind=(k+group)%3;
   std::string stem="g"+std::to_string(group)+"-p"+std::to_string(phase)+"-k"+std::to_string(kind)+"-r"+std::to_string(repeat),directory="/tmp/"+stem,output="/output/"+stem+".log";
   if(mkdir(directory.c_str(),0700))return 22;
   begin=monotonic_ns();rc=execute(job_script(kind,directory),output);end=monotonic_ns();bool equal=contents(output)==std::string(labels[kind])+"-ok\n";
   jobs<<group<<','<<getpid()<<','<<phase<<','<<copy<<','<<labels[kind]<<','<<repeat<<','<<begin<<','<<end<<','<<end-begin<<','<<rc<<','<<equal<<'\n';jobs.flush();errors+=rc!=0||!equal;
   if(execute("rm -rf '"+directory+"'","/output/cleanup-"+stem+".log"))return 23;
  }
  shared->done[group].store(phase+1);
 }
 int rc=compiled?rt_task_view_select(manager.object,-1):0;errors+=rc!=0;close(manager);return errors;
}
int main(int argc,char **argv) {
 if(argc!=3)return 2;bool compiled=strcmp(argv[1],"native")!=0,counted=!strcmp(argv[1],"counted"),reverse=!strcmp(argv[2],"reverse");int errors=0;
 int made=mkdir("/tmp",0700);if(made&&errno!=EEXIST)return 25;struct statfs fs{};if(statfs("/tmp",&fs))return 26;
 std::ofstream("/output/setup.csv")<<"tmp_created,filesystem_magic\n"<<(made==0)<<','<<fs.f_type<<'\n';
 std::ofstream input("/input.dat");for(unsigned i=1;i<=32768;++i)input<<i<<'\n';input.close();
 Loaded manager{};rt_task_component_views component;
 if(compiled){manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;int rc=component.open(manager,"/task-components.json",counted,true,0,LoadContext::syscall);if(rc){std::ofstream("/output/open-error")<<rc;return 4;}}
 auto *shared=new(mmap(nullptr,sizeof(AppShared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0))AppShared{};pid_t children[2];
 for(unsigned g=0;g<2;++g){children[g]=fork();if(!children[g]){int result=worker(g,compiled,reverse,shared,component);if(result)shared->failed.store(result);_exit(result?10:0);}if(children[g]<0)return 5;}
 auto await=[&](auto predicate){for(unsigned n=0;!predicate();++n){if(shared->failed.load()||n==3000000)return false;usleep(100);}return true;};
 if(!await([&]{return shared->ready[0].load()&&shared->ready[1].load();}))return 6;
 for(unsigned phase=0;phase<5;++phase){shared->go.store(phase+1);if(!await([&]{return shared->done[0].load()>phase&&shared->done[1].load()>phase;}))return 7;}
 for(pid_t child:children){int status=0;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))++errors;}
 std::ofstream observed("/output/observed.csv");observed<<"pid,slot,calls\n";
 if(component.counts>=0){struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(component.counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long value=0;if(!bpf_map_lookup_elem(component.counts,&key,&value))observed<<key.pid<<','<<key.slot<<','<<value<<'\n';}}
 for(unsigned v=0;v<2;++v)component.detach(v);component.close_producers();std::ofstream released("/output/released.csv");released<<"version,function,program_id,live\n";
 for(auto &p:component.programs){int live=-1;for(unsigned n=0;n<5000;++n){live=component.alive(p);if(!live)break;usleep(1000);}released<<p.version<<','<<p.function<<','<<p.id<<','<<live<<'\n';errors+=live!=0;}
 close(manager);std::ofstream("/output/summary.csv")<<"errors,groups,phases,jobs,compiled,counted,reverse,loaded_graphs,clock\n"<<errors<<",2,5,90,"<<compiled<<','<<counted<<','<<reverse<<','<<component.programs.size()<<",CLOCK_MONOTONIC\n";return errors?1:0;
}
