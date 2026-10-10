// SPDX-License-Identifier: GPL-2.0
// Native diagnostic: list order at the robust owner-death traversal limit.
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
    Node nodes[ROBUST_LIST_LIMIT+1]{};
    std::atomic<int> failure{0};
    std::atomic<uint64_t> exit_start{0};
};
static_assert(sizeof(std::atomic<uint32_t>)==4 && std::atomic<uint32_t>::is_always_lock_free &&
              std::atomic<uint64_t>::is_always_lock_free && ROBUST_LIST_LIMIT==2048 && offsetof(Node,word)==8,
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
        void *p=mmap(nullptr,sizeof(Shared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);
        require(p!=MAP_FAILED,"shared mapping failed");
        data=new(p) Shared;
    }
    ~Mapping() { data->~Shared(); munmap(data,sizeof(Shared)); }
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
    const unsigned count;
    const bool pending;
    int ready[2]{-1,-1}, release[2]{-1,-1};
    pid_t pid=-1, tid=0;
    uint32_t held=0;
    Owner(Shared &m,unsigned population,bool has_pending):memory(m),count(population),pending(has_pending) { }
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
            for(unsigned i=0;i<count;++i) {
                memory.nodes[i].word.store(owner|FUTEX_WAITERS);
                memory.nodes[i].link.next=i+1<count ? &memory.nodes[i+1].link : &memory.head.list;
            }
            memory.head.list.next=&memory.nodes[0].link;
            memory.head.futex_offset=offsetof(Node,word);
            memory.head.list_op_pending=pending ? &memory.nodes[count-1].link : nullptr;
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
constexpr unsigned limit=ROBUST_LIST_LIMIT;
constexpr uint32_t dead=FUTEX_WAITERS|FUTEX_OWNER_DIED;
static void check_list(Shared &m,unsigned count,bool swapped,bool pending) {
    require(m.head.list.next==&m.nodes[0].link && m.head.futex_offset==8 &&
            m.head.list_op_pending==(pending ? &m.nodes[count-1].link : nullptr),"head changed");
    auto at=[&](unsigned position) {
        if(swapped && position==limit-1) return limit;
        if(swapped && position==limit) return limit-1;
        return position;
    };
    for(unsigned pos=0;pos<count;++pos) {
        robust_list *next=pos+1<count ? &m.nodes[at(pos+1)].link : &m.head.list;
        require(m.nodes[at(pos)].link.next==next,"list membership or order differs");
    }
}
static void check_held(Shared &m,unsigned count,uint32_t held) {
    for(unsigned i=0;i<count;++i) require(m.nodes[i].word.load()==held,"word changed during relinking");
    if(count==limit) require(m.nodes[limit].word.load()==0,"unused node changed");
}
static void swap_last(Shared &m) {
    // Owner is blocked outside cleanup; no list reader/writer runs concurrently.
    m.nodes[limit-2].link.next=&m.nodes[limit].link;
    m.nodes[limit].link.next=&m.nodes[limit-1].link;
    m.nodes[limit-1].link.next=&m.head.list;
}
static void restore_last(Shared &m) {
    m.nodes[limit-2].link.next=&m.nodes[limit-1].link;
    m.nodes[limit-1].link.next=&m.nodes[limit].link;
    m.nodes[limit].link.next=&m.head.list;
}
static unsigned check_after(Shared &m,unsigned count,uint32_t held,unsigned missing) {
    unsigned deaths=0;
    for(unsigned i=0;i<count;++i) {
        uint32_t value=m.nodes[i].word.load();
        require(value==(i==missing ? held : dead),"cleanup population or identity differs");
        deaths+=value==dead;
    }
    if(count==limit) require(m.nodes[limit].word.load()==0,"cleanup reached unused node");
    return deaths;
}
struct Outcome {
    uint64_t quiet_ns=0,manual_ns=0,a_ns=0,b_ns=0;
    long manual_wake=0;
};
static Outcome finish(Shared &m,Waiter &a,Waiter &b,unsigned ai,unsigned bi,unsigned missing) {
    Outcome result;
    if(missing==ai || missing==bi) {
        Waiter &stranded=missing==ai ? a : b;
        const uint64_t start=now_ns();
        stranded.confirm_sleep(); pause_5ms(); stranded.confirm_sleep();
        result.quiet_ns=now_ns()-start;
        const uint64_t drain_start=now_ns();
        result.manual_wake=wake(m.nodes[missing].word);
        require(result.manual_wake==1,"manual drain missed omitted lock waiter");
        stranded.success(); result.manual_ns=stranded.end_ns-drain_start;
    }
    a.success(); b.success();
    require(a.resumed==m.nodes[ai].word.load() && b.resumed==m.nodes[bi].word.load(),"saved frame read differs");
    uint64_t exit_start=m.exit_start.load();
    if(missing!=ai) result.a_ns=a.end_ns-exit_start;
    if(missing!=bi) result.b_ns=b.end_ns-exit_start;
    return result;
}
static void run_case(unsigned index,unsigned policy) {
    Mapping candidate_map,reference_map;
    Shared &m=*candidate_map.data,&r=*reference_map.data;
    const unsigned count=policy==0 ? limit : limit+1;
    const unsigned ai=count-2,bi=count-1;
    const bool pending=policy>=4;
    Owner owner(m,count,pending),reference_owner(r,count,pending);
    // Both forks precede threads; previous cases joined all four waiters.
    owner.start(); reference_owner.start();
    Waiter a(m.nodes[ai].word,owner.held),b(m.nodes[bi].word,owner.held);
    Waiter ref_a(r.nodes[ai].word,reference_owner.held),ref_b(r.nodes[bi].word,reference_owner.held);
    a.confirm_sleep(); b.confirm_sleep(); ref_a.confirm_sleep(); ref_b.confirm_sleep();
    check_list(m,count,false,pending); check_list(r,count,false,pending);
    check_held(m,count,owner.held); check_held(r,count,reference_owner.held);
    uint64_t relink_ns=0,rollback_ns=0;
    const bool relink=policy==2 || policy==3 || policy==5;
    if(relink) {
        uint64_t start=now_ns(); swap_last(m); relink_ns=now_ns()-start;
        check_list(m,count,true,pending); check_held(m,count,owner.held);
        if(policy==3) {
            start=now_ns(); restore_last(m); rollback_ns=now_ns()-start;
        }
    }
    const bool swapped=policy==2 || policy==5;
    check_list(m,count,swapped,pending); check_held(m,count,owner.held);
    a.confirm_sleep(); b.confirm_sleep(); ref_a.confirm_sleep(); ref_b.confirm_sleep();
    const unsigned missing=policy==0 || policy==4 ? count : swapped ? ai : bi;
    const unsigned ref_missing=policy==0 || pending ? count : bi;
    owner.exit_and_reap();
    const unsigned deaths=check_after(m,count,owner.held,missing);
    Outcome candidate=finish(m,a,b,ai,bi,missing);
    reference_owner.exit_and_reap();
    const unsigned ref_deaths=check_after(r,count,reference_owner.held,ref_missing);
    Outcome reference=finish(r,ref_a,ref_b,ai,bi,ref_missing);
    require(wake(m.nodes[ai].word)==0 && wake(m.nodes[bi].word)==0 &&
            wake(r.nodes[ai].word)==0 && wake(r.nodes[bi].word)==0 && live_waiters.load()==0,
            "registration survived joins");
    std::printf("PX1_ORDER index=%u policy=%u limit=%u count=%u a_index=%u b_index=%u swapped=%u pending_b=%u held=%u a_after=%u b_after=%u dead_count=%u held_count=%u omitted_index=%u ref_dead_count=%u ref_omitted_index=%u payloads_retained=%u relink_ns=%llu rollback_ns=%llu a_return_ns=%llu b_return_ns=%llu quiet_ns=%llu manual_wake=%ld manual_ns=%llu ref_a_return_ns=%llu ref_b_return_ns=%llu ref_quiet_ns=%llu ref_manual_wake=%ld ref_manual_ns=%llu head_checked=1 list_checked=1 owner_sleep_checked=1 owners_reaped=2 threads_joined=4 live_waiters=0 error=0\n",
                index,policy,limit,count,ai,bi,unsigned(swapped),unsigned(pending),owner.held,
                m.nodes[ai].word.load(),m.nodes[bi].word.load(),deaths,count-deaths,missing,ref_deaths,ref_missing,count,
                (unsigned long long)relink_ns,(unsigned long long)rollback_ns,
                (unsigned long long)candidate.a_ns,(unsigned long long)candidate.b_ns,
                (unsigned long long)candidate.quiet_ns,candidate.manual_wake,(unsigned long long)candidate.manual_ns,
                (unsigned long long)reference.a_ns,(unsigned long long)reference.b_ns,
                (unsigned long long)reference.quiet_ns,reference.manual_wake,(unsigned long long)reference.manual_ns);
    std::fflush(stdout);
}
int main() {
    unsigned cases=0;
    try {
        for(unsigned index=0;index<36;++index) { run_case(index,index/6); ++cases; }
        std::printf("PX1_RESULT cases=%u expected_cases=36 owners_reaped=%u threads_joined=%u live_waiters=%u error=0\n",
                    cases,cases*2,cases*4,live_waiters.load()); return 0;
    } catch(const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n",e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=36 error=1\n",cases); return 1;
    }
}
