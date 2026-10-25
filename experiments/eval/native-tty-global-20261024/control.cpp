// Global native source-version fixture; publication uses the common runtime.
#define main rt_native_framework_main
#include "../../../runtime/link/host/native_link.cpp"
#undef main
#include <sys/stat.h>
#include <sys/resource.h>

static unsigned repeats=128;
static void phase(const std::string &label) {
 unlink("/output/start");pid_t children[2];
 for(unsigned group=0;group<2;++group){
  children[group]=fork();if(children[group]<0)throw std::runtime_error("fork worker");
  if(!children[group]){
   std::string suffix=group?"fixed":"old",output="/output/"+label+"-"+suffix+".csv",job="/output/"+label+"-"+suffix+"-job.csv",count=std::to_string(repeats);
   int fd=open(output.c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(121);close(fd);
   execl("/job","/job","job",job.c_str(),"/probe",suffix.c_str(),count.c_str(),nullptr);_exit(122);
  }
 }
 bool failed=false;
 for(auto child:children){int status;if(waitpid(child,&status,0)!=child||status)failed=true;}
 if(failed)throw std::runtime_error("TTY worker failed");
}
int main(int argc,char **argv){
 if(argc!=5)return 2;
 try{
  repeats=std::stoul(argv[3]);unsigned cycles=std::stoul(argv[4]);
  auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))throw std::runtime_error("native BTF unavailable");
  Policy policy(argv[1]);names(argv[2],policy,types);policy.request.atomic=0;
  std::ofstream log("/output/native-switches.csv");log<<"operation,from,to,result,state,wall_ns,kernel_ns,clock_control_ns\n";
  auto call=[&](unsigned operation,unsigned to,const std::string &label){
   policy.request.from=operation==1?policy.request.state:0;policy.request.to=to;
   timespec a{},b{};clock_gettime(CLOCK_MONOTONIC,&a);int rc=policy.call(operation);clock_gettime(CLOCK_MONOTONIC,&b);
   unsigned long long wall=(b.tv_sec-a.tv_sec)*1000000000ull+b.tv_nsec-a.tv_nsec;
   auto &q=policy.request;
   log<<label<<','<<q.from<<','<<q.to<<','<<rc<<','<<q.state<<','<<wall<<','<<(operation==1?q.end-q.begin:0)<<','<<(operation==1?q.clock_end-q.clock_begin:0)<<'\n';log.flush();
   if(rc)throw std::runtime_error(label+" refused: "+std::to_string(rc));
   if(operation==1&&q.state!=int(to))throw std::runtime_error("wrong native generation");
  };
  call(0,0,"prepare");phase("native");
  call(1,1,"before");phase("before");
  call(1,2,"fixed");phase("fixed");
  call(1,0,"restore");phase("restored");
  unsigned measured=repeats;
  for(unsigned cycle=0;cycle<cycles;++cycle){
   for(unsigned j=0;j<2;++j){
    bool linked=((cycle%2)==0)?j!=0:j==0;std::string label="c"+(cycle<10?std::string("0"):std::string())+std::to_string(cycle)+(linked?"-linked":"-native");
    call(1,linked?2:0,label+"-select");repeats=4;phase(label+"-warm");repeats=measured;phase(label);
   }
  }
  call(1,0,"final-restore");call(2,0,"close");btf__free(types);return 0;
 }catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
}
