// SPDX-License-Identifier: GPL-2.0
// Native diagnostic: pending robust operations during relocation.
#include <linux/futex.h>
#include <sys/syscall.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
#include <signal.h>
#include <time.h>
#include <atomic>
#include <thread>
#include <fstream>
#include <string>
#include <cstdio>
#include <cstdint>
#include <cstddef>
#include <cerrno>
#include <stdexcept>
#include <new>

struct Node { robust_list link{}; std::atomic<uint32_t> word{0}; };
struct Shared {
    robust_list_head head{};
    Node old{}, replacement{};
    std::atomic<int> failure{0};
    std::atomic<uint64_t> exit_start{0};
};
static_assert(sizeof(std::atomic<uint32_t>)==4 && std::atomic<uint32_t>::is_always_lock_free &&
              std::atomic<uint64_t>::is_always_lock_free && sizeof(Shared)<4096,
              "native shared atomics required");
static std::atomic<unsigned> live_waiters{0};
static void require(bool ok, const char *why) { if (!ok) throw std::runtime_error(why); }
static uint64_t now_ns() {
    timespec t{};
    require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock failed");
    return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;
}
static void pause_5ms() {
    timespec t{0,5000000};
    while (nanosleep(&t,&t)<0) require(errno==EINTR,"pause failed");
}
static long wake(Node &n) {
    // Owner-death wake uses the shared key: the owner is another process.
    return syscall(SYS_futex,&n.word,FUTEX_WAKE,1,nullptr,nullptr,0);
}
static bool byte_io(int fd, bool writing) {
    char c=1; long result;
    do { result=syscall(writing ? SYS_write : SYS_read,fd,&c,1); } while(result<0 && errno==EINTR);
    return result==1;
}
struct Mapping {
    Shared *data;
    Mapping() {
        void *p=mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);
        require(p!=MAP_FAILED,"shared mapping failed");
        data=new(p) Shared;
    }
    ~Mapping() { data->~Shared(); munmap(data,4096); }
};
static bool asleep(int tid, long expected_call, uintptr_t arg0, unsigned op=0, uint32_t val=0) {
    std::string base="/proc/"+std::to_string(tid)+"/";
    std::string state,channel;
    { std::ifstream f(base+"stat"); std::getline(f,state); }
    long call=-1; unsigned long long args[6]{};
    { std::ifstream f(base+"syscall"); f >> call; for(auto &a:args) f >> std::hex >> a; }
    { std::ifstream f(base+"wchan"); f >> channel; }
    auto end=state.rfind(')');
    if(end==std::string::npos || end+2>=state.size() || state[end+2]!='S' ||
       call!=expected_call || args[0]!=arg0) return false;
    if(expected_call==SYS_read) return channel.find("pipe")!=std::string::npos;
    return args[1]==op && uint32_t(args[2])==val &&
           uint32_t(args[5])==FUTEX_BITSET_MATCH_ANY && channel.find("futex")!=std::string::npos;
}
struct Owner {
    Shared &memory;
    const bool linked;
    int ready[2]{-1,-1}, release[2]{-1,-1};
    pid_t pid=-1, tid=0;
    uint32_t held=0;
    explicit Owner(Shared &m,bool on_list):memory(m),linked(on_list) { }
    ~Owner() {
        if(pid>0) { kill(pid,SIGKILL); int s; while(waitpid(pid,&s,0)<0 && errno==EINTR) { } }
        for(int fd:ready) if(fd>=0) close(fd);
        for(int fd:release) if(fd>=0) close(fd);
    }
    void start() {
        require(pipe(ready)==0 && pipe(release)==0,"owner pipes failed");
        pid=fork(); require(pid>=0,"owner fork failed");
        if(pid==0) {
            close(ready[0]); close(release[1]);
            const uint32_t owner=uint32_t(syscall(SYS_gettid));
            memory.old.word.store(owner|FUTEX_WAITERS,std::memory_order_release);
            memory.head.list.next=linked ? &memory.old.link : &memory.head.list;
            memory.head.futex_offset=offsetof(Node,word)-offsetof(Node,link);
            // Snapshot after acquisition, before link; or after link, before clearing pending.
            memory.head.list_op_pending=&memory.old.link;
            memory.old.link.next=&memory.head.list;
            if(syscall(SYS_set_robust_list,&memory.head,sizeof(memory.head))<0)
                memory.failure.store(errno,std::memory_order_release);
            if(!byte_io(ready[1],true) || memory.failure.load()) syscall(SYS_exit,91);
            if(!byte_io(release[0],false)) syscall(SYS_exit,92);
            memory.exit_start.store(now_ns(),std::memory_order_release);
            syscall(SYS_exit,0); __builtin_unreachable();
        }
        tid=pid; held=uint32_t(tid)|FUTEX_WAITERS;
        close(ready[1]); ready[1]=-1;
        require(byte_io(ready[0],false) && memory.failure.load(std::memory_order_acquire)==0,
                "owner registration failed");
        close(ready[0]); ready[0]=-1;
        const int child_read_fd=release[0];
        close(release[0]); release[0]=-1;
        robust_list_head *registered=nullptr; size_t length=0;
        require(syscall(SYS_get_robust_list,tid,&registered,&length)==0 &&
                registered==&memory.head && length==sizeof(memory.head),"registered head differs");
        const uint64_t deadline=now_ns()+200000000;
        while(now_ns()<deadline) {
            if(asleep(tid,SYS_read,uintptr_t(child_read_fd))) return;
            std::this_thread::yield();
        }
        throw std::runtime_error("owner not observed blocked before migration");
    }
    void exit_and_reap() {
        require(byte_io(release[1],true),"owner release failed");
        close(release[1]); release[1]=-1;
        int status=0; const uint64_t deadline=now_ns()+200000000;
        while(now_ns()<deadline) {
            pid_t result=waitpid(pid,&status,WNOHANG);
            if(result==pid) {
                pid=-1; require(WIFEXITED(status) && WEXITSTATUS(status)==0,"owner exit failed"); return;
            }
            require(result==0 || (result<0 && errno==EINTR),"owner waitpid failed");
            std::this_thread::yield();
        }
        throw std::runtime_error("owner exit was not reaped");
    }
};
struct Waiter {
    Shared &memory;
    const uint32_t held;
    std::atomic<int> tid{0};
    std::atomic<bool> returned{false};
    long result=-1; int error=0;
    uint32_t resumed=0; uint64_t end_ns=0;
    std::thread thread;
    Waiter(Shared &m,uint32_t expected):memory(m),held(expected),thread([this] {
        live_waiters.fetch_add(1);
        const uint64_t deadline=now_ns()+1000000000;
        const timespec absolute{time_t(deadline/1000000000),long(deadline%1000000000)};
        tid.store(int(syscall(SYS_gettid)),std::memory_order_release);
        errno=0;
        result=syscall(SYS_futex,&memory.old.word,FUTEX_WAIT_BITSET,
                       held,&absolute,nullptr,FUTEX_BITSET_MATCH_ANY);
        error=result<0 ? errno : 0;
        resumed=memory.old.word.load(std::memory_order_acquire); // Original suspended frame.
        end_ns=now_ns(); live_waiters.fetch_sub(1);
        returned.store(true,std::memory_order_release);
    }) { }
    void join() { if(thread.joinable()) thread.join(); }
    ~Waiter() {
        if(thread.joinable()) { wake(memory.old); wake(memory.replacement); join(); }
    }
    void confirm_sleep() {
        const uint64_t deadline=now_ns()+200000000;
        while(now_ns()<deadline && !returned.load(std::memory_order_acquire)) {
            int task=tid.load(std::memory_order_acquire);
            if(task && asleep(task,SYS_futex,reinterpret_cast<uintptr_t>(&memory.old.word),
                              FUTEX_WAIT_BITSET,held)) return;
            std::this_thread::yield();
        }
        throw std::runtime_error("waiter not observed asleep with captured original address");
    }
    void success() { join(); require(result==0 && error==0,"futex wait failed"); }
};
static void run_case(unsigned index,unsigned policy) {
    Mapping candidate_map,reference_map;
    Shared &m=*candidate_map.data,&r=*reference_map.data;
    const bool linked=policy>=4;
    Owner owner(m,linked),reference_owner(r,linked);
    // Both forks happen before creating threads; every previous case has joined them.
    owner.start(); reference_owner.start();
    Waiter candidate(m,owner.held),reference(r,reference_owner.held);
    candidate.confirm_sleep(); reference.confirm_sleep();
    long moved=0; uint64_t move_ns=0;
    const uint64_t migration_start=now_ns();
    if(policy) {
        m.replacement.word.store(m.old.word.load(std::memory_order_acquire),std::memory_order_release);
        m.replacement.link.next=&m.head.list;
        require(m.replacement.word.load()==owner.held,"copied owner word differs");
        uint64_t start=now_ns();
        moved=syscall(SYS_futex,&m.old.word,FUTEX_CMP_REQUEUE,0,1UL,&m.replacement.word,owner.held);
        move_ns=now_ns()-start;
        require(moved==1 && wake(m.old)==0,"wait registration did not move");
        if(linked) m.head.list.next=&m.replacement.link;
        if(policy==2 || policy==5) m.head.list_op_pending=&m.replacement.link;
        if(policy==3) m.head.list_op_pending=nullptr; // Negative control drops the incomplete operation.
    }
    const uint64_t migration_ns=now_ns()-migration_start;
    candidate.confirm_sleep(); reference.confirm_sleep();
    const unsigned pending=policy==3 ? 0 : (policy==2 || policy==5) ? 2 : 1;
    require(m.head.list.next==(linked ? &m.replacement.link : &m.head.list) &&
            m.head.list_op_pending==(pending==0 ? nullptr : pending==1 ? &m.old.link : &m.replacement.link),
            "robust list or pending entry differs");
    owner.exit_and_reap();
    const uint32_t dead=FUTEX_WAITERS|FUTEX_OWNER_DIED;
    const uint32_t old_after=m.old.word.load(std::memory_order_acquire);
    const uint32_t new_after=m.replacement.word.load(std::memory_order_acquire);
    const bool old_dead=policy==0 || policy==1 || policy==4;
    const bool new_dead=policy==2 || policy==4 || policy==5;
    require(old_after==(old_dead ? dead : owner.held) &&
            new_after==(policy==0 ? 0U : new_dead ? dead : owner.held),"owner-death word differs");
    const bool delivered=policy==0 || new_dead;
    uint64_t death_return_ns=0,quiet_ns=0,repair_ns=0;
    long repair=0;
    if(delivered) {
        candidate.success();
        death_return_ns=candidate.end_ns-m.exit_start.load(std::memory_order_acquire);
    } else {
        uint64_t start=now_ns();
        candidate.confirm_sleep(); pause_5ms(); candidate.confirm_sleep();
        quiet_ns=now_ns()-start;
        start=now_ns();
        repair=wake(m.replacement);
        require(repair==1,"repair did not find stranded registration");
        candidate.success(); repair_ns=candidate.end_ns-start;
    }
    reference_owner.exit_and_reap(); reference.success();
    const uint64_t reference_return_ns=reference.end_ns-r.exit_start.load(std::memory_order_acquire);
    require(r.old.word.load()==dead && r.replacement.word.load()==0 && reference.resumed==dead,
            "native reference did not observe owner death");
    // Linked replacement wakes first; stale pending cleanup can update old storage later.
    // A resumed frame may therefore read either value before the owner is reaped.
    if(policy==4) require(candidate.resumed==owner.held || candidate.resumed==dead,
                          "saved old pointer read an invalid intermediate value");
    else require(candidate.resumed==old_after,"saved old pointer observed unexpected state");
    require(wake(m.old)==0 && wake(m.replacement)==0 && wake(r.old)==0 && wake(r.replacement)==0,
            "wait registration survived joins");
    require(live_waiters.load()==0,"live waiter after joins");
    std::printf("PX1_PENDING index=%u policy=%u owner_tid=%u held_value=%u linked_before=%u linked_after=%u pending_before=1 pending_after=%u moved=%ld old_after=%u new_after=%u death_delivered=%u resumed_old=%u resumed_owner_died=%u repair_wake=%ld reference_owner_died=1 head_checked=1 owner_sleep_checked=1 migration_ns=%llu move_ns=%llu death_return_ns=%llu quiet_ns=%llu repair_ns=%llu reference_return_ns=%llu owners_reaped=2 threads_joined=2 live_waiters=0 error=0\n",
                index,policy,unsigned(owner.tid),owner.held,unsigned(linked),linked ? 2U : 0U,pending,moved,old_after,new_after,
                unsigned(delivered),candidate.resumed,unsigned((candidate.resumed&FUTEX_OWNER_DIED)!=0),repair,
                (unsigned long long)migration_ns,(unsigned long long)move_ns,(unsigned long long)death_return_ns,
                (unsigned long long)quiet_ns,(unsigned long long)repair_ns,(unsigned long long)reference_return_ns);
    std::fflush(stdout);
}
int main() {
    unsigned cases=0;
    try {
        for(unsigned index=0;index<36;++index) { run_case(index,index/6); ++cases; }
        std::printf("PX1_RESULT cases=%u expected_cases=36 owners_reaped=%u threads_joined=%u live_waiters=%u error=0\n",
                    cases,cases*2,cases*2,live_waiters.load()); return 0;
    } catch(const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n",e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=36 error=1\n",cases); return 1;
    }
}
