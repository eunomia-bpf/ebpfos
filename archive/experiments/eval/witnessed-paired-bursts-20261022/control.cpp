// SPDX-License-Identifier: GPL-2.0-only
#define main wk_archived_paired_main
#include "paired-control.cpp"
#undef main
#include <atomic>
#include <cerrno>
#include <linux/futex.h>
#include <new>
#include <sstream>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <linux/perf_event.h>
#include <sys/ioctl.h>

constexpr unsigned maxBurst=64,maxWorkers=16,guestCPUs=8;
struct alignas(64) worker_state {
 std::atomic<unsigned> generation{0},done{0};
 unsigned variant=0,count=0,seed=0,replays=16;bool stop=false;
 unsigned long long elapsed=0,cpu_ns=0;int cpu=-1;unsigned warm_checks=0;
 std::array<request,maxBurst> output{};
};
static int cpu_fd=-1;
static int open_cpu_counter(){perf_event_attr attr={};attr.type=PERF_TYPE_SOFTWARE;attr.size=sizeof(attr);attr.config=PERF_COUNT_SW_TASK_CLOCK;int fd=syscall(SYS_perf_event_open,&attr,0,-1,-1,0);if(fd<0)fail("task-clock event");return fd;}
static unsigned long long process_cpu(){unsigned long long value=0;if(read(cpu_fd,&value,sizeof(value))!=sizeof(value))fail("task-clock read");return value;}
static void wait_change(std::atomic<unsigned> &word,unsigned previous){
 while(word.load(std::memory_order_acquire)==previous)
  if(syscall(SYS_futex,&word,FUTEX_WAIT,previous,nullptr,nullptr,0)<0&&errno!=EINTR&&errno!=EAGAIN)fail("futex wait");
}
static void wake(std::atomic<unsigned> &word){if(syscall(SYS_futex,&word,FUTEX_WAKE,1,nullptr,nullptr,0)<0)fail("futex wake");}

