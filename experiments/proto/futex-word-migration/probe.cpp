// SPDX-License-Identifier: GPL-2.0
// Native Linux diagnostic: private futex wait keys versus relocated word values.
#include <linux/futex.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <time.h>
#include <atomic>
#include <thread>
#include <fstream>
#include <string>
#include <cstdio>
#include <cstdint>
#include <cerrno>
#include <climits>
#include <stdexcept>
#include <system_error>

enum Policy { retain_word, copy_only, requeue_wait, comparison_failure, rollback_requeue };
struct alignas(64) Word { std::atomic<uint32_t> value{7}; };
static_assert(sizeof(std::atomic<uint32_t>) == sizeof(uint32_t), "futex word width");
static_assert(std::atomic<uint32_t>::is_always_lock_free, "native atomic word required");
static std::atomic<unsigned> live_waiters{0};
static void require(bool ok, const char *why) {
    if (!ok) throw std::runtime_error(why);
}
static uint64_t now_ns() {
    timespec ts{};
    if (clock_gettime(CLOCK_MONOTONIC, &ts))
        throw std::system_error(errno, std::generic_category(), "clock_gettime");
    return uint64_t(ts.tv_sec) * 1000000000 + ts.tv_nsec;
}
static long wake(Word &word) {
    return syscall(SYS_futex, &word.value, FUTEX_WAKE_PRIVATE, INT_MAX, nullptr, nullptr, 0);
}
static long requeue(Word &from, Word &to, uint32_t expected) {
    // Fourth futex argument is nr_requeue for this operation, not a timeout pointer.
    return syscall(SYS_futex, &from.value, FUTEX_CMP_REQUEUE_PRIVATE,
                   0, 1UL, &to.value, expected);
}
struct Waiter {
    Word &original, &alternate;
    std::atomic<int> tid{0};
    std::atomic<bool> done{false};
    long result = -1;
    int error = 0;
    uint32_t resumed_value = 0;
    uint64_t end_ns = 0;
    std::thread thread;
    Waiter(Word &word, Word &other) : original(word), alternate(other), thread([this] {
        live_waiters.fetch_add(1);
        tid.store(int(syscall(SYS_gettid)), std::memory_order_release);
        const timespec timeout{1, 0};
        errno = 0;
        result = syscall(SYS_futex, &original.value, FUTEX_WAIT_PRIVATE,
                         7, &timeout, nullptr, 0);
        error = result < 0 ? errno : 0;
        resumed_value = original.value.load(std::memory_order_acquire);
        try { end_ns = now_ns(); } catch (...) { result = -1; error = EIO; }
        live_waiters.fetch_sub(1);
        done.store(true, std::memory_order_release);
    }) { }
    void join() { if (thread.joinable()) thread.join(); }
    ~Waiter() {
        if (thread.joinable()) { wake(original); wake(alternate); join(); }
    }
    std::string confirm_sleep() {
        const uint64_t deadline = now_ns() + 200000000;
        std::string last_wchan;
        while (now_ns() < deadline && !done.load(std::memory_order_acquire)) {
            int task = tid.load(std::memory_order_acquire);
            if (!task) { std::this_thread::yield(); continue; }
            std::string base = "/proc/self/task/" + std::to_string(task) + "/";
            std::string stat;
            { std::ifstream f(base + "stat"); std::getline(f, stat); }
            long call = -1;
            unsigned long long address = 0;
            unsigned operation = 0;
            { std::ifstream f(base + "syscall"); f >> call >> std::hex >> address >> operation; }
            { std::ifstream f(base + "wchan"); f >> last_wchan; }
            auto end_name = stat.rfind(')');
            bool sleeping = end_name != std::string::npos && end_name + 2 < stat.size() &&
                            stat[end_name + 2] == 'S';
            if (sleeping && call == SYS_futex &&
                address == reinterpret_cast<uintptr_t>(&original.value) &&
                operation == FUTEX_WAIT_PRIVATE && last_wchan.find("futex") != std::string::npos)
                return last_wchan;
            std::this_thread::yield();
        }
        throw std::runtime_error("task not observed asleep in original futex wait; wchan=" + last_wchan);
    }
};
static void pause_10ms() {
    timespec pause{0, 10000000};
    while (nanosleep(&pause, &pause) < 0)
        require(errno == EINTR, "nanosleep failed");
}
static uint64_t deliver(Word &word, Waiter &waiter) {
    word.value.store(8, std::memory_order_release);
    uint64_t begin = now_ns();
    require(wake(word) == 1, "selected word did not wake exactly one task");
    waiter.join();
    require(waiter.result == 0 && waiter.error == 0 && waiter.end_ns >= begin,
            "futex wait failed or timed out");
    return waiter.end_ns - begin;
}
static void run_case(unsigned index, Policy policy) {
    long forward = 0, reverse = 0, wrong_key_wake = 0;
    int compare_errno = 0;
    uint32_t resumed_value = 0, selected_value = 0;
    uint64_t mutation_ns = 0, blocked_ns = 0, repair_ns = 0, wake_latency_ns = 0;
    uint64_t reference_latency_ns = 0, forward_ns = 0, reverse_ns = 0;
    std::string wchan;
    {
        Word reference, original, replacement;
        require(&original.value != &replacement.value, "word addresses not distinct");
        Waiter oracle(reference, reference), candidate(original, replacement);
        oracle.confirm_sleep();
        wchan = candidate.confirm_sleep();
        uint64_t begin = now_ns();
        if (policy != retain_word)
            replacement.value.store(original.value.load(std::memory_order_acquire), std::memory_order_release);
        require(original.value.load() == 7 && replacement.value.load() == 7,
                "copy did not retain source value");
        if (policy == requeue_wait || policy == rollback_requeue) {
            uint64_t call_begin = now_ns();
            forward = requeue(original, replacement, 7);
            forward_ns = now_ns() - call_begin;
            require(forward == 1, "forward requeue did not move one waiter");
            candidate.confirm_sleep(); // Syscall argument still names original storage.
            require(wake(original) == 0, "old key retained waiter after requeue");
        } else if (policy == comparison_failure) {
            uint64_t call_begin = now_ns();
            errno = 0;
            forward = requeue(original, replacement, 6);
            compare_errno = errno;
            forward_ns = now_ns() - call_begin;
            require(forward == -1 && compare_errno == EAGAIN, "bad comparison unexpectedly moved waiter");
        }
        if (policy == rollback_requeue) {
            uint64_t call_begin = now_ns();
            reverse = requeue(replacement, original, 7);
            reverse_ns = now_ns() - call_begin;
            require(reverse == 1, "reverse requeue failed");
        }
        if (policy != retain_word) mutation_ns = now_ns() - begin;
        require(original.value.load() == 7 && replacement.value.load() == 7,
                "registration operations changed word values");
        candidate.confirm_sleep();
        reference_latency_ns = deliver(reference, oracle);
        require(oracle.resumed_value == 8, "native reference did not observe progress");

        if (policy == copy_only) {
            replacement.value.store(8, std::memory_order_release);
            begin = now_ns();
            wrong_key_wake = wake(replacement);
            require(wrong_key_wake == 0, "field copy moved wait registration");
            pause_10ms();
            candidate.confirm_sleep();
            blocked_ns = now_ns() - begin;
            begin = now_ns();
            require(wake(original) == 1, "negative repair could not find old waiter");
            candidate.join();
            require(candidate.result == 0 && candidate.error == 0 && candidate.end_ns >= begin,
                    "repair wait failed or timed out");
            repair_ns = candidate.end_ns - begin;
            selected_value = replacement.value.load();
        } else if (policy == requeue_wait) {
            wake_latency_ns = deliver(replacement, candidate);
            selected_value = replacement.value.load();
        } else {
            wrong_key_wake = wake(replacement);
            require(wrong_key_wake == 0, "uncommitted replacement retained a waiter");
            wake_latency_ns = deliver(original, candidate);
            selected_value = original.value.load();
        }
        resumed_value = candidate.resumed_value;
        require(resumed_value == (policy == copy_only || policy == requeue_wait ? 7U : 8U),
                "saved caller pointer unexpectedly changed");
        require(selected_value == 8 && !candidate.thread.joinable() && !oracle.thread.joinable(),
                "progress or task cleanup incomplete");
        require(wake(original) == 0 && wake(replacement) == 0 && wake(reference) == 0,
                "wait registrations retained after completion");
    }
    require(live_waiters.load() == 0, "live waiters after cleanup");
    std::printf("PX1_FUTEX index=%u policy=%u sleeping=1 wchan=%s values_retained=1 forward=%ld reverse=%ld compare_errno=%d wrong_key_wake=%ld resumed_value=%u selected_value=%u reference_value=8 wait_result=0 mutation_ns=%llu forward_ns=%llu reverse_ns=%llu blocked_ns=%llu repair_ns=%llu wake_latency_ns=%llu reference_latency_ns=%llu live_waiters=0 error=0\n",
        index, unsigned(policy), wchan.c_str(), forward, reverse, compare_errno, wrong_key_wake,
        resumed_value, selected_value, (unsigned long long)mutation_ns,
        (unsigned long long)forward_ns, (unsigned long long)reverse_ns, (unsigned long long)blocked_ns,
        (unsigned long long)repair_ns, (unsigned long long)wake_latency_ns,
        (unsigned long long)reference_latency_ns);
    std::fflush(stdout);
}
int main() {
    unsigned cases = 0;
    try {
        for (unsigned index = 0; index < 40; ++index) {
            run_case(index, Policy(index / 8)); ++cases;
        }
        std::printf("PX1_RESULT cases=%u expected_cases=40 live_waiters=%u error=0\n", cases, live_waiters.load());
        return 0;
    } catch (const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n", e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=40 live_waiters=%u error=1\n", cases, live_waiters.load());
        return 1;
    }
}
