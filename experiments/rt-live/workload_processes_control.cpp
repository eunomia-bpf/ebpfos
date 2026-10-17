// SPDX-License-Identifier: GPL-2.0-only
// Actual Linux processes demonstrate why leader exit is not descendant drain.
#include "workload_processes.h"
#include <cstdio>
#include <fstream>
#include <string>
#include <sys/syscall.h>

static bool blocked_reader(pid_t pid)
{
 std::string base="/proc/"+std::to_string(pid);
 for(unsigned i=0;i<5000;++i){
  std::ifstream stat(base+"/stat"),call(base+"/syscall");std::string line;
  std::getline(stat,line);auto end=line.rfind(')');long number=-1;
  if(end!=std::string::npos && line.size()>end+2 && line[end+2]=='S' &&
     (call>>number) && number==SYS_read)return true;
  usleep(1000);
 }
 return false; // A missing witness fails the test, never establishes drain.
}

static int scenario(unsigned iteration,bool cancel,std::ofstream &journal)
{
 int ready[2],gate[2];if(pipe(ready)||pipe(gate))return 1;
 pid_t leader=fork();if(leader<0)return 1;
 if(!leader){
  close(ready[0]);close(gate[1]);if(setpgid(0,0))_exit(2);
  pid_t child=fork();if(child<0)_exit(3);
  if(!child){
   signal(SIGTERM,SIG_IGN);pid_t me=getpid();
   if(write(ready[1],&me,sizeof(me))!=sizeof(me))_exit(4);
   close(ready[1]);char token=0;ssize_t got;
   do{got=read(gate[0],&token,1);}while(got<0&&errno==EINTR);
   close(gate[0]);_exit(got==1&&token=='x'?0:5);
  }
  _exit(0);
 }
 setpgid(leader,leader);close(ready[1]);close(gate[0]);
 pid_t child=-1;ssize_t got;
 do{got=read(ready[0],&child,sizeof(child));}while(got<0&&errno==EINTR);
 close(ready[0]);int status=-1;pid_t waited;
 do{waited=waitpid(leader,&status,0);}while(waited<0&&errno==EINTR);
 bool leader_ok=waited==leader&&WIFEXITED(status)&&!WEXITSTATUS(status);
 int signalled=cancel?kill(-leader,SIGTERM):0;
 bool live=got==sizeof(child)&&child>0&&blocked_reader(child);
 // The legacy controller could release programs at this exact boundary.
 bool legacy_release=leader_ok;
 bool failed=!leader_ok||!live||signalled;
 if(!cancel&&!failed){char token='x';failed=write(gate[1],&token,1)!=1;}
 unsigned events=0;int child_status=-1;
 auto record=[&](const char *event,pid_t pid,int raw,int error){
  journal<<iteration<<','<<cancel<<','<<event<<','<<pid<<','<<raw<<','<<error<<'\n';journal.flush();++events;
  if(std::string(event)=="descendant-reaped"&&pid==child)child_status=raw;
 };
 auto drained=rt_workload_drain(leader,cancel||failed,record);
 close(gate[1]);
 bool gone=access(("/proc/"+std::to_string(child)).c_str(),F_OK)<0&&errno==ENOENT;
 bool termination=cancel?(WIFSIGNALED(child_status)&&WTERMSIG(child_status)==SIGKILL):
  (WIFEXITED(child_status)&&!WEXITSTATUS(child_status));
 bool passed=!failed&&legacy_release&&live&&drained.complete&&drained.reaped==1&&
  drained.failed==unsigned(cancel)&&gone&&termination;
 printf("%u,%s,%d,%d,%d,%u,%u,%d,%d,%u,%d\n",iteration,cancel?"cancel":"normal",
  legacy_release,live,drained.complete,drained.reaped,drained.failed,child_status,gone,events,passed);
 return !passed;
}

int main()
{
 if(rt_workload_subreaper())return 2;
 std::ofstream journal("/output/drain-control-journal.csv");
 journal<<"iteration,cancel,event,pid,wait_status,error\n";
 puts("iteration,mode,legacy_would_release,live_reading_descendant,drain_complete,reaped,failed_descendants,wait_status,child_gone,journal_events,passed");
 for(unsigned i=0;i<8;++i)
  for(bool cancel:{false,true})if(scenario(i,cancel,journal))return 1;
 return 0;
}
