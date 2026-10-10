// SPDX-License-Identifier: GPL-2.0
// Native diagnostic: a captured private futex address outlives its logical object.
#include <linux/futex.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <time.h>
#include <atomic>
#include <thread>
#include <condition_variable>
#include <mutex>
#include <fstream>
#include <string>
#include <cstdio>
#include <cstdint>
#include <cerrno>
#include <climits>
#include <new>
#include <stdexcept>

enum Policy { retain_storage, reuse_before_drain, drain_before_reuse };
struct Word { std::atomic<uint32_t> value{7}; };
static_assert(sizeof(Word) == 4 && std::atomic<uint32_t>::is_always_lock_free,
              "native four-byte atomic futex required");
static std::atomic<unsigned> live_waiters{0}, live_wakers{0};
static unsigned live_mappings = 0;
static void require(bool ok, const char *why) {
    if (!ok) throw std::runtime_error(why);
}
static uint64_t now_ns() {
    timespec t{};
    require(clock_gettime(CLOCK_MONOTONIC, &t) == 0, "clock failed");
    return uint64_t(t.tv_sec) * 1000000000 + t.tv_nsec;
}
static void pause_5ms() {
    timespec t{0, 5000000};
    while (nanosleep(&t, &t) < 0) require(errno == EINTR, "pause failed");
}
static long wake(uintptr_t address) {
    // The captured integer is passed to Linux, never dereferenced by old C++ code.
    return syscall(SYS_futex, address, FUTEX_WAKE_PRIVATE, INT_MAX, nullptr, nullptr, 0);
}
struct Mapping {
    void *memory = MAP_FAILED;
    size_t size;
    explicit Mapping(size_t bytes) : size(bytes) { map(); }
    Word &word() { return *static_cast<Word *>(memory); }
    uintptr_t address() { return reinterpret_cast<uintptr_t>(&word().value); }
    void map(uintptr_t requested = 0) {
        require(memory == MAP_FAILED, "mapping already live");
        memory = mmap(reinterpret_cast<void *>(requested), size, PROT_READ | PROT_WRITE,
                      MAP_PRIVATE | MAP_ANONYMOUS | (requested ? MAP_FIXED_NOREPLACE : 0), -1, 0);
        require(memory != MAP_FAILED, "mmap failed");
        ++live_mappings;
        require(!requested || reinterpret_cast<uintptr_t>(memory) == requested,
                "exact address not reused");
        new (memory) Word;
    }
    void close() {
        if (memory != MAP_FAILED) {
            word().~Word();
            require(munmap(memory, size) == 0, "munmap failed");
            memory = MAP_FAILED;
            --live_mappings;
        }
    }
    ~Mapping() { close(); }
};
struct LateWaker {
    const uintptr_t captured;
    std::mutex lock;
    std::condition_variable gate;
    bool released = false;
    std::atomic<bool> ready{false};
    long result = -1;
    int error = 0;
    uint64_t syscall_ns = 0;
    std::thread thread;
    explicit LateWaker(uintptr_t address) : captured(address), thread([this] {
        live_wakers.fetch_add(1);
        std::unique_lock<std::mutex> hold(lock);
        ready.store(true, std::memory_order_release);
        gate.wait(hold, [this] { return released; });
        hold.unlock();
        uint64_t start = now_ns();
        errno = 0;
        result = wake(captured);
        error = result < 0 ? errno : 0;
        syscall_ns = now_ns() - start;
        live_wakers.fetch_sub(1);
    }) { }
    void confirm_held() {
        const uint64_t end = now_ns() + 200000000;
        while (!ready.load(std::memory_order_acquire) && now_ns() < end)
            std::this_thread::yield();
        require(ready.load() && live_wakers.load() == 1, "old waker not held");
    }
    uint64_t finish() {
        const uint64_t start = now_ns();
        { std::lock_guard<std::mutex> hold(lock); released = true; }
        gate.notify_one();
        if (thread.joinable()) thread.join();
        return now_ns() - start;
    }
    ~LateWaker() { if (thread.joinable()) finish(); }
};
struct Waiter {
    Word &word;
    std::atomic<int> tid{0};
    std::atomic<unsigned> false_wakes{0};
    std::atomic<bool> done{false};
    int error = 0;
    unsigned successful_returns = 0;
    uint32_t final_value = 0;
    uint64_t end_ns = 0;
    std::thread thread;
    explicit Waiter(Word &w) : word(w), thread([this] {
        live_waiters.fetch_add(1);
        tid.store(int(syscall(SYS_gettid)), std::memory_order_release);
        const uint64_t deadline = now_ns() + 1000000000;
        const timespec absolute{time_t(deadline / 1000000000), long(deadline % 1000000000)};
        // Normal Linux predicate loop, retaining one absolute monotonic deadline.
        while (word.value.load(std::memory_order_acquire) == 7) {
            long result = syscall(SYS_futex, &word.value, FUTEX_WAIT_BITSET_PRIVATE,
                                  7, &absolute, nullptr, FUTEX_BITSET_MATCH_ANY);
            if (result < 0) {
                if (errno == EAGAIN || errno == EINTR) continue;
                error = errno; break;
            }
            ++successful_returns;
            if (word.value.load(std::memory_order_acquire) == 7)
                false_wakes.fetch_add(1, std::memory_order_release);
        }
        final_value = word.value.load(std::memory_order_acquire);
        end_ns = now_ns();
        live_waiters.fetch_sub(1);
        done.store(true, std::memory_order_release);
    }) { }
    void join() { if (thread.joinable()) thread.join(); }
    ~Waiter() {
        if (thread.joinable()) {
            word.value.store(8, std::memory_order_release);
            wake(reinterpret_cast<uintptr_t>(&word.value)); join();
        }
    }
    std::string confirm_sleep(unsigned expected_false_wakes = 0) {
        const uint64_t deadline = now_ns() + 200000000;
        std::string channel;
        while (now_ns() < deadline && !done.load(std::memory_order_acquire)) {
            int task = tid.load(std::memory_order_acquire);
            if (!task) { std::this_thread::yield(); continue; }
            std::string base = "/proc/self/task/" + std::to_string(task) + "/";
            std::string state;
            { std::ifstream f(base + "stat"); std::getline(f, state); }
            long call = -1;
            unsigned long long address = 0;
            unsigned operation = 0;
            { std::ifstream f(base + "syscall"); f >> call >> std::hex >> address >> operation; }
            { std::ifstream f(base + "wchan"); f >> channel; }
            auto end = state.rfind(')');
            bool asleep = end != std::string::npos && end + 2 < state.size() && state[end + 2] == 'S';
            if (asleep && call == SYS_futex && address == reinterpret_cast<uintptr_t>(&word.value) &&
                operation == FUTEX_WAIT_BITSET_PRIVATE && channel.find("futex") != std::string::npos &&
                false_wakes.load(std::memory_order_acquire) == expected_false_wakes)
                return channel;
            std::this_thread::yield();
        }
        throw std::runtime_error("waiter not observed asleep with expected predicate rechecks");
    }
};
static uint64_t progress(Mapping &storage, Waiter &waiter) {
    storage.word().value.store(8, std::memory_order_release);
    const uint64_t start = now_ns();
    require(wake(storage.address()) == 1, "proper wake did not reach one waiter");
    waiter.join();
    require(waiter.error == 0 && waiter.final_value == 8 && waiter.end_ns >= start,
            "predicate wait did not complete correctly");
    return waiter.end_ns - start;
}
static void run_case(unsigned index, Policy policy, size_t page_size) {
    uint64_t reuse_ns = 0, drain_ns = 0, late_syscall_ns = 0, observed_ns = 0;
    uint64_t progress_ns = 0, reference_ns = 0;
    long late_result = -1;
    unsigned false_wakes = 0, successful_returns = 0;
    std::string channel;
    bool same_address = false;
    {
        Mapping original(page_size), other(page_size), reference(page_size);
        const uintptr_t old_address = original.address();
        require(wake(old_address) == 0, "old object unexpectedly has waiters");
        LateWaker late(old_address);
        late.confirm_held();
        if (policy == drain_before_reuse) {
            drain_ns = late.finish();
            require(late.result == 0 && late.error == 0 && live_wakers.load() == 0,
                    "old waker did not drain before reuse");
        }
        Mapping *selected = &other;
        if (policy != retain_storage) {
            const uint64_t start = now_ns();
            require(original.word().value.load() == 7, "old field changed");
            original.close();
            original.map(old_address); // Only reuse our own freed mapping; never replace another mapping.
            reuse_ns = now_ns() - start;
            selected = &original;
        }
        same_address = selected->address() == old_address;
        require(same_address == (policy != retain_storage) && selected->word().value.load() == 7,
                "logical replacement setup wrong");
        Waiter candidate(selected->word()), oracle(reference.word());
        channel = candidate.confirm_sleep();
        oracle.confirm_sleep();
        uint64_t start = now_ns();
        if (policy != drain_before_reuse) drain_ns = late.finish();
        require(late.error == 0 && late.result == (policy == reuse_before_drain ? 1 : 0),
                "late old waker selected unexpected recipient");
        if (policy != reuse_before_drain) pause_5ms();
        candidate.confirm_sleep(policy == reuse_before_drain ? 1 : 0);
        oracle.confirm_sleep();
        observed_ns = now_ns() - start;
        require(!candidate.done.load() && selected->word().value.load() == 7 &&
                reference.word().value.load() == 7, "late wake invented predicate progress");
        false_wakes = candidate.false_wakes.load();
        late_result = late.result;
        late_syscall_ns = late.syscall_ns;
        progress_ns = progress(*selected, candidate);
        reference_ns = progress(reference, oracle);
        successful_returns = candidate.successful_returns;
        require(successful_returns == 1 + false_wakes && oracle.successful_returns == 1 &&
                oracle.false_wakes.load() == 0, "unexpected reference or candidate wake count");
        require(wake(old_address) == 0 && wake(other.address()) == 0 && wake(reference.address()) == 0,
                "waiter retained after completion");
    }
    require(live_waiters.load() == 0 && live_wakers.load() == 0 && live_mappings == 0,
            "native resources left live");
    std::printf("PX1_REUSE index=%u policy=%u same_address=%u sleeping=1 wchan=%s late_wake=%ld false_wakes=%u successful_returns=%u pre_progress_value=7 final_value=8 reference_value=8 reuse_ns=%llu drain_ns=%llu late_syscall_ns=%llu observed_ns=%llu progress_ns=%llu reference_ns=%llu live_waiters=0 live_wakers=0 live_mappings=0 error=0\n",
                index, unsigned(policy), unsigned(same_address), channel.c_str(), late_result,
                false_wakes, successful_returns, (unsigned long long)reuse_ns,
                (unsigned long long)drain_ns, (unsigned long long)late_syscall_ns,
                (unsigned long long)observed_ns, (unsigned long long)progress_ns,
                (unsigned long long)reference_ns);
    std::fflush(stdout);
}
int main() {
    unsigned cases = 0;
    try {
        long bytes = sysconf(_SC_PAGESIZE);
        require(bytes > 0, "page size unavailable");
        for (unsigned index = 0; index < 36; ++index) {
            run_case(index, Policy(index / 12), size_t(bytes)); ++cases;
        }
        std::printf("PX1_RESULT cases=%u expected_cases=36 live_waiters=%u live_wakers=%u live_mappings=%u error=0\n",
                    cases, live_waiters.load(), live_wakers.load(), live_mappings);
        return 0;
    } catch (const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n", e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=36 error=1\n", cases);
        return 1;
    }
}
