#include "probe.h"
int main(int argc,char **argv){
 if(argc!=4)return 2;
 try{
  if(setpgid(0,0))throw std::runtime_error("process group");unsigned cpu=!strcmp(argv[1],"old")?1:2;cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))throw std::runtime_error("pin worker");unsigned repeats=strtoul(argv[2],nullptr,10),count=strtoul(argv[3],nullptr,10);auto values=corpus(count,0x574b5a45524fULL);ZeroGuard guard;
  printf("group,pid,pgrp,cpu,case,valid,repeats,returned,zeroed,mismatches,unexpected_errors,wall_ns\n");
  for(unsigned i=0;i<values.size();++i){unsigned bad=0,errors=0;ZeroGuard::Result value{};uint64_t wall=0;for(unsigned j=0;j<repeats;++j){value=guard.read(values[i]);wall+=value.wall;bad+=value.result!=long(values[i])||value.zeroed!=values[i];errors+=value.result<0&&value.result!=-EFAULT;}
   printf("%s,%d,%d,%d,%u,%u,%u,%ld,%u,%u,%u,%llu\n",argv[1],getpid(),getpgrp(),sched_getcpu(),i,values[i],repeats,value.result,value.zeroed,bad,errors,(unsigned long long)wall);
   if(errors)throw std::runtime_error("unexpected read error");
  }return 0;
 }catch(const std::exception&e){fprintf(stderr,"%s\n",e.what());return 1;}
}
