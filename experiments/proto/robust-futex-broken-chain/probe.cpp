// SPDX-License-Identifier: GPL-2.0
// Native diagnostic: one inaccessible node interrupts robust exit cleanup.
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
#include <sstream>
#include <cstdio>
#include <cstdint>
#include <cstddef>
#include <cerrno>
#include <stdexcept>
#include <new>

struct Node { robust_list link{}; std::atomic<uint32_t> word{0}; };
struct Shared {
    robust_list_head head{};
    std::atomic<int> failure{0};
    std::atomic<uint64_t> exit_start{0}, change_ns{0};
    alignas(4096) Node first{};
    alignas(4096) Node second{};
};
static_assert(offsetof(Shared,first)==4096 && offsetof(Shared,second)==8192 &&
              sizeof(Shared)==12288 && offsetof(Node,word)==8 &&
              sizeof(std::atomic<uint32_t>)==4 && std::atomic<uint32_t>::is_always_lock_free &&
              std::atomic<uint64_t>::is_always_lock_free,"native page-separated atomics required");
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
static bool byte_io(int fd, bool writing,char *value=nullptr) {
    char c=1; long result;
    if(!value) value=&c;
    do { result=syscall(writing ? SYS_write : SYS_read,fd,value,1); } while(result<0 && errno==EINTR);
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
static bool permissions(int task, const void *address,const char *wanted) {
    std::ifstream f("/proc/"+std::to_string(task)+"/maps");
    std::string line;
    while(std::getline(f,line)) {
        std::istringstream in(line); std::string range,perms;
        if(!(in>>range>>perms)) continue;
        auto dash=range.find('-'); if(dash==std::string::npos) continue;
        uintptr_t lo=std::stoull(range.substr(0,dash),nullptr,16);
        uintptr_t hi=std::stoull(range.substr(dash+1),nullptr,16);
        uintptr_t ptr=reinterpret_cast<uintptr_t>(address);
        if(lo<=ptr && ptr<hi) return perms.substr(0,3)==wanted;
    }
    return false;
}
struct Owner {
    Shared &memory;
    const unsigned policy;
    int ready[2]{-1,-1}, release[2]{-1,-1};
    pid_t pid=-1, tid=0;
    int child_read_fd=-1;
    uint32_t held=0;
    explicit Owner(Shared &m,unsigned scenario):memory(m),policy(scenario) { }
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
            memory.first.word.store(policy==5 ? 0U : owner|FUTEX_WAITERS);
            memory.second.word.store(owner|FUTEX_WAITERS);
            memory.head.list.next=&memory.first.link;
            memory.head.futex_offset=offsetof(Node,word);
            memory.head.list_op_pending=policy==4 ? &memory.second.link : nullptr;
            memory.first.link.next=&memory.second.link;
            memory.second.link.next=&memory.head.list;
            if(syscall(SYS_set_robust_list,&memory.head,sizeof(memory.head))<0)
                memory.failure.store(errno,std::memory_order_release);
            if(!byte_io(ready[1],true) || memory.failure.load()) syscall(SYS_exit,91);
            for(;;) {
                char command=0;
                if(!byte_io(release[0],false,&command)) syscall(SYS_exit,92);
                if(command==1) {
                    const uint64_t start=now_ns();
                    if(policy==3) memory.head.list.next=&memory.second.link;
                    if(policy!=0) {
                        const int prot=policy==2 || policy==5 ? PROT_READ : PROT_NONE;
                        if(mprotect(&memory.first,4096,prot)<0) memory.failure.store(errno);
                    }
                    memory.change_ns.store(now_ns()-start);
                    if(!byte_io(ready[1],true) || memory.failure.load()) syscall(SYS_exit,93);
                } else if(command==2) {
                    memory.exit_start.store(now_ns(),std::memory_order_release);
                    syscall(SYS_exit,0); __builtin_unreachable();
                } else syscall(SYS_exit,94);
            }
        }
        tid=pid; held=uint32_t(tid)|FUTEX_WAITERS;
        close(ready[1]); ready[1]=-1;
        require(byte_io(ready[0],false) && memory.failure.load(std::memory_order_acquire)==0,
                "owner registration failed");
        child_read_fd=release[0];
        close(release[0]); release[0]=-1;
        robust_list_head *registered=nullptr; size_t length=0;
        require(syscall(SYS_get_robust_list,tid,&registered,&length)==0 &&
                registered==&memory.head && length==sizeof(memory.head),"registered head differs");
        confirm_blocked();
    }
    void confirm_blocked() {
        const uint64_t deadline=now_ns()+200000000;
        while(now_ns()<deadline) {
            if(asleep(tid,SYS_read,uintptr_t(child_read_fd))) return;
            std::this_thread::yield();
        }
        throw std::runtime_error("owner not observed blocked in command read");
    }
    void change() {
        char command=1;
        require(byte_io(release[1],true,&command) && byte_io(ready[0],false),"change not acknowledged");
        require(memory.failure.load()==0,"owner protection failed");
        confirm_blocked();
        const char *first_prot=policy==0 ? "rw-" : policy==2 || policy==5 ? "r--" : "---";
        require(permissions(tid,&memory.first,first_prot) && permissions(tid,&memory.head,"rw-") &&
                permissions(tid,&memory.second,"rw-") &&
                permissions(int(getpid()),&memory.first,"rw-"),"owner or parent permissions differ");
    }
    void exit_and_reap() {
        char command=2;
        require(byte_io(release[1],true,&command),"owner release failed");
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
    Owner owner(m,policy),reference_owner(r,policy);
    // Both forks precede threads; previous cases have joined all waiters.
    owner.start(); reference_owner.start();
    Waiter candidate(m.second.word,owner.held),reference(r.second.word,reference_owner.held);
    candidate.confirm_sleep(); reference.confirm_sleep();
    const uint32_t first_before=m.first.word.load();
    require(first_before==(policy==5 ? 0U : owner.held),"first initial word differs");
    owner.change();
    candidate.confirm_sleep(); reference.confirm_sleep();
    require(m.first.word.load()==first_before && m.second.word.load()==owner.held &&
            m.head.list.next==(policy==3 ? &m.second.link : &m.first.link) &&
            m.head.list_op_pending==(policy==4 ? &m.second.link : nullptr) &&
            m.head.futex_offset==8,"state before exit differs");
    owner.exit_and_reap();
    const uint32_t dead=FUTEX_WAITERS|FUTEX_OWNER_DIED;
    const bool delivered=policy==0 || policy==3 || policy==5;
    const uint32_t first_after=m.first.word.load(),second_after=m.second.word.load();
    require(first_after==(policy==0 ? dead : first_before) &&
            second_after==(delivered ? dead : owner.held),"owner-death state differs");
    uint64_t quiet_ns=0,repair_ns=0;
    long repair=0;
    if(!delivered) {
        const uint64_t start=now_ns();
        candidate.confirm_sleep(); pause_5ms(); candidate.confirm_sleep();
        quiet_ns=now_ns()-start;
        const uint64_t drain_start=now_ns();
        repair=wake(m.second.word); require(repair==1,"manual drain missed later waiter");
        candidate.success(); repair_ns=candidate.end_ns-drain_start;
    } else candidate.success();
    require(candidate.resumed==second_after,"saved second word read differs");
    reference_owner.exit_and_reap(); reference.success();
    require(r.first.word.load()==(policy==5 ? 0U : dead) && r.second.word.load()==dead &&
            reference.resumed==dead,"unmodified reference differs");
    require(wake(m.first.word)==0 && wake(m.second.word)==0 &&
            wake(r.first.word)==0 && wake(r.second.word)==0 && live_waiters.load()==0,
            "registration survived joins");
    const uint64_t natural_ns=delivered ? candidate.end_ns-m.exit_start.load() : 0;
    const uint64_t reference_ns=reference.end_ns-r.exit_start.load();
    std::printf("PX1_CHAIN index=%u policy=%u held=%u first_before=%u first_after=%u second_after=%u first_protection=%u bypass=%u pending_second=%u second_dead=%u manual_wake=%ld change_ns=%llu natural_return_ns=%llu quiet_ns=%llu repair_ns=%llu reference_return_ns=%llu owner_maps_checked=1 parent_rw_checked=1 head_checked=1 owner_sleep_checked=1 reference_second_dead=1 owners_reaped=2 threads_joined=2 live_waiters=0 error=0\n",
                index,policy,owner.held,first_before,first_after,second_after,
                policy==0 ? 2U : policy==2 || policy==5 ? 1U : 0U,unsigned(policy==3),unsigned(policy==4),
                unsigned(delivered),repair,(unsigned long long)m.change_ns.load(),
                (unsigned long long)natural_ns,(unsigned long long)quiet_ns,(unsigned long long)repair_ns,
                (unsigned long long)reference_ns);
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
