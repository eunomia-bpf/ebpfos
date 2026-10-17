// Native diagnostic; every case's state stays allocated through process exit.
#include <atomic>
#include <cerrno>
#include <climits>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <gnu/libc-version.h>
#include <linux/futex.h>
#include <signal.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

using U = unsigned long long;
static_assert(std::atomic<int>::is_always_lock_free);
static_assert(sizeof(std::atomic<int>) == sizeof(int));
constexpr int CASES = 24, SLOTS = 64;
static std::atomic<int> errors{0};
static U now() {
    timespec ts{};
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) std::abort();
    return U(ts.tv_sec)*1000000000ULL + ts.tv_nsec;
}
static void pause_ns(long ns) {
    timespec ts{0, ns};
    while (nanosleep(&ts, &ts) && errno == EINTR) {}
}
static void require(bool condition, const char *what) {
    if (!condition) {
        std::printf("PX1_FAILURE what=%s errno=%d\n", what, errno);
        std::fflush(stdout);
        std::exit(1);
    }
}
struct Invocation {
    std::atomic<int> ready{0}, done{0}, release_one{0};
    int tid=0, before_version=0, after_version=0, before_tag=0, after_tag=0;
    U entry_ns=0, finish_ns=0, exit_observed_ns=0;
};
struct State {
    int index=0, policy=0, tag=0;
    std::atomic<int> entered{0}, completed{0}, drain{0}, wake_sequence{0};
    Invocation calls[SLOTS];
    int target=0, initial_count=0, action_count=0, held_count=0;
    int blocked_after_action=0, blocked_after_hold=0, remaining_after_one=0;
    U setup_ns=0, action_end_ns=0, action_ns=0, hold_check_ns=0;
    U release_ns=0, first_release_ns=0, first_exit_ns=0;
};
static State states[CASES];
static void callback(sigval value) {
    auto *p = static_cast<State *>(value.sival_ptr);
    int slot = p->entered.fetch_add(1, std::memory_order_acq_rel);
    if (slot >= SLOTS) {
        errors.fetch_add(1);
        p->completed.fetch_add(1);
        return;
    }
    auto& s = p->calls[slot];
    s.tid = static_cast<int>(syscall(SYS_gettid));
    s.before_version = 1;
    s.before_tag = p->tag;
    s.entry_ns = now();
    s.ready.store(1, std::memory_order_release);
    for (;;) {
        int observed=p->wake_sequence.load(std::memory_order_acquire);
        if (p->drain.load(std::memory_order_acquire) ||
            s.release_one.load(std::memory_order_acquire)) break;
        long rc = syscall(SYS_futex, &p->wake_sequence, FUTEX_WAIT_PRIVATE, observed,
                          nullptr, nullptr, 0);
        if (rc && errno != EINTR && errno != EAGAIN) errors.fetch_add(1);
    }
    s.after_version = 1;
    s.after_tag = p->tag;
    if (s.before_tag != s.after_tag) errors.fetch_add(1);
    s.finish_ns = now();
    p->completed.fetch_add(1, std::memory_order_release);
    s.done.store(1, std::memory_order_release); // Final access to invocation state.
}
static void wake(State& p) {
    p.wake_sequence.fetch_add(1, std::memory_order_release);
    require(syscall(SYS_futex, &p.wake_sequence, FUTEX_WAKE_PRIVATE, INT_MAX, nullptr, nullptr, 0) >= 0,
            "wake-callbacks");
}
static bool blocked(State& p, Invocation& s) {
    if (!s.ready.load(std::memory_order_acquire)) return false;
    char path[96], line[1024];
    std::snprintf(path, sizeof(path), "/proc/self/task/%d/stat", s.tid);
    FILE *f = std::fopen(path, "r");
    if (!f) return false;
    bool read = std::fgets(line, sizeof(line), f) != nullptr;
    std::fclose(f);
    char *end = read ? std::strrchr(line, ')') : nullptr;
    if (!end || end[2] != 'S') return false;
    std::snprintf(path, sizeof(path), "/proc/self/task/%d/syscall", s.tid);
    f = std::fopen(path, "r");
    if (!f) return false;
    long number=-1;
    unsigned long address=0, op=0;
    int count = std::fscanf(f, "%ld %lx %lx", &number, &address, &op);
    std::fclose(f);
    return count == 3 && number == SYS_futex &&
        address == reinterpret_cast<unsigned long>(&p.wake_sequence) && op == FUTEX_WAIT_PRIVATE;
}
static int count(State& p) {
    int n = p.entered.load(std::memory_order_acquire);
    require(n <= SLOTS, "invocation-capacity");
    return n;
}
static int await_blocked(State& p, int begin, int end) {
    U deadline = now()+1000000000ULL;
    for (int i=begin; i<end; ++i) {
        while (!blocked(p, p.calls[i]) && now()<deadline) pause_ns(50000);
        require(blocked(p, p.calls[i]), "callback-sleeping-at-registration-gate");
    }
    return end-begin;
}
static bool gone(int tid) {
    char path[96];
    std::snprintf(path, sizeof(path), "/proc/self/task/%d", tid);
    if (!access(path, F_OK)) return false;
    require(errno == ENOENT, "task-existence");
    return true;
}
static U await_exit(Invocation& s) {
    U deadline = now()+1000000000ULL;
    while ((!s.done.load(std::memory_order_acquire) || !gone(s.tid)) && now()<deadline)
        pause_ns(50000);
    require(s.done.load(std::memory_order_acquire) && gone(s.tid), "callback-task-exit");
    if (!s.exit_observed_ns) s.exit_observed_ns=now();
    return s.exit_observed_ns;
}
int main() {
    setvbuf(stdout, nullptr, _IONBF, 0);
    std::printf("PX1_RUNTIME glibc=%s\n", gnu_get_libc_version());
    int deleted=0;
    for (int index=0; index<CASES; ++index) {
        auto& p=states[index];
        p.index=index;
        p.policy=index/6;
        p.tag=0x12340000+index;
        p.target=p.policy ? 3 : 1;
        sigevent event{};
        event.sigev_notify=SIGEV_THREAD;
        event.sigev_notify_function=callback;
        event.sigev_value.sival_ptr=&p;
        timer_t timer{};
        U setup_start=now();
        require(timer_create(CLOCK_MONOTONIC, &event, &timer) == 0, "timer-create");
        itimerspec spec{};
        spec.it_value.tv_nsec=1000000;
        spec.it_interval.tv_nsec=p.policy ? 10000000 : 0;
        require(timer_settime(timer, 0, &spec, nullptr) == 0, "timer-arm");
        p.setup_ns=now()-setup_start;
        U deadline=now()+1000000000ULL;
        while (count(p)<p.target && now()<deadline) pause_ns(50000);
        require(count(p)>=p.target, "target-invocations-arrived");
        p.initial_count=count(p);
        await_blocked(p, 0, p.initial_count);
        U action_start=now();
        if (p.policy == 2) {
            itimerspec zero{};
            require(timer_settime(timer, 0, &zero, nullptr) == 0, "timer-disarm");
        } else {
            require(timer_delete(timer) == 0, "timer-delete");
            ++deleted;
        }
        p.action_end_ns=now();
        p.action_ns=p.action_end_ns-action_start;
        p.action_count=count(p);
        p.blocked_after_action=await_blocked(p, 0, p.action_count);
        pause_ns(5000000);
        p.held_count=count(p);
        p.blocked_after_hold=await_blocked(p, 0, p.held_count);
        p.hold_check_ns=now();
        if (p.policy == 3) {
            p.first_release_ns=now();
            p.calls[0].release_one.store(1, std::memory_order_release);
            wake(p);
            p.first_exit_ns=await_exit(p.calls[0]);
            pause_ns(5000000);
            p.remaining_after_one=await_blocked(p, 1, count(p));
            require(p.completed.load(std::memory_order_acquire) == 1 &&
                    p.remaining_after_one>=2, "one-completion-does-not-drain-others");
        }
        p.release_ns=now();
        p.drain.store(1, std::memory_order_release);
        wake(p);
        for (int i=0; i<count(p); ++i) await_exit(p.calls[i]);
        if (p.policy == 2) {
            require(timer_delete(timer) == 0, "disarmed-timer-delete");
            ++deleted;
        }
    }
    // A bounded observation window, never a proof of absence of future entries.
    // All case and invocation storage is static and remains allocated until exit.
    pause_ns(50000000);
    int total_entered=0, total_completed=0;
    for (int index=0; index<CASES; ++index) {
        auto& p=states[index];
        int n=count(p), late=0, retained=0;
        U last_exit=0;
        for (int i=0; i<n; ++i) {
            auto& s=p.calls[i];
            U exited=await_exit(s);
            if (exited>last_exit) last_exit=exited;
            late+=s.entry_ns>p.action_end_ns;
            bool correct=s.before_version==1 && s.after_version==1 &&
                s.before_tag==p.tag && s.after_tag==p.tag;
            require(correct, "retained-payload-fields");
            ++retained;
            if (i<p.held_count) for (int j=0; j<i; ++j)
                require(s.tid!=p.calls[j].tid, "distinct-overlapping-tasks");
            std::printf("PX1_CALLBACK index=%d slot=%d tid=%d before_version=%d after_version=%d "
                        "before_tag=%d after_tag=%d entered_after_action=%d done=%d thread_gone=%d "
                        "entry_after_action_ns=%lld finish_after_action_ns=%llu exit_after_action_ns=%llu\n",
                        index,i,s.tid,s.before_version,s.after_version,s.before_tag,s.after_tag,
                        int(s.entry_ns>p.action_end_ns),s.done.load(),int(gone(s.tid)),
                        static_cast<long long>(s.entry_ns)-static_cast<long long>(p.action_end_ns),
                        s.finish_ns-p.action_end_ns,exited-p.action_end_ns);
        }
        require(p.completed.load()==n, "all-observed-invocations-completed");
        total_entered+=n;
        total_completed+=p.completed.load();
        std::printf("PX1_PERIODIC index=%d policy=%d target=%d initial_count=%d action_count=%d "
                    "held_count=%d final_count=%d completed=%d retained=%d blocked_after_action=%d "
                    "blocked_after_hold=%d remaining_after_one=%d entered_after_action=%d "
                    "setup_ns=%llu action_ns=%llu hold_ns=%llu first_release_to_exit_ns=%llu "
                    "release_to_last_exit_ns=%llu action_to_last_exit_ns=%llu error=%d\n",
                    index,p.policy,p.target,p.initial_count,p.action_count,p.held_count,n,p.completed.load(),
                    retained,p.blocked_after_action,p.blocked_after_hold,p.remaining_after_one,late,
                    p.setup_ns,p.action_ns,p.hold_check_ns-p.action_end_ns,
                    p.policy==3 ? p.first_exit_ns-p.first_release_ns : 0,
                    last_exit-p.release_ns,last_exit-p.action_end_ns,errors.load());
    }
    require(errors.load()==0 && deleted==CASES, "final-errors-and-timer-deletions");
    std::printf("PX1_RESULT cases=%d entries=%d completions=%d timers_deleted=%d error=%d\n",
                CASES,total_entered,total_completed,deleted,errors.load());
}
