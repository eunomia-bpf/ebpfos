// A bounded selector among two supplied upstream versions, not patch synthesis.
#define main rt_native_framework_main
#include "../../../runtime/link/host/native_link.cpp"
#undef main
#include "probe.h"
static unsigned repeats=16,cases=64;
static void phase(const std::string &label){pid_t children[2];for(unsigned i=0;i<2;++i){children[i]=fork();if(children[i]<0)throw std::runtime_error("fork worker");if(!children[i]){std::string group=i?"fixed":"old",output="/output/"+label+"-"+group+".csv",job="/output/"+label+"-"+group+"-job.csv",n=std::to_string(repeats),c=std::to_string(cases);int fd=open(output.c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(121);close(fd);execl("/job","/job","job",job.c_str(),"/probe",group.c_str(),n.c_str(),c.c_str(),nullptr);_exit(122);}}
 bool failed=false;for(auto child:children){int status;if(waitpid(child,&status,0)!=child||status)failed=true;}if(failed)throw std::runtime_error("guarded read worker");}
int main(int argc,char **argv){if(argc!=6)return 2;try{
 repeats=std::stoul(argv[3]);cases=std::stoul(argv[4]);unsigned cycles=std::stoul(argv[5]);auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))throw std::runtime_error("native BTF");Policy policy(argv[1]);names(argv[2],policy,types);policy.request.atomic=0;
 std::ofstream switches("/output/native-switches.csv");switches<<"operation,from,to,result,state,wall_ns,kernel_ns\n";
 auto call=[&](unsigned operation,unsigned to,const std::string &label){auto &q=policy.request;q.from=operation==1?q.state:0;q.to=to;auto t=stamp();int rc=policy.call(operation);auto wall=stamp()-t;switches<<label<<','<<q.from<<','<<q.to<<','<<rc<<','<<q.state<<','<<wall<<','<<(operation==1?q.end-q.begin:0)<<'\n';switches.flush();if(rc)throw std::runtime_error(label+" refused "+std::to_string(rc));};
 call(0,0,"prepare");phase("native");call(1,1,"before");phase("before");call(1,2,"fixed");phase("fixed");call(1,0,"restore");phase("restored");
 std::ofstream samples("/output/choice-cases.csv");samples<<"phase,case,valid,oracle_returned,oracle_zeroed,returned,zeroed,mismatch,wall_ns\n";std::ofstream decision("/output/choice.csv");decision<<"pilot_cases,before_errors,fixed_errors,winner,trial_and_selection_ns,code_candidates_generated,oracle_query_ns\n";
 auto pilot=corpus(16,0x574b50494c4f54ULL),future=corpus(64,0x574b465554555245ULL,pilot);std::vector<ZeroGuard::Result> oracle_pilot,oracle_future;ZeroGuard guard;auto oracle_start=stamp();for(auto x:pilot)oracle_pilot.push_back(guard.read(x));for(auto x:future)oracle_future.push_back(guard.read(x));auto oracle_ns=stamp()-oracle_start;
 auto observe=[&](const std::string &label,const std::vector<unsigned>&values,const std::vector<ZeroGuard::Result>&oracle){unsigned bad=0;for(unsigned i=0;i<values.size();++i){auto x=guard.read(values[i]);bool mismatch=x.result!=oracle[i].result||x.zeroed!=oracle[i].zeroed;bad+=mismatch;samples<<label<<','<<i<<','<<values[i]<<','<<oracle[i].result<<','<<oracle[i].zeroed<<','<<x.result<<','<<x.zeroed<<','<<mismatch<<','<<x.wall<<'\n';}samples.flush();return bad;};
 auto trial_start=stamp();call(1,1,"pilot-before");unsigned before=observe("pilot-before",pilot,oracle_pilot);call(1,2,"pilot-fixed");unsigned fixed=observe("pilot-fixed",pilot,oracle_pilot);unsigned winner=fixed<before?2:1;call(1,winner,"selected");decision<<pilot.size()<<','<<before<<','<<fixed<<','<<winner<<','<<stamp()-trial_start<<",0,"<<oracle_ns<<'\n';decision.flush();
 call(1,1,"holdout-before");observe("holdout-before",future,oracle_future);call(1,winner,"holdout-selected");observe("holdout-selected",future,oracle_future);call(1,0,"choice-restore");
 auto measured=repeats;for(unsigned cycle=0;cycle<cycles;++cycle)for(unsigned j=0;j<2;++j){bool linked=cycle%2?j==0:j!=0;std::string label="c"+(cycle<10?std::string("0"):std::string())+std::to_string(cycle)+(linked?"-linked":"-native");call(1,linked?2:0,label+"-select");repeats=1;phase(label+"-warm");repeats=measured;phase(label);}
 call(1,0,"final-restore");call(2,0,"close");btf__free(types);return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
