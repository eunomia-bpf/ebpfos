// SPDX-License-Identifier: GPL-2.0
// Native Linux diagnostic: queued private futex waiters versus mapping lifetime.
#include <linux/futex.h>
#include <sys/mman.h>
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
#include <new>
#include <stdexcept>

enum Policy { retain_storage, wake_unmapped, reuse_queued, drain_before_reuse };
struct Word { std::atomic<uint32_t> value{7}; };
static_assert(sizeof(Word) == 4 && std::atomic<uint32_t>::is_always_lock_free,
              "four-byte native atomic futex required");
static unsigned live_mappings = 0;
static std::atomic<unsigned> live_waiters{0};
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
static long wake(uintptr_t address, int count = 1) {
    return syscall(SYS_futex, address, FUTEX_WAKE_PRIVATE, count, nullptr, nullptr, 0);
}
struct Mapping {
    const size_t size;
    void *memory = MAP_FAILED;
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
static void confirm_unmapped(uintptr_t address, size_t size) {
    unsigned char resident = 0;
    errno = 0;
    require(mincore(reinterpret_cast<void *>(address), size, &resident) == -1 && errno == ENOMEM,
            "old virtual address remains mapped");
}
struct Waiter {
    const uintptr_t address;
    Word *const observed_word;
    std::atomic<int> tid{0};
    std::atomic<bool> done{false};
    long result = -1;
    int error = 0;
    uint32_t observed_value = 0;
    uint64_t end_ns = 0;
    std::thread thread;
    Waiter(uintptr_t key, Word *observe = nullptr) : address(key), observed_word(observe), thread([this] {
        live_waiters.fetch_add(1);
        const uint64_t deadline = now_ns() + 1000000000;
        const timespec absolute{time_t(deadline / 1000000000), long(deadline % 1000000000)};
        tid.store(int(syscall(SYS_gettid)), std::memory_order_release);
        errno = 0;
        result = syscall(SYS_futex, address, FUTEX_WAIT_BITSET_PRIVATE,
                         7, &absolute, nullptr, FUTEX_BITSET_MATCH_ANY);
        error = result < 0 ? errno : 0;
        // The old caller never dereferences its unmapped or reused address.
        if (observed_word) observed_value = observed_word->value.load(std::memory_order_acquire);
        end_ns = now_ns();
        live_waiters.fetch_sub(1);
        done.store(true, std::memory_order_release);
    }) { }
    void join() { if (thread.joinable()) thread.join(); }
    ~Waiter() { if (thread.joinable()) { wake(address, INT_MAX); join(); } }
    std::string confirm_sleep() {
        const uint64_t deadline = now_ns() + 200000000;
        std::string channel;
        while (now_ns() < deadline && !done.load(std::memory_order_acquire)) {
            int task = tid.load(std::memory_order_acquire);
            if (!task) { std::this_thread::yield(); continue; }
            std::string base = "/proc/self/task/" + std::to_string(task) + "/";
            std::string state;
            { std::ifstream f(base + "stat"); std::getline(f, state); }
            long call = -1;
            unsigned long long key = 0;
            unsigned operation = 0;
            { std::ifstream f(base + "syscall"); f >> call >> std::hex >> key >> operation; }
            { std::ifstream f(base + "wchan"); f >> channel; }
            auto end = state.rfind(')');
            bool sleeping = end != std::string::npos && end + 2 < state.size() && state[end + 2] == 'S';
            if (sleeping && call == SYS_futex && key == address &&
                operation == FUTEX_WAIT_BITSET_PRIVATE && channel.find("futex") != std::string::npos)
                return channel;
            std::this_thread::yield();
        }
        throw std::runtime_error("task not observed asleep on captured futex address");
    }
    void require_success() {
        join(); require(result == 0 && error == 0, "wait returned an error or timed out");
    }
};
static uint64_t finish_old(uintptr_t address, Waiter &old) {
    const uint64_t start = now_ns();
    require(wake(address) == 1, "old key did not reach one old waiter");
    old.require_success();
    return now_ns() - start; // Includes join; deliberately held time excluded.
}
static void run_case(unsigned index, Policy policy, size_t page_size) {
    uint64_t unmap_ns = 0, remap_ns = 0, unmapped_hold_ns = 0, drain_ns = 0;
    uint64_t first_wake_ns = 0, stranded_ns = 0, completion_ns = 0, reference_ns = 0;
    unsigned survived_unmap = 0, old_first = 0, new_blocked_ready = 0;
    unsigned second_wake = 0, same_address = 0;
    std::string channel;
    {
        Mapping original(page_size), alternative(page_size), reference(page_size);
        const uintptr_t old_address = original.address();
        Waiter old(old_address); // Single syscall, no post-return access to original storage.
        channel = old.confirm_sleep();
        if (policy == drain_before_reuse) drain_ns = finish_old(old_address, old);
        if (policy != retain_storage) {
            require(original.word().value.load() == 7, "old condition changed before unmap");
            uint64_t start = now_ns();
            original.close();
            unmap_ns = now_ns() - start;
            confirm_unmapped(old_address, page_size);
            if (policy != drain_before_reuse) {
                start = now_ns();
                old.confirm_sleep(); pause_5ms(); old.confirm_sleep();
                confirm_unmapped(old_address, page_size);
                unmapped_hold_ns = now_ns() - start;
                survived_unmap = 1;
            }
            if (policy == wake_unmapped) {
                // No VMA exists at this address during the private wake.
                drain_ns = finish_old(old_address, old);
                confirm_unmapped(old_address, page_size);
            } else {
                start = now_ns();
                original.map(old_address);
                remap_ns = now_ns() - start;
            }
        }
        Mapping &selected = policy == reuse_queued || policy == drain_before_reuse ? original : alternative;
        same_address = selected.address() == old_address;
        require(same_address == unsigned(policy == reuse_queued || policy == drain_before_reuse) &&
                selected.word().value.load() == 7, "new object setup wrong");
        Waiter fresh(selected.address(), &selected.word()), oracle(reference.address(), &reference.word());
        fresh.confirm_sleep(); oracle.confirm_sleep();
        if (policy == retain_storage || policy == reuse_queued) old.confirm_sleep();
        selected.word().value.store(8, std::memory_order_release);
        uint64_t start = now_ns();
        require(wake(selected.address()) == 1, "first new wake did not find exactly one waiter");
        first_wake_ns = now_ns() - start;
        if (policy == reuse_queued) {
            // Normal-priority old waiter was queued first; measure this kernel's recipient.
            old.require_success(); old_first = 1;
            fresh.confirm_sleep(); pause_5ms(); fresh.confirm_sleep();
            require(selected.word().value.load() == 8 && !fresh.done.load(),
                    "new waiter not stranded despite ready predicate");
            stranded_ns = now_ns() - start;
            new_blocked_ready = 1;
            start = now_ns();
            require(wake(selected.address()) == 1, "second wake did not find new waiter");
            second_wake = 1;
        }
        fresh.require_success();
        completion_ns = fresh.end_ns - start;
        require(fresh.observed_value == 8, "new waiter did not observe its own progress");
        if (policy == retain_storage) {
            old.confirm_sleep();
            require(original.word().value.load() == 7, "different-key wake changed old word");
            drain_ns = finish_old(old_address, old);
        }
        reference.word().value.store(8, std::memory_order_release);
        start = now_ns();
        require(wake(reference.address()) == 1, "reference wake failed");
        oracle.require_success(); reference_ns = oracle.end_ns - start;
        require(oracle.observed_value == 8 && old.observed_word == nullptr && old.observed_value == 0,
                "reference failed or old caller inspected retired storage");
        require(wake(old_address, INT_MAX) == 0 && wake(alternative.address(), INT_MAX) == 0 &&
                wake(reference.address(), INT_MAX) == 0, "queued waiter left after completion");
    }
    require(live_waiters.load() == 0 && live_mappings == 0, "native resources left live");
    std::printf("PX1_UNMAP index=%u policy=%u same_address=%u sleeping=1 wchan=%s survived_unmap=%u old_first=%u new_blocked_ready=%u first_wake=1 second_wake=%u old_result=0 old_errno=0 old_dereference=0 new_value=8 reference_value=8 unmap_ns=%llu remap_ns=%llu unmapped_hold_ns=%llu drain_ns=%llu first_wake_ns=%llu stranded_ns=%llu completion_ns=%llu reference_ns=%llu live_waiters=0 live_mappings=0 error=0\n",
                index, unsigned(policy), same_address, channel.c_str(), survived_unmap,
                old_first, new_blocked_ready, second_wake, (unsigned long long)unmap_ns,
                (unsigned long long)remap_ns, (unsigned long long)unmapped_hold_ns,
                (unsigned long long)drain_ns, (unsigned long long)first_wake_ns,
                (unsigned long long)stranded_ns, (unsigned long long)completion_ns,
                (unsigned long long)reference_ns);
    std::fflush(stdout);
}
int main() {
    unsigned cases = 0;
    try {
        const long bytes = sysconf(_SC_PAGESIZE);
        require(bytes > 0, "page size unavailable");
        for (unsigned index = 0; index < 32; ++index) {
            run_case(index, Policy(index / 8), size_t(bytes)); ++cases;
        }
        std::printf("PX1_RESULT cases=%u expected_cases=32 live_waiters=%u live_mappings=%u error=0\n",
                    cases, live_waiters.load(), live_mappings);
        return 0;
    } catch (const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n", e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=32 error=1\n", cases);
        return 1;
    }
}
