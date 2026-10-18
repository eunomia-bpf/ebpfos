/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FILE_HANDOVER_H
#define RT_FILE_HANDOVER_H
// Runtime exercise, not a dispatch adapter: a thread's inherited immutable
// view stays selected while its sibling trials and restores another view.
// The two policies differ only by the already-checked read-only MAP_SHARED
// MAP_POPULATE addition. Read pagemap before touching the new mapping: mincore
// would report shared page-cache residency, not this mapping's PTE population.
#include <atomic>
#include <fstream>
#include <pthread.h>
struct rt_handover_probe {long mapped=0,pagemap=0,present=-1,byte=-1,unmapped=-1;};
static rt_handover_probe rt_probe_mapping(int backing,unsigned offset,bool native_eager){
 rt_handover_probe r;
 auto *p=(unsigned char*)mmap(nullptr,16384,PROT_READ,MAP_SHARED|(native_eager?MAP_POPULATE:0),backing,0);
 r.mapped=p!=MAP_FAILED;if(!r.mapped)return r;
 int fd=open("/proc/self/pagemap",O_RDONLY|O_CLOEXEC);unsigned long long entries[4]{};
 if(fd>=0){r.pagemap=pread(fd,entries,sizeof(entries),((unsigned long)p/4096)*8)==sizeof(entries);::close(fd);}
 if(r.pagemap){r.present=0;for(auto e:entries)r.present+=bool(e&(1ULL<<63));}
 r.byte=p[offset];r.unmapped=munmap(p,16384);return r;
}
struct rt_handover_thread {
 std::atomic<unsigned> ready{0},go{0},done{0},release{0};
 int backing;unsigned offset;unsigned char value;bool native_eager;pid_t tid=0;
 long write=-1;rt_handover_probe probe;
};
static void *rt_handover_worker(void *argument){
 auto &r=*(rt_handover_thread*)argument;r.tid=syscall(SYS_gettid);r.ready.store(1);
 while(!r.go.load())syscall(SYS_pause);
 r.write=pwrite(r.backing,&r.value,1,r.offset);r.probe=rt_probe_mapping(r.backing,r.offset,r.native_eager);
 r.done.store(1);
 while(!r.release.load())usleep(100);
 return nullptr;
}
template<class Check> static void split_handover(unsigned group,int backing,bool compiled,
 bpf_object *manager,rt_task_view_owner *owner,int candidate,Check check){
 std::ofstream receipts("/output/handover-g"+std::to_string(group)+".csv");
 receipts<<"group,iteration,main_tid,helper_tid,blocked,bpf_stack,trial_present,helper_present,rollback_present,helper_byte,shared_byte,joined,pass\n";
 for(unsigned iteration=0;iteration<4;++iteration){
  const unsigned offset=512+group;unsigned char before=100+group,after=120+group;
  check(iteration,"handover-seed-byte",pwrite(backing,&before,1,offset),1);
  rt_handover_thread r;r.backing=backing;r.offset=offset;r.value=after;r.native_eager=!compiled&&!group;
  // Own these test stacks explicitly. Do not add glibc's reusable stack-cache
  // state to the later fork/raw-thread-exit fixture. Guard pages and lifetime
  // remain explicit;this does not diagnose the earlier cached-stack crash.
  constexpr size_t stack_bytes=2<<20,guard=4096;
  void *stack=mmap(nullptr,stack_bytes+2*guard,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  check(iteration,"handover-stack-mapped",stack!=MAP_FAILED,1);if(stack==MAP_FAILED)return;
  int writable=mprotect((char*)stack+guard,stack_bytes,PROT_READ|PROT_WRITE);
  check(iteration,"handover-stack-writable",writable,0);if(writable){munmap(stack,stack_bytes+2*guard);return;}
  pthread_attr_t attribute;int initialized=pthread_attr_init(&attribute);
  check(iteration,"handover-stack-attribute",initialized,0);if(initialized){munmap(stack,stack_bytes+2*guard);return;}
  int assigned=pthread_attr_setstack(&attribute,(char*)stack+guard,stack_bytes);
  check(iteration,"handover-stack-assigned",assigned,0);if(assigned){pthread_attr_destroy(&attribute);munmap(stack,stack_bytes+2*guard);return;}
  pthread_t helper;int created=pthread_create(&helper,&attribute,rt_handover_worker,&r);
  check(iteration,"handover-stack-attribute-destroy",pthread_attr_destroy(&attribute),0);
  check(iteration,"handover-thread-create",created,0);if(created){munmap(stack,stack_bytes+2*guard);return;}
  bool ready=false;for(unsigned n=0;n<10000;++n){if(r.ready.load()){ready=true;break;}usleep(100);}
  check(iteration,"handover-thread-ready",ready,1);
  std::string trace;bool blocked=false;
  // Poll the real pause entry; publication of ready alone is not quiescence.
  if(ready)for(unsigned n=0;n<10000;++n){auto base="/proc/"+std::to_string(r.tid);std::ifstream f(base+"/syscall");long number=-1;
   if((f>>number)&&number==SYS_pause){std::ifstream b(base+"/stack");trace.assign(std::istreambuf_iterator<char>(b),{});blocked=true;break;}usleep(100);}
  bool bpf=trace.find("bpf_prog_")!=std::string::npos;
  std::ofstream("/output/handover-g"+std::to_string(group)+"-"+std::to_string(iteration)+".stack")<<trace;
  check(iteration,"handover-helper-blocked",blocked,1);check(iteration,"handover-blocked-frame",bpf==compiled,1);
  int begin=compiled?rt_task_view_trial_begin(owner,manager,candidate):0;
  check(iteration,"handover-trial-begin",begin,0);
  auto trial=rt_probe_mapping(backing,offset,!compiled&&group);
  check(iteration,"handover-trial-mapped",trial.mapped,1);check(iteration,"handover-trial-pagemap",trial.pagemap,1);
  check(iteration,"handover-trial-population",trial.present,group?4:0);check(iteration,"handover-trial-byte",trial.byte,before);check(iteration,"handover-trial-unmap",trial.unmapped,0);
  r.go.store(1);check(iteration,"handover-wake-old-helper",syscall(SYS_tgkill,getpid(),r.tid,SIGUSR1),0);
  bool done=false;for(unsigned n=0;n<10000;++n){if(r.done.load()){done=true;break;}usleep(100);}
  check(iteration,"handover-helper-done",done,1);
  if(done){check(iteration,"handover-helper-write",r.write,1);check(iteration,"handover-helper-mapped",r.probe.mapped,1);check(iteration,"handover-helper-pagemap",r.probe.pagemap,1);
   check(iteration,"handover-helper-old-population",r.probe.present,group?0:4);check(iteration,"handover-helper-byte",r.probe.byte,after);check(iteration,"handover-helper-unmap",r.probe.unmapped,0);}
  int rollback=compiled?rt_task_view_trial_finish(owner,manager,0):0;check(iteration,"handover-rollback",rollback,0);
  auto restored=rt_probe_mapping(backing,offset,!compiled&&!group);
  check(iteration,"handover-restored-mapped",restored.mapped,1);check(iteration,"handover-restored-pagemap",restored.pagemap,1);
  check(iteration,"handover-restored-population",restored.present,group?0:4);check(iteration,"handover-shared-effect-kept",restored.byte,after);check(iteration,"handover-restored-unmap",restored.unmapped,0);
  r.release.store(1);int joined=pthread_join(helper,nullptr);check(iteration,"handover-helper-joined",joined,0);
  if(!joined)check(iteration,"handover-stack-released",munmap(stack,stack_bytes+2*guard),0);
  bool ok=ready&&blocked&&bpf==compiled&&!begin&&trial.mapped&&trial.pagemap&&trial.present==(group?4:0)&&trial.byte==before&&!trial.unmapped&&done&&r.write==1&&r.probe.mapped&&r.probe.pagemap&&r.probe.present==(group?0:4)&&r.probe.byte==after&&!r.probe.unmapped&&!rollback&&restored.mapped&&restored.pagemap&&restored.present==(group?0:4)&&restored.byte==after&&!restored.unmapped&&!joined;
  receipts<<group<<','<<iteration<<','<<syscall(SYS_gettid)<<','<<r.tid<<','<<blocked<<','<<bpf<<','<<trial.present<<','<<r.probe.present<<','<<restored.present<<','<<r.probe.byte<<','<<restored.byte<<','<<!joined<<','<<ok<<'\n';receipts.flush();
 }
}
#endif
