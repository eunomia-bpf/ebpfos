// SPDX-License-Identifier: GPL-2.0
// Native Linux diagnostic: requeued timed futex waits across signal restart.
#include <linux/futex.h>
#include <sys/syscall.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
#include <signal.h>
#include <time.h>
#include <atomic>
#include <fstream>
#include <string>
#include <cstdio>
#include <cstdint>
#include <cerrno>
#include <climits>
#include <new>
#include <stdexcept>
#include <system_error>

enum Policy { stop_continue, handled_signal, replay_relative, retry_new_deadline };
constexpr uint64_t duration_ns = 200000000, signal_delay_ns = 80000000;
static volatile sig_atomic_t caught_signal;
static void handler(int) { caught_signal = 1; }
static void require(bool ok, const char *why) {
    if (!ok) throw std::runtime_error(why);
}
static uint64_t now_ns() {
    timespec ts{};
    if (clock_gettime(CLOCK_MONOTONIC, &ts))
        throw std::system_error(errno, std::generic_category(), "clock_gettime");
    return uint64_t(ts.tv_sec) * 1000000000 + ts.tv_nsec;
}
static timespec as_time(uint64_t ns) {
    return {time_t(ns / 1000000000), long(ns % 1000000000)};
}
static void sleep_until(uint64_t ns) {
    timespec ts = as_time(ns);
    int ret;
    do { ret = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &ts, nullptr); } while (ret == EINTR);
    require(ret == 0, "clock_nanosleep failed");
}
struct alignas(64) Word { std::atomic<uint32_t> value{7}; };
static_assert(sizeof(std::atomic<uint32_t>) == 4 && std::atomic<uint32_t>::is_always_lock_free,
              "native shared futex word required");
