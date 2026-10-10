// SPDX-License-Identifier: GPL-2.0
// Native diagnostic: one robust-list offset across two lock layouts.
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

constexpr uint32_t guard_value=0x3fffffff;
struct OldNode {
    robust_list link{};
    std::atomic<uint32_t> word{0};
    uint32_t padding=0;
    std::atomic<uint32_t> other{guard_value};
};
struct NewNode {
    robust_list link{};
    std::atomic<uint32_t> other{guard_value};
    uint32_t padding=0;
    std::atomic<uint32_t> word{0};
};
static_assert(offsetof(OldNode,word)==8 && offsetof(OldNode,other)==16 &&
              offsetof(NewNode,word)==16 && offsetof(NewNode,other)==8,
              "x86-64 layouts required");
struct Shared {
    robust_list_head head{};
    OldNode old[2]{};
    NewNode newer[2]{};
    std::atomic<int> failure{0};
    std::atomic<uint64_t> exit_start{0};
    // Uniform old, uniform new, or a list containing old[0] and newer[1].
    std::atomic<uint32_t> &word(unsigned policy,unsigned index) {
        return policy==0 || (policy>=2 && index==0) ? old[index].word : newer[index].word;
    }
    robust_list &link(unsigned policy,unsigned index) {
        return policy==0 || (policy>=2 && index==0) ? old[index].link : newer[index].link;
    }
    std::atomic<uint32_t> &other(unsigned policy,unsigned index) {
        return policy==0 || (policy>=2 && index==0) ? old[index].other : newer[index].other;
    }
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
static long wake(std::atomic<uint32_t> &word) {
    // Owner-death wake uses the shared key: the owner is another process.
    return syscall(SYS_futex,&word,FUTEX_WAKE,1,nullptr,nullptr,0);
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
    const unsigned policy;
    int ready[2]{-1,-1}, release[2]{-1,-1};
    pid_t pid=-1, tid=0;
    uint32_t held=0;
    explicit Owner(Shared &m,unsigned layout):memory(m),policy(layout) { }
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
            for(unsigned i=0;i<2;++i) memory.word(policy,i).store(owner|FUTEX_WAITERS);
            if(policy==4) memory.old[0].other.store(owner|FUTEX_WAITERS);
            memory.head.list.next=&memory.link(policy,0);
            memory.head.futex_offset=policy==1 ? 16 : 8;
            memory.head.list_op_pending=nullptr;
            memory.link(policy,0).next=&memory.link(policy,1);
            memory.link(policy,1).next=&memory.head.list;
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
        throw std::runtime_error("owner not observed blocked before offset update");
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
    std::atomic<uint32_t> &word;
    const uint32_t held;
    std::atomic<int> tid{0};
    std::atomic<bool> returned{false};
    long result=-1; int error=0;
    uint32_t resumed=0; uint64_t end_ns=0;
    std::thread thread;
    Waiter(std::atomic<uint32_t> &w,uint32_t expected):word(w),held(expected),thread([this] {
        live_waiters.fetch_add(1);
        const uint64_t deadline=now_ns()+1000000000;
        const timespec absolute{time_t(deadline/1000000000),long(deadline%1000000000)};
        tid.store(int(syscall(SYS_gettid)),std::memory_order_release);
        errno=0;
        result=syscall(SYS_futex,&word,FUTEX_WAIT_BITSET,
                       held,&absolute,nullptr,FUTEX_BITSET_MATCH_ANY);
        error=result<0 ? errno : 0;
        resumed=word.load(std::memory_order_acquire); // Original suspended frame.
        end_ns=now_ns(); live_waiters.fetch_sub(1);
        returned.store(true,std::memory_order_release);
    }) { }
    void join() { if(thread.joinable()) thread.join(); }
    ~Waiter() {
        if(thread.joinable()) { wake(word); join(); }
    }
    void confirm_sleep() {
        const uint64_t deadline=now_ns()+200000000;
        while(now_ns()<deadline && !returned.load(std::memory_order_acquire)) {
            int task=tid.load(std::memory_order_acquire);
            if(task && asleep(task,SYS_futex,reinterpret_cast<uintptr_t>(&word),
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
    Owner owner(m,policy),reference_owner(r,0);
    // Both forks precede all threads, and every prior case has joined its threads.
    owner.start(); reference_owner.start();
    require((owner.held&FUTEX_TID_MASK)!=guard_value,"guard unexpectedly equals owner");
    Waiter first(m.word(policy,0),owner.held),second(m.word(policy,1),owner.held);
    Waiter ref_first(r.word(0,0),reference_owner.held),ref_second(r.word(0,1),reference_owner.held);
    first.confirm_sleep(); second.confirm_sleep(); ref_first.confirm_sleep(); ref_second.confirm_sleep();
    uint64_t update_ns=0;
    if(policy>=3) {
        const uint64_t start=now_ns();
        m.head.futex_offset=16; // Owner is blocked: no concurrent list writer.
        update_ns=now_ns()-start;
    }
    const long offset=m.head.futex_offset;
    require(offset==(policy==1 || policy>=3 ? 16 : 8) &&
            m.head.list_op_pending==nullptr && m.head.list.next==&m.link(policy,0) &&
            m.link(policy,0).next==&m.link(policy,1) &&
            m.link(policy,1).next==&m.head.list,"list state differs");
    owner.exit_and_reap();
    const uint32_t dead=FUTEX_WAITERS|FUTEX_OWNER_DIED;
    const bool first_dead=policy<=2,second_dead=policy<=1 || policy>=3;
    const uint32_t first_after=m.word(policy,0).load(),second_after=m.word(policy,1).load();
    require(first_after==(first_dead ? dead : owner.held) &&
            second_after==(second_dead ? dead : owner.held),"owner-death word differs");
    const uint32_t first_other=m.other(policy,0).load(),second_other=m.other(policy,1).load();
    require(first_other==(policy==4 ? dead : guard_value) && second_other==guard_value,
            "wrong-offset field outcome differs");
    uint64_t quiet_ns=0,repair_ns=0;
    long repaired=0;
    if(!first_dead || !second_dead) {
        Waiter &stranded=first_dead ? second : first;
        auto &word=first_dead ? m.word(policy,1) : m.word(policy,0);
        const uint64_t start=now_ns();
        stranded.confirm_sleep(); pause_5ms(); stranded.confirm_sleep();
        quiet_ns=now_ns()-start;
        const uint64_t repair_start=now_ns();
        repaired=wake(word); require(repaired==1,"manual drain missed stranded waiter");
        stranded.success(); repair_ns=stranded.end_ns-repair_start;
    }
    first.success(); second.success();
    require(first.resumed==first_after && second.resumed==second_after,"wait read differs");
    reference_owner.exit_and_reap(); ref_first.success(); ref_second.success();
    require(r.word(0,0).load()==dead && r.word(0,1).load()==dead &&
            ref_first.resumed==dead && ref_second.resumed==dead &&
            r.other(0,0).load()==guard_value && r.other(0,1).load()==guard_value,
            "uniform reference differs");
    for(unsigned i=0;i<2;++i) require(wake(m.word(policy,i))==0 && wake(r.word(0,i))==0 &&
                                    wake(m.other(policy,i))==0,"registration survived joins");
    require(live_waiters.load()==0,"live waiter after joins");
    const uint64_t exit_start=m.exit_start.load(),ref_start=r.exit_start.load();
    std::printf("PX1_LAYOUT index=%u policy=%u offset=%ld first_layout=%u second_layout=%u held=%u first_after=%u second_after=%u first_dead=%u second_dead=%u first_other=%u second_other=%u wrong_field_changed=%u manual_wake=%ld update_ns=%llu first_return_ns=%llu second_return_ns=%llu quiet_ns=%llu repair_ns=%llu ref_first_return_ns=%llu ref_second_return_ns=%llu head_checked=1 owner_sleep_checked=1 reference_dead=2 owners_reaped=2 threads_joined=4 live_waiters=0 error=0\n",
                index,policy,offset,policy==1 ? 16U : 8U,policy==0 ? 8U : 16U,owner.held,
                first_after,second_after,unsigned(first_dead),unsigned(second_dead),first_other,second_other,
                unsigned(policy==4),repaired,(unsigned long long)update_ns,
                (unsigned long long)(first_dead ? first.end_ns-exit_start : 0),
                (unsigned long long)(second_dead ? second.end_ns-exit_start : 0),
                (unsigned long long)quiet_ns,(unsigned long long)repair_ns,
                (unsigned long long)(ref_first.end_ns-ref_start),(unsigned long long)(ref_second.end_ns-ref_start));
    std::fflush(stdout);
}
int main() {
    unsigned cases=0;
    try {
        for(unsigned index=0;index<30;++index) { run_case(index,index/6); ++cases; }
        std::printf("PX1_RESULT cases=%u expected_cases=30 owners_reaped=%u threads_joined=%u live_waiters=%u error=0\n",
                    cases,cases*2,cases*4,live_waiters.load()); return 0;
    } catch(const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n",e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=30 error=1\n",cases); return 1;
    }
}
