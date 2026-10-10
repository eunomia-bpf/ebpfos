// SPDX-License-Identifier: GPL-2.0
// Native diagnostic: reversing requeue into an occupied destination.
#include <linux/futex.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <time.h>
#include <atomic>
#include <thread>
#include <fstream>
#include <string>
#include <memory>
#include <cstdio>
#include <cstdint>
#include <cerrno>
#include <climits>
#include <stdexcept>

struct Word { std::atomic<uint32_t> value{7}; };
static_assert(sizeof(Word) == 4 && std::atomic<uint32_t>::is_always_lock_free,
              "native atomic futex required");
static std::atomic<unsigned> live{0};
static void require(bool ok, const char *why) { if (!ok) throw std::runtime_error(why); }
static uint64_t now_ns() {
    timespec t{};
    require(clock_gettime(CLOCK_MONOTONIC, &t) == 0, "clock failed");
    return uint64_t(t.tv_sec) * 1000000000 + t.tv_nsec;
}
static void pause_5ms() {
    timespec t{0,5000000};
    while (nanosleep(&t,&t) < 0) require(errno == EINTR, "pause failed");
}
static long wake(Word &w, uint32_t mask, int count = INT_MAX) {
    return syscall(SYS_futex, &w.value, FUTEX_WAKE_BITSET_PRIVATE,
                   count, nullptr, nullptr, mask);
}
static long requeue(Word &from, Word &to, unsigned count) {
    return syscall(SYS_futex, &from.value, FUTEX_CMP_REQUEUE_PRIVATE,
                   0, static_cast<unsigned long>(count), &to.value, 7);
}
struct Waiter {
    Word &argument;
    Word **keys;
    const unsigned id;
    const uint32_t mask;
    std::atomic<int> tid{0};
    std::atomic<bool> returned{false};
    long result = -1;
    int error = 0;
    uint32_t value = 0;
    uint64_t end_ns = 0;
    std::thread thread;
    Waiter(Word &w, Word **all_keys, unsigned number)
        : argument(w), keys(all_keys), id(number), mask(1U << (number-1)), thread([this] {
        live.fetch_add(1);
        uint64_t deadline = now_ns() + 1000000000;
        const timespec absolute{time_t(deadline/1000000000), long(deadline%1000000000)};
        tid.store(int(syscall(SYS_gettid)),std::memory_order_release);
        errno = 0;
        result = syscall(SYS_futex, &argument.value, FUTEX_WAIT_BITSET_PRIVATE,
                         7, &absolute, nullptr, mask);
        error = result < 0 ? errno : 0;
        value = argument.value.load(std::memory_order_acquire);
        end_ns = now_ns();
        live.fetch_sub(1);
        returned.store(true,std::memory_order_release);
    }) { }
    void join() { if (thread.joinable()) thread.join(); }
    ~Waiter() {
        if (thread.joinable()) {
            for (unsigned i=0;i<3;++i) wake(*keys[i],FUTEX_BITSET_MATCH_ANY);
            join(); // Absolute deadline bounds cleanup if a wake preceded enqueue.
        }
    }
    void confirm_sleep() {
        uint64_t deadline = now_ns()+200000000;
        while (now_ns()<deadline && !returned.load(std::memory_order_acquire)) {
            int task = tid.load(std::memory_order_acquire);
            if (!task) { std::this_thread::yield(); continue; }
            std::string base = "/proc/self/task/"+std::to_string(task)+"/";
            std::string state,channel;
            { std::ifstream f(base+"stat"); std::getline(f,state); }
            long call=-1; unsigned long long args[6]{};
            { std::ifstream f(base+"syscall"); f >> call;
              for (auto &a:args) f >> std::hex >> a; }
            { std::ifstream f(base+"wchan"); f >> channel; }
            auto end=state.rfind(')');
            if (end!=std::string::npos && end+2<state.size() && state[end+2]=='S' &&
                call==SYS_futex && args[0]==reinterpret_cast<uintptr_t>(&argument.value) &&
                args[1]==FUTEX_WAIT_BITSET_PRIVATE && args[2]==7 && uint32_t(args[5])==mask &&
                channel.find("futex")!=std::string::npos) return;
            std::this_thread::yield();
        }
        throw std::runtime_error("waiter not observed asleep with captured arguments");
    }
    void success() { join(); require(result==0 && error==0 && value==7,"wait failed or word changed"); }
};
using Group = std::unique_ptr<Waiter>[3];
static void enroll(Group &g, Word **keys, bool empty_destination) {
    for (unsigned i=0;i<3;++i) {
        Word &word = *keys[i<2 ? 0 : (empty_destination ? 2 : 1)];
        g[i]=std::make_unique<Waiter>(word,keys,i+1);
        g[i]->confirm_sleep(); // Establish enrollment before the next thread starts.
    }
}
static unsigned first_return(Group &g) {
    uint64_t deadline=now_ns()+200000000;
    while (now_ns()<deadline) {
        unsigned first=0,count=0;
        for (auto &w:g) if (w->returned.load(std::memory_order_acquire)) { first=w->id; ++count; }
        require(count<=1,"one wake returned multiple tasks");
        if (count==1) return first;
        std::this_thread::yield();
    }
    throw std::runtime_error("single wake did not return a waiter");
}
// No arrivals after enrollment: each distinct bit identifies one registration.
// The first returned task was woken on key 0; locate and drain each other task.
static void locate_and_drain(Group &g, Word **keys, unsigned first, unsigned *locations) {
    locations[first-1]=0;
    g[first-1]->success();
    for (unsigned i=0;i<3;++i) {
        if (i==first-1) continue;
        g[i]->confirm_sleep();
        unsigned matched=0;
        for (unsigned key=0;key<3;++key) {
            long count=wake(*keys[key],g[i]->mask,1);
            require(count==0 || count==1,"selective wake failed");
            if (count==1) { locations[i]=key; ++matched; }
        }
        require(matched==1,"registration not found exactly once");
        g[i]->success();
    }
    for (unsigned key=0;key<3;++key)
        require(wake(*keys[key],FUTEX_BITSET_MATCH_ANY)==0,"registration survived joins");
}
static void run_case(unsigned index, unsigned policy, unsigned slot, Word *words) {
    Word *keys[3]{&words[0],&words[1+slot*127],&words[1022]};
    Word reference[3]; Word *refkeys[3]{&reference[0],&reference[1],&reference[2]};
    Group candidate,oracle;
    enroll(candidate,keys,policy==3); enroll(oracle,refkeys,false);
    long forward=0,reverse=0;
    uint64_t forward_ns=0,reverse_ns=0;
    if (policy) {
        uint64_t start=now_ns();
        forward=requeue(*keys[0],*keys[1],1); forward_ns=now_ns()-start;
        require(forward==1,"forward did not move one registration");
        start=now_ns();
        reverse=requeue(*keys[1],*keys[0],policy==2 ? 2 : 1); reverse_ns=now_ns()-start;
        require(reverse==(policy==2 ? 2 : 1),"reverse count unexpected");
    }
    uint64_t quiet_start=now_ns();
    for (auto &w:candidate) w->confirm_sleep();
    pause_5ms();
    for (auto &w:candidate) w->confirm_sleep();
    for (auto &w:oracle) w->confirm_sleep();
    uint64_t quiet_ns=now_ns()-quiet_start;
    for (unsigned key=0;key<3;++key)
        require(wake(*keys[key],8)==0 && wake(*refkeys[key],8)==0,"unmatched mask woke a task");
    uint64_t start=now_ns();
    require(wake(*keys[0],FUTEX_BITSET_MATCH_ANY,1)==1,"source single wake failed");
    uint64_t wake_ns=now_ns()-start;
    unsigned first=first_return(candidate);
    uint64_t return_ns=candidate[first-1]->end_ns-start;
    for (auto &w:candidate) if (w->id!=first) w->confirm_sleep();
    start=now_ns();
    require(wake(*refkeys[0],FUTEX_BITSET_MATCH_ANY,1)==1,"reference single wake failed");
    unsigned ref_first=first_return(oracle);
    uint64_t ref_return_ns=oracle[ref_first-1]->end_ns-start;
    require(ref_first==1,"reference enrollment did not select waiter 1");
    unsigned location[3]{},ref_location[3]{};
    locate_and_drain(candidate,keys,first,location);
    locate_and_drain(oracle,refkeys,ref_first,ref_location);
    require(ref_location[0]==0 && ref_location[1]==0 && ref_location[2]==1,"reference membership changed");
    bool membership=location[0]==0 && location[1]==0 && location[2]==(policy==3 ? 2U : 1U);
    if (policy==0 || policy==3) require(membership,"untouched or empty-destination membership changed");
    if (policy==1) require(membership || (location[0]==1 && location[1]==0 && location[2]==0),
                          "partial reverse produced an unclassified membership");
    if (policy==2) require(location[0]==0 && location[1]==0 && location[2]==0,
                          "whole-destination reverse did not move its resident");
    require(policy!=0 || first==ref_first,"untouched next recipient changed");
    require(live.load()==0,"live waiters after joins");
    for (unsigned key=0;key<3;++key)
        require(keys[key]->value.load()==7 && refkeys[key]->value.load()==7,"word changed");
    std::printf("PX1_PARTIAL index=%u policy=%u slot=%u target_offset=%u forward=%ld reverse=%ld candidate_first=%u reference_first=%u candidate1_key=%u candidate2_key=%u candidate3_key=%u membership_restored=%u next_restored=%u values_retained=1 final_value=7 unmatched_wake=0 forward_ns=%llu reverse_ns=%llu quiet_ns=%llu wake_ns=%llu return_ns=%llu reference_return_ns=%llu threads_joined=6 live_waiters=0 error=0\n",
                index,policy,slot,(1+slot*127)*unsigned(sizeof(Word)),forward,reverse,first,ref_first,
                location[0],location[1],location[2],unsigned(membership),unsigned(first==ref_first),
                (unsigned long long)forward_ns,(unsigned long long)reverse_ns,(unsigned long long)quiet_ns,
                (unsigned long long)wake_ns,(unsigned long long)return_ns,(unsigned long long)ref_return_ns);
    std::fflush(stdout);
}
int main() {
    unsigned cases=0;
    try {
        alignas(4096) Word words[1024];
        for (unsigned policy=0;policy<4;++policy)
            for (unsigned slot=0;slot<8;++slot) { run_case(cases,policy,slot,words); ++cases; }
        std::printf("PX1_RESULT cases=%u expected_cases=32 threads_joined=%u live_waiters=%u error=0\n",
                    cases,cases*6,live.load()); return 0;
    } catch (const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n",e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=32 error=1\n",cases); return 1;
    }
}