struct Report {
    std::atomic<unsigned> attempt{0}, phase{0}; // phase 1: entered; 2: interrupted; 3: done; 4: failure.
    uint64_t begin_ns = 0, first_end_ns = 0, retry_begin_ns = 0, end_ns = 0;
    long first_result = 0, final_result = 0;
    int first_error = 0, final_error = 0, signal_seen = 0;
};
struct State {
    Word original, replacement, reference;
    Report candidate, oracle;
};
static_assert(sizeof(State) <= 4096, "state must fit shared mapping");
class Area {
    void *mapping_;
public:
    State *state;
    Area() : mapping_(mmap(nullptr, 4096, PROT_READ | PROT_WRITE,
                           MAP_SHARED | MAP_ANONYMOUS, -1, 0)), state(nullptr) {
        require(mapping_ != MAP_FAILED, "shared mapping failed");
        state = new(mapping_) State();
    }
    ~Area() { state->~State(); munmap(mapping_, 4096); }
};
static long wake(Word &word) {
    return syscall(SYS_futex, &word.value, FUTEX_WAKE, INT_MAX, nullptr, nullptr, 0);
}
static long requeue(Word &from, Word &to) {
    return syscall(SYS_futex, &from.value, FUTEX_CMP_REQUEUE, 0, 1UL, &to.value, 7);
}
static void child_run(State &state, Report &report, int policy) {
    try {
        if (policy >= 0) {
            struct sigaction action{};
            action.sa_handler = handler; action.sa_flags = SA_RESTART;
            sigemptyset(&action.sa_mask);
            require(sigaction(SIGUSR1, &action, nullptr) == 0, "child sigaction failed");
        }
        Word &initial = policy < 0 ? state.reference : state.original;
        timespec relative = as_time(duration_ns);
        report.begin_ns = now_ns();
        report.attempt.store(1, std::memory_order_release);
        report.phase.store(1, std::memory_order_release);
        errno = 0;
        report.first_result = syscall(SYS_futex, &initial.value, FUTEX_WAIT, 7, &relative, nullptr, 0);
        report.first_error = report.first_result < 0 ? errno : 0;
        report.first_end_ns = now_ns();
        report.final_result = report.first_result; report.final_error = report.first_error;
        if (policy == replay_relative || policy == retry_new_deadline) {
            require(report.first_result == -1 && report.first_error == EINTR,
                    "handled timed wait did not return EINTR");
            report.phase.store(2, std::memory_order_release);
            report.retry_begin_ns = now_ns();
            report.attempt.store(2, std::memory_order_release);
            timespec deadline = as_time(report.begin_ns + duration_ns);
            errno = 0;
            if (policy == replay_relative)
                report.final_result = syscall(SYS_futex, &initial.value, FUTEX_WAIT,
                                              7, &relative, nullptr, 0);
            else
                report.final_result = syscall(SYS_futex, &state.replacement.value, FUTEX_WAIT_BITSET,
                                              7, &deadline, nullptr, FUTEX_BITSET_MATCH_ANY);
            report.final_error = report.final_result < 0 ? errno : 0;
        }
        report.signal_seen = caught_signal;
        report.end_ns = now_ns();
        report.phase.store(3, std::memory_order_release);
        _exit(0);
    } catch (const std::exception &e) {
        std::printf("PX1_CHILD_FAILURE message=%s\n", e.what()); std::fflush(stdout);
        report.phase.store(4, std::memory_order_release);
        _exit(1);
    }
}
class Child {
    pid_t pid_;
public:
    Child(State &state, Report &report, int policy) : pid_(fork()) {
        require(pid_ >= 0, "fork failed");
        if (pid_ == 0) child_run(state, report, policy);
    }
    Child(const Child &) = delete;
    Child &operator=(const Child &) = delete;
    ~Child() {
        if (pid_ > 0) {
            kill(pid_, SIGKILL);
            while (waitpid(pid_, nullptr, 0) < 0 && errno == EINTR) { }
        }
    }
    pid_t get() const { return pid_; }
    void collect() {
        int status = 0;
        pid_t ret;
        do { ret = waitpid(pid_, &status, 0); } while (ret < 0 && errno == EINTR);
        require(ret == pid_ && WIFEXITED(status) && WEXITSTATUS(status) == 0, "child did not exit cleanly");
        pid_ = -1;
    }
};
static long confirm_sleep(pid_t task, Report &report, Word &word, unsigned attempt,
                          bool allow_restart) {
    const uint64_t deadline = now_ns() + 100000000;
    while (now_ns() < deadline && report.phase.load(std::memory_order_acquire) < 3) {
        if (report.attempt.load(std::memory_order_acquire) != attempt) continue;
        std::string base = "/proc/" + std::to_string(task) + "/";
        std::string stat, wchan;
        { std::ifstream f(base + "stat"); std::getline(f, stat); }
        long call = -1;
        unsigned long long address = 0;
        { std::ifstream f(base + "syscall"); f >> call >> std::hex >> address; }
        { std::ifstream f(base + "wchan"); f >> wchan; }
        auto end_name = stat.rfind(')');
        bool sleeping = end_name != std::string::npos && end_name + 2 < stat.size() &&
                        stat[end_name + 2] == 'S';
        if (sleeping && wchan.find("futex") != std::string::npos &&
            ((call == SYS_futex && address == reinterpret_cast<uintptr_t>(&word.value)) ||
             (allow_restart && call == SYS_restart_syscall))) return call;
    }
    throw std::runtime_error("child not observed in expected futex wait");
}
static void wait_done(Report &report) {
    const uint64_t deadline = now_ns() + 1000000000;
    while (report.phase.load(std::memory_order_acquire) < 3 && now_ns() < deadline)
        sleep_until(now_ns() + 1000000);
    require(report.phase.load(std::memory_order_acquire) == 3, "child wait did not complete");
}
static void run_case(unsigned index, Policy policy) {
    Area area;
    State &s = *area.state;
    Child oracle(s, s.oracle, -1), candidate(s, s.candidate, policy);
    confirm_sleep(oracle.get(), s.oracle, s.reference, 1, false);
    confirm_sleep(candidate.get(), s.candidate, s.original, 1, false);
    s.replacement.value.store(s.original.value.load(), std::memory_order_release);
    uint64_t begin = now_ns();
    require(requeue(s.original, s.replacement) == 1, "initial requeue did not move waiter");
    uint64_t requeue_ns = now_ns() - begin;
    require(wake(s.original) == 0, "old key retained waiter after initial migration");
    sleep_until(s.candidate.begin_ns + signal_delay_ns);
    const uint64_t signal_ns = now_ns();
    require(signal_ns < s.candidate.begin_ns + duration_ns - 50000000,
            "signal setup reached original deadline");
    uint64_t stopped_ns = 0;
    long resumed_syscall = -1, old_probe = -1, new_probe = -1;
    uint64_t probe_ns = 0;
    if (policy == stop_continue) {
        require(kill(candidate.get(), SIGSTOP) == 0, "SIGSTOP failed");
        int status = 0;
        require(waitpid(candidate.get(), &status, WUNTRACED) == candidate.get() &&
                WIFSTOPPED(status) && WSTOPSIG(status) == SIGSTOP, "child not stopped");
        sleep_until(now_ns() + 20000000);
        require(kill(candidate.get(), SIGCONT) == 0, "SIGCONT failed");
        stopped_ns = now_ns() - signal_ns;
        resumed_syscall = confirm_sleep(candidate.get(), s.candidate, s.original, 1, true);
    } else {
        require(kill(candidate.get(), SIGUSR1) == 0, "SIGUSR1 failed");
        if (policy == handled_signal) wait_done(s.candidate);
        else resumed_syscall = confirm_sleep(candidate.get(), s.candidate,
                     policy == replay_relative ? s.original : s.replacement, 2, false);
    }
    // Non-waking queue probes identify the key after restart/retry. These move it again.
    begin = now_ns();
    if (policy == handled_signal)
        require(wake(s.replacement) == 0,
                "completed interrupted wait retained replacement registration");
    old_probe = requeue(s.original, s.replacement);
    require(old_probe == (policy == stop_continue || policy == replay_relative ? 1 : 0),
            "unexpected old-key registration after signal");
    if (policy == retry_new_deadline) {
        new_probe = requeue(s.replacement, s.original);
        require(new_probe == 1, "deadline retry not registered on new key");
    }
    probe_ns = now_ns() - begin;
    wait_done(s.candidate); wait_done(s.oracle);
    candidate.collect(); oracle.collect();
    require(s.oracle.first_result == -1 && s.oracle.final_result == -1 &&
            s.oracle.first_error == ETIMEDOUT && s.oracle.final_error == ETIMEDOUT,
            "native reference did not time out");
    require(s.candidate.first_result == -1 && s.candidate.final_result == -1 &&
            s.candidate.first_error == (policy == stop_continue ? ETIMEDOUT : EINTR) &&
            s.candidate.final_error == (policy == handled_signal ? EINTR : ETIMEDOUT),
            "unexpected signal/timeout result");
    require(s.candidate.signal_seen == int(policy != stop_continue), "handled signal count mismatch");
    require(s.original.value.load() == 7 && s.replacement.value.load() == 7 &&
            s.reference.value.load() == 7, "wait operations changed word values");
    require(wake(s.original) == 0 && wake(s.replacement) == 0 && wake(s.reference) == 0,
            "registration retained after child completion");
    const uint64_t elapsed = s.candidate.end_ns - s.candidate.begin_ns;
    const uint64_t reference_elapsed = s.oracle.end_ns - s.oracle.begin_ns;
    require(reference_elapsed >= duration_ns, "reference timeout was early");
    if (policy == stop_continue || policy == retry_new_deadline)
        require(elapsed >= duration_ns, "preserved deadline timed out early");
    if (policy == replay_relative)
        require(s.candidate.end_ns - s.candidate.retry_begin_ns >= duration_ns,
                "relative retry did not wait a full new duration");
    std::printf("PX1_SIGNAL index=%u policy=%u initial_move=1 first_errno=%d final_errno=%d signal_seen=%d resumed_syscall=%ld old_probe=%ld new_probe=%ld values_retained=1 requeue_ns=%llu signal_after_ns=%llu stopped_ns=%llu probe_ns=%llu first_elapsed_ns=%llu elapsed_ns=%llu reference_elapsed_ns=%llu deadline_delta_ns=%lld children_reaped=2 final_waiters=0 error=0\n",
        index, unsigned(policy), s.candidate.first_error, s.candidate.final_error,
        s.candidate.signal_seen, resumed_syscall, old_probe, new_probe,
        (unsigned long long)requeue_ns, (unsigned long long)(signal_ns - s.candidate.begin_ns),
        (unsigned long long)stopped_ns, (unsigned long long)probe_ns,
        (unsigned long long)(s.candidate.first_end_ns - s.candidate.begin_ns),
        (unsigned long long)elapsed, (unsigned long long)reference_elapsed,
        (long long)elapsed - (long long)reference_elapsed);
    std::fflush(stdout);
}
int main() {
    unsigned cases = 0;
    try {
        for (unsigned index = 0; index < 32; ++index) {
            run_case(index, Policy(index / 8)); ++cases;
        }
        std::printf("PX1_RESULT cases=%u expected_cases=32 error=0\n", cases);
        return 0;
    } catch (const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n", e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=32 error=1\n", cases);
        return 1;
    }
}
