// Native diagnostic only: SIGEV_THREAD callback lifetime after timer removal.
#include <atomic>
#include <cerrno>
#include <cstdint>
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
static std::atomic<int> current{1}, entries{0}, completions{0}, errors{0};
static U now() {
    timespec ts{};
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) std::abort();
    return U(ts.tv_sec) * 1000000000ULL + ts.tv_nsec;
}
static void pause_ns(long ns) {
    timespec ts{0, ns};
    while (nanosleep(&ts, &ts) && errno == EINTR) {}
}
static void require(bool good, const char *what) {
    if (!good) {
        std::printf("PX1_FAILURE what=%s errno=%d\n", what, errno);
        std::fflush(stdout);
        std::exit(1);
    }
}
struct Payload {
    const int version;
    const int tag;
    std::atomic<int> gate{0}, entered{0}, done{0};
    int tid = 0, before_version = 0, after_version = 0;
    int before_tag = 0, after_tag = 0, entry_default = 0, exit_default = 0;
    U entry_ns = 0, finish_ns = 0;
};
static void callback(sigval value, int function_version) {
    auto *p = static_cast<Payload *>(value.sival_ptr);
    p->tid = static_cast<int>(syscall(SYS_gettid));
    p->before_version = function_version;
    p->before_tag = p->tag;
    p->entry_default = current.load(std::memory_order_acquire);
    p->entry_ns = now();
    entries.fetch_add(1);
    if (p->entered.fetch_add(1, std::memory_order_release) != 0) errors.fetch_add(1);
    while (!p->gate.load(std::memory_order_acquire)) {
        long rc = syscall(SYS_futex, &p->gate, FUTEX_WAIT_PRIVATE, 0, nullptr, nullptr, 0);
        if (rc && errno != EINTR && errno != EAGAIN) errors.fetch_add(1);
    }
    p->after_version = function_version;
    p->after_tag = p->tag;
    p->exit_default = current.load(std::memory_order_acquire);
    if (p->version != function_version || p->before_tag != p->after_tag) errors.fetch_add(1);
    p->finish_ns = now();
    completions.fetch_add(1);
    // Last payload access. The controller still waits for actual task disappearance.
    p->done.store(1, std::memory_order_release);
}
static void old_callback(sigval value) { callback(value, 1); }
static void new_callback(sigval value) { callback(value, 2); }
static void await_flag(const std::atomic<int>& flag) {
    U deadline = now() + 1000000000ULL;
    while (!flag.load(std::memory_order_acquire) && now() < deadline) pause_ns(50000);
    require(flag.load(std::memory_order_acquire) == 1, "callback-flag");
}
static bool blocked(Payload& p) {
    char path[96], line[1024];
    std::snprintf(path, sizeof(path), "/proc/self/task/%d/stat", p.tid);
    FILE *f = std::fopen(path, "r");
    if (!f) return false;
    char *read = std::fgets(line, sizeof(line), f);
    std::fclose(f);
    if (!read) return false;
    char *end = std::strrchr(line, ')');
    if (!end || end[2] != 'S') return false;
    std::snprintf(path, sizeof(path), "/proc/self/task/%d/syscall", p.tid);
    f = std::fopen(path, "r");
    if (!f) return false;
    long number = -1;
    unsigned long address = 0, operation = 0;
    int count = std::fscanf(f, "%ld %lx %lx", &number, &address, &operation);
    std::fclose(f);
    return count == 3 && number == SYS_futex &&
        address == reinterpret_cast<unsigned long>(&p.gate) && operation == FUTEX_WAIT_PRIVATE;
}
static void await_blocked(Payload& p) {
    await_flag(p.entered);
    U deadline = now() + 1000000000ULL;
    while (!blocked(p) && now() < deadline) pause_ns(50000);
    require(blocked(p), "callback-blocked-in-own-futex");
}
static bool gone(int tid) {
    char path[96];
    std::snprintf(path, sizeof(path), "/proc/self/task/%d", tid);
    if (!access(path, F_OK)) return false;
    require(errno == ENOENT, "task-existence");
    return true;
}
static U await_exit(Payload& p) {
    await_flag(p.done);
    U deadline = now() + 1000000000ULL;
    while (!gone(p.tid) && now() < deadline) pause_ns(50000);
    require(gone(p.tid), "callback-thread-exit");
    return now();
}
static void release(Payload& p) {
    p.gate.store(1, std::memory_order_release);
    require(syscall(SYS_futex, &p.gate, FUTEX_WAKE_PRIVATE, 1, nullptr, nullptr, 0) >= 0,
            "release-futex");
}
static timer_t arm(Payload& p, void (*fn)(sigval)) {
    sigevent event{};
    event.sigev_notify = SIGEV_THREAD;
    event.sigev_notify_function = fn;
    event.sigev_value.sival_ptr = &p;
    timer_t timer{};
    require(timer_create(CLOCK_MONOTONIC, &event, &timer) == 0, "timer-create");
    itimerspec spec{};
    spec.it_value.tv_nsec = 1000000;
    require(timer_settime(timer, 0, &spec, nullptr) == 0, "timer-arm");
    return timer;
}
int main() {
    setvbuf(stdout, nullptr, _IONBF, 0);
    std::printf("PX1_RUNTIME glibc=%s\n", gnu_get_libc_version());
    int total_deleted = 0;
    for (int policy = 0; policy < 4; ++policy) for (int repeat = 0; repeat < 8; ++repeat) {
        int index = policy * 8 + repeat;
        current.store(1, std::memory_order_release);
        Payload old{1, 0x12340000 + index}, fresh{2, 0x23450000 + index};
        timer_t timer = arm(old, old_callback);
        await_blocked(old);
        int initial_blocked = 1;
        U exit_observed_ns = 0;
        if (!policy) {
            release(old);
            exit_observed_ns = await_exit(old);
        }
        U action_start = now();
        if (policy == 2) {
            itimerspec zero{};
            require(timer_settime(timer, 0, &zero, nullptr) == 0, "timer-disarm");
        } else {
            require(timer_delete(timer) == 0, "timer-delete");
            ++total_deleted;
        }
        U action_end = now();
        int done_after_action = old.done.load(std::memory_order_acquire);
        int blocked_after_action = policy ? int(blocked(old)) : 0;
        U new_setup_ns = 0, new_exit_ns = 0;
        int new_complete_before_old = 0, overlap_blocked = 0;
        if (policy == 3) {
            current.store(2, std::memory_order_release);
            U start = now();
            timer_t replacement = arm(fresh, new_callback);
            new_setup_ns = now() - start;
            await_blocked(fresh);
            overlap_blocked = int(blocked(old) && blocked(fresh));
            require(timer_delete(replacement) == 0, "replacement-delete");
            ++total_deleted;
            release(fresh);
            new_exit_ns = await_exit(fresh);
            new_complete_before_old = int(fresh.done.load(std::memory_order_acquire) &&
                                         !old.done.load(std::memory_order_acquire));
        }
        U held_check_ns = 0, release_ns = 0;
        int blocked_after_hold = 0;
        if (policy) {
            pause_ns(5000000);
            blocked_after_hold = int(blocked(old));
            held_check_ns = now();
            require(!old.done.load(std::memory_order_acquire), "old-finished-with-gate-closed");
            release_ns = now();
            release(old);
            exit_observed_ns = await_exit(old);
        }
        if (policy == 2) {
            require(timer_delete(timer) == 0, "disarmed-timer-delete");
            ++total_deleted;
        }
        require(old.entered.load() == 1 && old.before_version == 1 && old.after_version == 1 &&
                old.before_tag == old.tag && old.after_tag == old.tag, "old-retained-fields");
        require(!policy || (blocked_after_action && blocked_after_hold), "old-outlived-action");
        require(policy != 3 || (overlap_blocked && new_complete_before_old &&
                fresh.before_version == 2 && fresh.after_version == 2 &&
                fresh.before_tag == fresh.tag && fresh.after_tag == fresh.tag), "replacement-retained-fields");
        require(errors.load() == 0, "callback-errors");
        std::printf("PX1_THREAD index=%d policy=%d old_tid=%d new_tid=%d initial_blocked=%d "
                    "done_after_action=%d blocked_after_action=%d blocked_after_hold=%d "
                    "old_before_version=%d old_after_version=%d old_before_tag=%d old_after_tag=%d "
                    "old_entry_default=%d old_exit_default=%d new_before_version=%d new_after_version=%d "
                    "new_before_tag=%d new_after_tag=%d overlap_blocked=%d new_complete_before_old=%d "
                    "action_ns=%llu held_after_action_ns=%llu exit_after_action_ns=%llu "
                    "release_to_finish_ns=%llu release_to_exit_ns=%llu new_setup_ns=%llu "
                    "new_exit_after_action_ns=%llu old_thread_gone=%d new_thread_gone=%d error=%d\n",
                    index, policy, old.tid, fresh.tid, initial_blocked, done_after_action,
                    blocked_after_action, blocked_after_hold, old.before_version, old.after_version,
                    old.before_tag, old.after_tag, old.entry_default, old.exit_default,
                    fresh.before_version, fresh.after_version, fresh.before_tag, fresh.after_tag,
                    overlap_blocked, new_complete_before_old, action_end - action_start,
                    policy ? held_check_ns - action_end : 0,
                    policy ? exit_observed_ns - action_end : 0,
                    policy ? old.finish_ns - release_ns : 0,
                    policy ? exit_observed_ns - release_ns : 0, new_setup_ns,
                    policy == 3 ? new_exit_ns - action_end : 0,
                    int(gone(old.tid)), policy == 3 ? int(gone(fresh.tid)) : 0, errors.load());
    }
    std::printf("PX1_RESULT cases=32 entries=%d completions=%d timers_deleted=%d error=%d\n",
                entries.load(), completions.load(), total_deleted, errors.load());
    require(entries.load() == 40 && completions.load() == 40 && total_deleted == 40,
            "final-counts");
}