int main(int argc,char **argv){
 if(argc!=4)return 2;unsigned copy=std::stoul(argv[1]);std::string label=argv[2],clock=argv[3];if((copy!=1&&copy!=2)||(clock!="tsc"&&clock!="hpet"))return 2;
 if(sysconf(_SC_NPROCESSORS_ONLN)!=guestCPUs)fail("eight guest CPUs required");
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))fail("parent affinity");
 bool available=false;unsigned polls=0;std::string sources;
 for(;polls<300;++polls){std::ifstream in("/sys/devices/system/clocksource/clocksource0/available_clocksource");std::getline(in,sources);std::istringstream words(sources);std::string word;while(words>>word)available=available||word==clock;if(available)break;usleep(100000);}
 std::ofstream("/output/"+label+"-clock-selection.csv")<<"requested,available,polls,selectable\n"<<clock<<','<<sources<<','<<polls<<','<<available<<'\n';
 if(!available)return 4;
 {std::ofstream out("/sys/devices/system/clocksource/clocksource0/current_clocksource");out<<clock;if(!out)fail("clocksource selection");}usleep(2000000);
 auto clocksource=[](){std::string value;std::ifstream in("/sys/devices/system/clocksource/clocksource0/current_clocksource");in>>value;return value;};if(clocksource()!=clock)fail("clocksource");
 cpu_fd=open_cpu_counter();auto sleep_cpu=process_cpu(),sleep_wall=wk_native_clock();usleep(20000);sleep_wall=wk_native_clock()-sleep_wall;sleep_cpu=process_cpu()-sleep_cpu;auto busy_cpu=process_cpu(),busy_wall=wk_native_clock();volatile unsigned long long busy_hash=7;for(unsigned i=0;i<100000;++i)busy_hash=busy_hash*1664525+1013904223;busy_wall=wk_native_clock()-busy_wall;busy_cpu=process_cpu()-busy_cpu;close(cpu_fd);cpu_fd=-1;std::ofstream("/output/"+label+"-cpu-clock.csv")<<"counter,unit,sampling,sleep_wall_ns,sleep_cpu_ns,busy_wall_ns,busy_cpu_ns,busy_hash\nPERF_COUNT_SW_TASK_CLOCK,ns,0,"<<sleep_wall<<','<<sleep_cpu<<','<<busy_wall<<','<<busy_cpu<<','<<busy_hash<<'\n';
 const std::array<std::string,4> variants={"native","compiled-a","compiled-b","compiled-c"};
 std::array<std::array<std::string,4>,maxWorkers> names;std::array<std::array<arm,4>,maxWorkers> arms{};std::string object="/"+label+".o";
 for(unsigned worker=0;worker<maxWorkers;++worker)for(unsigned variant=0;variant<4;++variant){names[worker][variant]=label+'-'+variants[variant]+"-w"+std::to_string(worker);arms[worker][variant].name=names[worker][variant].c_str();arms[worker][variant].path=variant?object.c_str():nullptr;}
 std::ofstream admissions("/output/"+label+"-admission.csv");admissions<<"arm,status,result,entry_slots,translated_slots,jit_bytes,program_type\n";std::ofstream functions("/output/"+label+"-functions.csv");functions<<"arm,index,function,address,jit_bytes\n";bool admitted=true;
 for(unsigned index=0;index<maxWorkers*3;++index){unsigned selected=copy==1?index:maxWorkers*3-1-index;auto &a=arms[selected/3][selected%3+1];static char log[4<<20];log[0]=0;bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=4;a.object=bpf_object__open_file(a.path,&options);int rc=libbpf_get_error(a.object);bpf_program *p=nullptr;unsigned slots=0;bpf_prog_info info={};unsigned bytes=sizeof(info);if(!rc){p=bpf_object__find_program_by_name(a.object,"wk_cost_0");if(!p)fail("entry");slots=bpf_program__insn_cnt(p);rc=bpf_object__load(a.object);}std::ofstream("/output/"+std::string(a.name)+"-verifier.log")<<log;if(!rc){a.fd=bpf_program__fd(p);if(bpf_prog_get_info_by_fd(a.fd,&info,&bytes))fail("program info");jit(a,functions);}admissions<<a.name<<','<<(rc?"load_failure":"admitted")<<','<<rc<<','<<slots<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.type<<'\n';admitted=admitted&&!rc;}
 admissions.flush();functions.flush();if(!admitted)return 3;
 auto invoke=[&](unsigned worker,unsigned variant,request &r){if(!variant){if(wk_scalar_native_invoke(0,&r))fail("native request");}else{bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=&r;options.ctx_size_in=sizeof(r);if(bpf_prog_test_run_opts(arms[worker][variant].fd,&options)||options.retval)fail("compiled request");}};
 const std::array<unsigned,4> counts={0,1,1024,16384};std::ofstream checks("/output/"+label+"-checks.csv");checks<<"arm,count,seed,result,expected\n";
 for(unsigned count:counts)for(unsigned i=0;i<16;++i){unsigned seed=i<8?i:~(i-8);request oracle={count,seed,0,0};invoke(0,0,oracle);for(unsigned worker=0;worker<maxWorkers;++worker)for(unsigned variant=0;variant<4;++variant){request r={count,seed,0,0};invoke(worker,variant,r);checks<<arms[worker][variant].name<<','<<count<<','<<seed<<','<<r.result<<','<<oracle.result<<'\n';if(r.result!=oracle.result)fail("boundary differs");}}
 checks.flush();
 void *memory=mmap(nullptr,sizeof(worker_state)*maxWorkers,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(memory==MAP_FAILED)fail("worker state");auto *states=new(memory)worker_state[maxWorkers];static_assert(std::atomic<unsigned>::is_always_lock_free,"process-shared futex words must be lock-free");std::array<pid_t,maxWorkers> pids{};
 for(unsigned index=0;index<maxWorkers;++index){unsigned worker=copy==1?index:maxWorkers-1-index;pids[worker]=fork();if(pids[worker]<0)fail("fork worker");if(!pids[worker]){
   CPU_ZERO(&affinity);CPU_SET(worker%guestCPUs,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))fail("worker affinity");auto &s=states[worker];unsigned seen=0;cpu_fd=open_cpu_counter();
   for(unsigned variant=0;variant<4;++variant)for(unsigned repeat=0;repeat<8;++repeat){request oracle={16,repeat,0,0},r=oracle;invoke(worker,0,oracle);invoke(worker,variant,r);if(r.result!=oracle.result)fail("worker warmup differs");++s.warm_checks;}
   for(;;){wait_change(s.generation,seen);seen=s.generation.load(std::memory_order_acquire);if(s.stop)_exit(0);
    for(unsigned j=0;j<s.replays;++j)s.output[j]={s.count,s.seed,0,0};auto cpu_begin=process_cpu();auto begin=clock=="tsc"?wk_native_clock():0;for(unsigned j=0;j<s.replays;++j)invoke(worker,s.variant,s.output[j]);s.cpu_ns=process_cpu()-cpu_begin;s.elapsed=clock=="tsc"?wk_native_clock()-begin:0;s.cpu=sched_getcpu();s.done.store(seen,std::memory_order_release);wake(s.done);
   }
  }}
 std::ofstream samples("/output/"+label+"-cases.csv");samples<<"arm,block,count,workers,mask,seed,batch_ns,worker_sum_ns,worker_max_ns,requests,replays,cpu_total_ns,cpu_max_ns,window_ordinal\n";std::ofstream worker_samples("/output/"+label+"-workers.csv");worker_samples<<"arm,block,count,workers,mask,worker,cpu,elapsed_ns,requests,seed,result,expected,cpu_ns\n";std::ofstream orders("/output/"+label+"-orders.csv");orders<<"block,count,workers,mask,window_ordinal,replays,ordinal,arm\n";
 std::vector<std::array<unsigned,4>> permutations;std::array<unsigned,4> order={0,1,2,3};do{permutations.push_back(order);}while(std::next_permutation(order.begin(),order.end()));
 unsigned generation=0;unsigned long long requests=0,output_checks=0;
 for(unsigned block=0;block<48;++block){auto base=permutations[copy==1?block%24:23-block%24];std::array<unsigned,5> populations={1,2,4,8,16};auto ordered_counts=counts;if((block+copy)&1){std::reverse(populations.begin(),populations.end());std::reverse(ordered_counts.begin(),ordered_counts.end());}
  for(unsigned workers:populations){unsigned start=(copy==1?block:47-block)%maxWorkers;unsigned mask=0;for(unsigned offset=0;offset<workers;++offset)mask|=1U<<((start+offset)%maxWorkers);
   for(unsigned count:ordered_counts){std::array<unsigned long long,maxWorkers> expected{};std::array<unsigned,maxWorkers> seeds{};for(unsigned worker=0;worker<maxWorkers;++worker)if(mask&(1U<<worker)){seeds[worker]=(block+1)*2654435761U+worker*7919U;request oracle={count,seeds[worker],0,0};invoke(0,0,oracle);expected[worker]=oracle.result;}
    std::array<unsigned,2> windows={16,64};if((block+copy+workers+count)&1)std::reverse(windows.begin(),windows.end());
    for(unsigned window=0;window<windows.size();++window){unsigned burst=windows[window];
    for(unsigned ordinal=0;ordinal<4;++ordinal){unsigned variant=base[ordinal];++generation;orders<<block<<','<<count<<','<<workers<<','<<mask<<','<<window<<','<<burst<<','<<ordinal<<','<<variants[variant]<<'\n';
     for(unsigned worker=0;worker<maxWorkers;++worker)if(mask&(1U<<worker)){auto &s=states[worker];s.variant=variant;s.count=count;s.seed=seeds[worker];s.replays=burst;}
     auto begin=wk_native_clock();for(unsigned worker=0;worker<maxWorkers;++worker)if(mask&(1U<<worker)){states[worker].generation.store(generation,std::memory_order_release);wake(states[worker].generation);}
     for(unsigned worker=0;worker<maxWorkers;++worker)if(mask&(1U<<worker))for(;;){auto done=states[worker].done.load(std::memory_order_acquire);if(done==generation)break;wait_change(states[worker].done,done);}
     auto elapsed=wk_native_clock()-begin;unsigned long long sum=0,maximum=0,cpu_sum=0,cpu_max=0;
     for(unsigned worker=0;worker<maxWorkers;++worker)if(mask&(1U<<worker)){auto &s=states[worker];if(s.cpu!=int(worker%guestCPUs)||s.warm_checks!=32)fail("worker CPU or warmup differs");sum+=s.elapsed;maximum=std::max(maximum,s.elapsed);cpu_sum+=s.cpu_ns;cpu_max=std::max(cpu_max,s.cpu_ns);for(unsigned j=0;j<burst;++j){const auto &r=s.output[j];if(r.result!=expected[worker])fail("worker output differs");++output_checks;}worker_samples<<variants[variant]<<','<<block<<','<<count<<','<<workers<<','<<mask<<','<<worker<<','<<s.cpu<<','<<s.elapsed<<','<<burst<<','<<s.seed<<','<<s.output[0].result<<','<<expected[worker]<<','<<s.cpu_ns<<'\n';}
     samples<<variants[variant]<<','<<block<<','<<count<<','<<workers<<','<<mask<<','<<seeds[0]<<','<<elapsed<<','<<sum<<','<<maximum<<','<<workers*burst<<','<<burst<<','<<cpu_sum<<','<<cpu_max<<','<<window<<'\n';requests+=workers*burst;
    }
    }
   }
  }
 }
 for(unsigned worker=0;worker<maxWorkers;++worker){states[worker].stop=true;states[worker].generation.fetch_add(1,std::memory_order_release);wake(states[worker].generation);}
 for(auto pid:pids){int status=0;if(waitpid(pid,&status,0)!=pid||status)fail("worker exit");}
 auto end=clocksource();std::ofstream("/output/"+label+"-clock.csv")<<"start,end\n"<<clock<<','<<end<<'\n';if(end!=clock)fail("clock changed");std::ofstream("/output/"+label+"-results.csv")<<"requests,blocks,replays,checked_boundaries,output_checks\n"<<requests<<",48,16/64,4096,"<<output_checks<<'\n';for(auto &group:arms)for(auto &a:group)if(a.object)bpf_object__close(a.object);munmap(memory,sizeof(worker_state)*maxWorkers);return 0;
}
