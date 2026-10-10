// Native diagnostic. Timer handles stay valid until their rearming call exits.
#include <atomic>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <gnu/libc-version.h>
#include <linux/futex.h>
#include <pthread.h>
#include <signal.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

using U = unsigned long long;
constexpr int CASES=30, SLOTS=4;
static_assert(std::atomic<int>::is_always_lock_free);
static_assert(sizeof(std::atomic<int>)==sizeof(int));
static std::atomic<int> errors{0};
static U now() {
    timespec ts{};
    if (clock_gettime(CLOCK_MONOTONIC,&ts)) std::abort();
    return U(ts.tv_sec)*1000000000ULL+ts.tv_nsec;
}
static void pause_ns(long ns) {
    timespec ts{0,ns};
    while (nanosleep(&ts,&ts) && errno==EINTR) {}
}
static void require(bool good,const char *what) {
    if (!good) {
        std::printf("PX1_FAILURE what=%s errno=%d\n",what,errno);
        std::fflush(stdout);
        std::exit(1);
    }
}
struct Invocation {
    std::atomic<int> ready{0},done{0};
    int tid=0,before_tag=0,after_tag=0;
};
struct State {
    int policy=0,tag=0;
    timer_t timer{};
    pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
    std::atomic<int> gate{0},stopping{0},entered{0},completed{0},stop_ready{0};
    Invocation calls[SLOTS];
    int checked_allow=-1,stop_after_gate=-1,attempted=0,skipped=0,rearm_rc=0,rearm_errno=0;
    U rearm_ns=0;
    int stop_tid=0,stop_contended=0;
    U stop_wait_ns=0,stop_action_ns=0,stop_action_end_ns=0;
};
static State states[CASES]; // Retained through exit, including any delayed dispatch.
static void callback(sigval value) {
    auto *p=static_cast<State *>(value.sival_ptr);
    int slot=p->entered.fetch_add(1,std::memory_order_acq_rel);
    if (slot>=SLOTS) {
        errors.fetch_add(1);
        p->completed.fetch_add(1);
        return;
    }
    auto& s=p->calls[slot];
    s.tid=static_cast<int>(syscall(SYS_gettid));
    s.before_tag=p->tag;
    if (!slot && p->policy==4 && pthread_mutex_lock(&p->lock)) std::abort();
    if (!slot && p->policy!=3)
        p->checked_allow=int(!p->stopping.load(std::memory_order_acquire));
    s.ready.store(1,std::memory_order_release);
    if (!slot) {
        while (!p->gate.load(std::memory_order_acquire)) {
            long rc=syscall(SYS_futex,&p->gate,FUTEX_WAIT_PRIVATE,0,nullptr,nullptr,0);
            if (rc && errno!=EINTR && errno!=EAGAIN) errors.fetch_add(1);
        }
        p->stop_after_gate=p->stopping.load(std::memory_order_acquire);
        if (p->policy==3) {
            if (pthread_mutex_lock(&p->lock)) std::abort();
            p->checked_allow=int(!p->stopping.load(std::memory_order_acquire));
        }
        if (p->checked_allow) {
            p->attempted=1;
            itimerspec spec{};
            spec.it_value.tv_nsec=200000000;
            U start=now();
            p->rearm_rc=timer_settime(p->timer,0,&spec,nullptr);
            p->rearm_errno=p->rearm_rc ? errno : 0;
            p->rearm_ns=now()-start;
            if (p->rearm_rc) errors.fetch_add(1);
        } else p->skipped=1;
        if (p->policy>=3 && pthread_mutex_unlock(&p->lock)) std::abort();
    }
    s.after_tag=p->tag;
    if (s.before_tag!=s.after_tag) errors.fetch_add(1);
    p->completed.fetch_add(1,std::memory_order_release);
    s.done.store(1,std::memory_order_release); // Last invocation-state access.
}
static void await_ready(Invocation& s) {
    U deadline=now()+1000000000ULL;
    while (!s.ready.load(std::memory_order_acquire) && now()<deadline) pause_ns(50000);
    require(s.ready.load(std::memory_order_acquire)==1,"callback-ready");
}
static bool blocked_at(int tid,const void *word) {
    char path[96],line[1024];
    std::snprintf(path,sizeof(path),"/proc/self/task/%d/stat",tid);
    FILE *f=std::fopen(path,"r");
    if (!f) return false;
    bool read=std::fgets(line,sizeof(line),f)!=nullptr;
    std::fclose(f);
    char *end=read ? std::strrchr(line,')') : nullptr;
    if (!end || end[2]!='S') return false;
    std::snprintf(path,sizeof(path),"/proc/self/task/%d/syscall",tid);
    f=std::fopen(path,"r");
    if (!f) return false;
    long number=-1;
    unsigned long address=0,operation=0;
    int n=std::fscanf(f,"%ld %lx %lx",&number,&address,&operation);
    std::fclose(f);
    return n==3 && number==SYS_futex &&
        (operation==FUTEX_WAIT_PRIVATE || operation==FUTEX_WAIT_BITSET_PRIVATE) &&
        address==reinterpret_cast<unsigned long>(word);
}
static bool blocked(State& p) { return blocked_at(p.calls[0].tid,&p.gate); }
static void *stopper(void *arg) {
    auto *p=static_cast<State *>(arg);
    p->stop_tid=static_cast<int>(syscall(SYS_gettid));
    U start=now();
    p->stop_ready.store(1,std::memory_order_release);
    require(pthread_mutex_lock(&p->lock)==0,"contended-stop-lock");
    p->stop_wait_ns=now()-start;
    p->stopping.store(1,std::memory_order_release);
    itimerspec zero{};
    require(timer_settime(p->timer,0,&zero,nullptr)==0,"contended-stop-disarm");
    require(pthread_mutex_unlock(&p->lock)==0,"contended-stop-unlock");
    p->stop_action_end_ns=now();
    p->stop_action_ns=p->stop_action_end_ns-start;
    return nullptr;
}
static bool gone(int tid) {
    char path[96];
    std::snprintf(path,sizeof(path),"/proc/self/task/%d",tid);
    if (!access(path,F_OK)) return false;
    require(errno==ENOENT,"task-existence");
    return true;
}
static U await_exit(Invocation& s) {
    U deadline=now()+1000000000ULL;
    while ((!s.done.load(std::memory_order_acquire) || !gone(s.tid)) && now()<deadline)
        pause_ns(50000);
    require(s.done.load(std::memory_order_acquire) && gone(s.tid),"callback-thread-exit");
    return now();
}
static void release(State& p) {
    p.gate.store(1,std::memory_order_release);
    require(syscall(SYS_futex,&p.gate,FUTEX_WAKE_PRIVATE,1,nullptr,nullptr,0)>=0,"release-gate");
}
static U remaining(State& p) {
    itimerspec value{};
    require(timer_gettime(p.timer,&value)==0,"timer-state");
    return U(value.it_value.tv_sec)*1000000000ULL+value.it_value.tv_nsec;
}
int main() {
    setvbuf(stdout,nullptr,_IONBF,0);
    std::printf("PX1_RUNTIME glibc=%s\n",gnu_get_libc_version());
    int deleted=0,total_entered=0,total_completed=0;
    for (int index=0;index<CASES;++index) {
        auto& p=states[index];
        p.policy=index/6;
        p.tag=0x12340000+index;
        sigevent event{};
        event.sigev_notify=SIGEV_THREAD;
        event.sigev_notify_function=callback;
        event.sigev_value.sival_ptr=&p;
        require(timer_create(CLOCK_MONOTONIC,&event,&p.timer)==0,"timer-create");
        itimerspec spec{};
        spec.it_value.tv_nsec=1000000;
        require(timer_settime(p.timer,0,&spec,nullptr)==0,"initial-arm");
        await_ready(p.calls[0]);
        U deadline=now()+1000000000ULL;
        while (!blocked(p) && now()<deadline) pause_ns(50000);
        require(blocked(p),"initial-callback-sleeping-at-gate");
        U first_exit=0;
        if (p.policy==1) {
            pause_ns(5000000);
            release(p);
            first_exit=await_exit(p.calls[0]);
        }
        U action_end=0,action_ns=0;
        if (p.policy==4) {
            pthread_t worker{};
            require(pthread_create(&worker,nullptr,stopper,&p)==0,"stop-thread-create");
            deadline=now()+1000000000ULL;
            while ((!p.stop_ready.load(std::memory_order_acquire) ||
                    !blocked_at(p.stop_tid,&p.lock)) && now()<deadline) pause_ns(50000);
            require(p.stop_ready.load(std::memory_order_acquire) && blocked_at(p.stop_tid,&p.lock),
                    "stop-thread-blocked-at-held-mutex");
            p.stop_contended=1;
            pause_ns(5000000);
            release(p);
            require(pthread_join(worker,nullptr)==0,"stop-thread-join");
            action_end=p.stop_action_end_ns;
            action_ns=p.stop_action_ns;
            first_exit=await_exit(p.calls[0]);
        } else {
            U start=now();
            if (p.policy==3) require(pthread_mutex_lock(&p.lock)==0,"stop-lock");
            if (p.policy>=2) p.stopping.store(1,std::memory_order_release);
            itimerspec zero{};
            require(timer_settime(p.timer,0,&zero,nullptr)==0,"stop-disarm");
            if (p.policy==3) require(pthread_mutex_unlock(&p.lock)==0,"stop-unlock");
            action_end=now();
            action_ns=action_end-start;
        }
        U after_action_remaining=remaining(p);
        int blocked_after_action=(p.policy==1 || p.policy==4) ? 0 : int(blocked(p));
        if (p.policy!=1 && p.policy!=4) {
            pause_ns(5000000);
            require(blocked(p),"callback-still-blocked-after-stop");
            release(p);
            first_exit=await_exit(p.calls[0]);
        }
        U after_first_remaining=remaining(p);
        U observation_start=now();
        pause_ns(250000000);
        U observation_ns=now()-observation_start;
        int entered=p.entered.load(std::memory_order_acquire);
        require(entered>=1 && entered<=2,"one-rearm-at-most-one-second-callback");
        for (int slot=0;slot<entered;++slot) await_exit(p.calls[slot]);
        int completed=p.completed.load(std::memory_order_acquire),retained=0,exited=0;
        for (int slot=0;slot<entered;++slot) {
            auto& s=p.calls[slot];
            require(s.before_tag==p.tag && s.after_tag==p.tag,"retained-callback-tag");
            ++retained;
            exited+=int(gone(s.tid));
        }
        U after_window_remaining=remaining(p);
        require(timer_delete(p.timer)==0,"final-timer-delete");
        ++deleted;
        total_entered+=entered;
        total_completed+=completed;
        require(completed==entered && exited==entered && errors.load()==0,"observed-call-drain");
        std::printf("PX1_REARM index=%d policy=%d first_tid=%d second_tid=%d initial_blocked=1 "
                    "blocked_after_action=%d checked_allow=%d stop_after_gate=%d attempted=%d skipped=%d "
                    "rearm_rc=%d rearm_errno=%d entered=%d completed=%d retained=%d exited=%d "
                    "first_before_tag=%d first_after_tag=%d second_before_tag=%d second_after_tag=%d "
                    "after_action_remaining_ns=%llu after_first_remaining_ns=%llu after_window_remaining_ns=%llu "
                    "action_ns=%llu rearm_ns=%llu first_exit_after_action_ns=%lld observation_ns=%llu "
                    "stop_tid=%d stop_contended=%d stop_wait_ns=%llu timer_deleted=1 error=%d\n",
                    index,p.policy,p.calls[0].tid,p.calls[1].tid,blocked_after_action,
                    p.checked_allow,p.stop_after_gate,p.attempted,p.skipped,p.rearm_rc,p.rearm_errno,
                    entered,completed,retained,exited,p.calls[0].before_tag,p.calls[0].after_tag,
                    p.calls[1].before_tag,p.calls[1].after_tag,after_action_remaining,after_first_remaining,
                    after_window_remaining,action_ns,p.rearm_ns,
                    static_cast<long long>(first_exit)-static_cast<long long>(action_end),observation_ns,
                    p.stop_tid,p.stop_contended,p.stop_wait_ns,errors.load());
    }
    require(deleted==CASES && errors.load()==0,"final-counts");
    std::printf("PX1_RESULT cases=%d entries=%d completions=%d timers_deleted=%d error=%d\n",
                CASES,total_entered,total_completed,deleted,errors.load());
}
