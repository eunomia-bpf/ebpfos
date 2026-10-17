// SPDX-License-Identifier: GPL-2.0
// Native diagnostic: selective futex wake masks across queue migration and rollback.
#include <linux/futex.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <signal.h>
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

enum Policy { retain_queue, move_queue, rollback_queue, recreate_any_mask };
struct Word { std::atomic<uint32_t> value{7}; };
static_assert(sizeof(Word) == 4 && std::atomic<uint32_t>::is_always_lock_free,
              "native atomic futex required");
static std::atomic<unsigned> live_waiters{0};
static void require(bool ok, const char *why) { if (!ok) throw std::runtime_error(why); }
static uint64_t now_ns() {
    timespec t{};
    require(clock_gettime(CLOCK_MONOTONIC, &t) == 0, "clock failed");
    return uint64_t(t.tv_sec) * 1000000000 + t.tv_nsec;
}
static void pause_5ms() {
    timespec t{0, 5000000};
    while (nanosleep(&t, &t) < 0) require(errno == EINTR, "pause failed");
}
static long wake(Word &word, uint32_t mask, int count = INT_MAX) {
    return syscall(SYS_futex, &word.value, FUTEX_WAKE_BITSET_PRIVATE,
                   count, nullptr, nullptr, mask);
}
static long requeue(Word &from, Word &to) {
    return syscall(SYS_futex, &from.value, FUTEX_CMP_REQUEUE_PRIVATE, 0, 2UL, &to.value, 7);
}
static void handler(int) { } // Only induces the native EINTR return, no handler state.
struct Waiter {
    Word &original, &replacement;
    const uint32_t mask;
    const bool recreate;
    std::atomic<int> tid{0};
    std::atomic<unsigned> phase{0}; // 1: initial call; 2: interrupted; 3: retry; 4: returned.
    std::atomic<bool> retry{false}, cancel{false};
    long first_result = -1, result = -1;
    int first_error = 0, error = 0;
    uint32_t resumed_value = 0;
    uint64_t end_ns = 0;
    std::thread thread;
    Waiter(Word &word, Word &other, uint32_t bits, bool rebuild = false)
        : original(word), replacement(other), mask(bits), recreate(rebuild), thread([this] {
        live_waiters.fetch_add(1);
        const uint64_t deadline = now_ns() + 1000000000;
        const timespec absolute{time_t(deadline / 1000000000), long(deadline % 1000000000)};
        tid.store(int(syscall(SYS_gettid)), std::memory_order_release);
        phase.store(1, std::memory_order_release);
        errno = 0;
        first_result = syscall(SYS_futex, &original.value, FUTEX_WAIT_BITSET_PRIVATE,
                               7, &absolute, nullptr, mask);
        first_error = first_result < 0 ? errno : 0;
        result = first_result; error = first_error;
        if (recreate && first_result == -1 && first_error == EINTR) {
            phase.store(2, std::memory_order_release);
            while (!retry.load(std::memory_order_acquire)) std::this_thread::yield();
            if (!cancel.load()) {
                phase.store(3, std::memory_order_release);
                errno = 0;
                // Negative control deliberately drops the captured selective mask.
                result = syscall(SYS_futex, &replacement.value, FUTEX_WAIT_BITSET_PRIVATE,
                                 7, &absolute, nullptr, FUTEX_BITSET_MATCH_ANY);
                error = result < 0 ? errno : 0;
            }
        }
        resumed_value = original.value.load(std::memory_order_acquire);
        end_ns = now_ns();
        live_waiters.fetch_sub(1);
        phase.store(4, std::memory_order_release);
    }) { }
    void join() { if (thread.joinable()) thread.join(); }
    ~Waiter() {
        if (thread.joinable()) {
            cancel.store(true); retry.store(true, std::memory_order_release);
            wake(original, FUTEX_BITSET_MATCH_ANY); wake(replacement, FUTEX_BITSET_MATCH_ANY); join();
        }
    }
    void confirm_sleep(bool retried = false) {
        const uint64_t deadline = now_ns() + 200000000;
        while (now_ns() < deadline && phase.load(std::memory_order_acquire) < 4) {
            if (phase.load() != (retried ? 3U : 1U)) { std::this_thread::yield(); continue; }
            const int task = tid.load(std::memory_order_acquire);
            if (!task) continue;
            std::string base = "/proc/self/task/" + std::to_string(task) + "/";
            std::string state, channel;
            { std::ifstream f(base + "stat"); std::getline(f, state); }
            long call = -1;
            unsigned long long args[6]{};
            { std::ifstream f(base + "syscall"); f >> call;
              for (auto &arg : args) f >> std::hex >> arg; }
            { std::ifstream f(base + "wchan"); f >> channel; }
            auto end = state.rfind(')');
            bool sleeping = end != std::string::npos && end + 2 < state.size() && state[end + 2] == 'S';
            Word &argument = retried ? replacement : original;
            if (sleeping && call == SYS_futex && args[0] == reinterpret_cast<uintptr_t>(&argument.value) &&
                args[1] == FUTEX_WAIT_BITSET_PRIVATE && args[2] == 7 &&
                uint32_t(args[5]) == (retried ? FUTEX_BITSET_MATCH_ANY : mask) &&
                channel.find("futex") != std::string::npos) return;
            std::this_thread::yield();
        }
        throw std::runtime_error("waiter not observed asleep with expected address and bitset");
    }
    void confirm_interrupted() {
        const uint64_t deadline = now_ns() + 200000000;
        while (phase.load(std::memory_order_acquire) < 2 && now_ns() < deadline)
            std::this_thread::yield();
        require(phase.load() == 2 && first_result == -1 && first_error == EINTR,
                "old wait did not return EINTR before re-entry");
    }
    void success() {
        join(); require(result == 0 && error == 0 && resumed_value == 7, "wait failed or value changed");
    }
};
static uint64_t selective(Word &key, Waiter &one, Waiter &two, bool retried = false) {
    uint64_t start = now_ns();
    require(wake(key, 2, 1) == 1, "mask 2 did not select exactly one waiter");
    two.success();
    one.confirm_sleep(retried); pause_5ms(); one.confirm_sleep(retried);
    require(wake(key, 1, 1) == 1, "mask 1 did not select remaining waiter");
    one.success();
    return now_ns() - start;
}
static void run_case(unsigned index, Policy policy) {
    uint64_t forward_ns = 0, reverse_ns = 0, rebuild_ns = 0, quiet_ns = 0;
    uint64_t candidate_select_ns = 0, reference_select_ns = 0;
    long forward = 0, reverse = 0, unmatched = 0;
    {
        Word original, replacement, reference;
        Waiter one(original, replacement, 1, policy == recreate_any_mask);
        one.confirm_sleep();
        Waiter two(original, replacement, 2, policy == recreate_any_mask);
        two.confirm_sleep();
        Waiter ref_one(reference, reference, 1), ref_two(reference, reference, 2);
        ref_one.confirm_sleep(); ref_two.confirm_sleep();
        Word *selected = &original, *abandoned = &replacement;
        if (policy == move_queue || policy == rollback_queue) {
            uint64_t start = now_ns();
            forward = requeue(original, replacement); forward_ns = now_ns() - start;
            require(forward == 2 && wake(original, FUTEX_BITSET_MATCH_ANY) == 0,
                    "forward move did not relocate both waiters");
            one.confirm_sleep(); two.confirm_sleep(); // Saved arguments still name original.
            selected = &replacement; abandoned = &original;
            if (policy == rollback_queue) {
                start = now_ns();
                reverse = requeue(replacement, original); reverse_ns = now_ns() - start;
                require(reverse == 2, "rollback did not restore both waiters");
                selected = &original; abandoned = &replacement;
            }
        } else if (policy == recreate_any_mask) {
            uint64_t start = now_ns();
            require(syscall(SYS_tgkill, getpid(), one.tid.load(), SIGUSR1) == 0 &&
                    syscall(SYS_tgkill, getpid(), two.tid.load(), SIGUSR1) == 0, "signal delivery failed");
            one.confirm_interrupted(); two.confirm_interrupted();
            require(wake(original, FUTEX_BITSET_MATCH_ANY) == 0, "interrupted registrations survived");
            one.retry.store(true, std::memory_order_release); two.retry.store(true, std::memory_order_release);
            one.confirm_sleep(true); two.confirm_sleep(true);
            rebuild_ns = now_ns() - start;
            selected = &replacement; abandoned = &original;
        }
        require(wake(*abandoned, FUTEX_BITSET_MATCH_ANY) == 0, "abandoned key kept waiters");
        require(original.value.load() == 7 && replacement.value.load() == 7 && reference.value.load() == 7,
                "registration changes modified word values");
        uint64_t start = now_ns();
        unmatched = wake(*selected, 4);
        require(wake(reference, 4) == 0, "reference mask 4 matched disjoint waiters");
        if (policy == recreate_any_mask) {
            require(unmatched == 2, "default-mask control did not wake both waiters");
            one.success(); two.success();
        } else {
            require(unmatched == 0, "unmatched mask woke a retained selective waiter");
            one.confirm_sleep(); two.confirm_sleep();
        }
        pause_5ms(); ref_one.confirm_sleep(); ref_two.confirm_sleep();
        if (policy != recreate_any_mask) { one.confirm_sleep(); two.confirm_sleep(); }
        quiet_ns = now_ns() - start;
        if (policy != recreate_any_mask) candidate_select_ns = selective(*selected, one, two);
        reference_select_ns = selective(reference, ref_one, ref_two);
        require((one.first_error == EINTR && two.first_error == EINTR) == (policy == recreate_any_mask),
                "unexpected initial interruption");
        require(ref_one.first_error == 0 && ref_two.first_error == 0,
                "reference wait interrupted");
        require(wake(original, FUTEX_BITSET_MATCH_ANY) == 0 && wake(replacement, FUTEX_BITSET_MATCH_ANY) == 0 &&
                wake(reference, FUTEX_BITSET_MATCH_ANY) == 0, "waiters left after joins");
    }
    require(live_waiters.load() == 0, "live waiters after case");
    std::printf("PX1_BITSET index=%u policy=%u forward=%ld reverse=%ld abandoned_wake=0 unmatched_mask=4 unmatched_wake=%ld reference_unmatched=0 selective_preserved=%u initial_eintr=%u values_retained=1 final_value=7 sleeping_masks_checked=1 forward_ns=%llu reverse_ns=%llu rebuild_ns=%llu quiet_ns=%llu candidate_select_ns=%llu reference_select_ns=%llu threads_joined=4 live_waiters=0 error=0\n",
                index, unsigned(policy), forward, reverse, unmatched, unsigned(policy != recreate_any_mask),
                unsigned(policy == recreate_any_mask), (unsigned long long)forward_ns,
                (unsigned long long)reverse_ns, (unsigned long long)rebuild_ns,
                (unsigned long long)quiet_ns, (unsigned long long)candidate_select_ns,
                (unsigned long long)reference_select_ns);
    std::fflush(stdout);
}
int main() {
    unsigned cases = 0;
    try {
        struct sigaction action{};
        action.sa_handler = handler; sigemptyset(&action.sa_mask);
        require(sigaction(SIGUSR1, &action, nullptr) == 0, "handler installation failed");
        for (unsigned index = 0; index < 32; ++index) { run_case(index, Policy(index / 8)); ++cases; }
        std::printf("PX1_RESULT cases=%u expected_cases=32 live_waiters=%u threads_joined=%u error=0\n",
                    cases, live_waiters.load(), cases * 4);
        return 0;
    } catch (const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n", e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=32 error=1\n", cases); return 1;
    }
}
