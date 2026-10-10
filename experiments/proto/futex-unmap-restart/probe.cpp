// SPDX-License-Identifier: GPL-2.0
// Native diagnostic: automatic restart re-reads an unmapped or reused futex word.
#include <linux/futex.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/wait.h>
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
#include <new>
#include <stdexcept>

enum Policy { retained_stop, unmapped_no_stop, unmapped_stop, reused_same_stop, reused_changed_stop };
constexpr uint64_t duration_ns = 200000000, stop_at_ns = 60000000;
static void require(bool ok, const char *why) { if (!ok) throw std::runtime_error(why); }
static uint64_t now_ns() {
    timespec t{};
    require(clock_gettime(CLOCK_MONOTONIC, &t) == 0, "clock failed");
    return uint64_t(t.tv_sec) * 1000000000 + t.tv_nsec;
}
static timespec as_time(uint64_t ns) { return {time_t(ns / 1000000000), long(ns % 1000000000)}; }
static void sleep_until(uint64_t ns) {
    timespec t = as_time(ns);
    int r;
    do { r = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &t, nullptr); } while (r == EINTR);
    require(r == 0, "clock sleep failed");
}
struct Word { std::atomic<uint32_t> value{7}; };
static_assert(sizeof(Word) == 4 && std::atomic<uint32_t>::is_always_lock_free,
              "native atomic futex required");
struct alignas(64) Report {
    std::atomic<unsigned> phase{0}, ready{0}, clean{0}; // Phase: 1 entered, 3 returned, 4 failed.
    uintptr_t address = 0;
    int tid = 0;
    uint64_t begin_ns = 0, end_ns = 0, mutation_ns = 0;
    long result = 0, final_wake = -1;
    int error = 0;
    unsigned unmapped_seen = 0, survived_unmap = 0, same_address = 0, replacement_value = 0;
};
struct State { Report candidate, reference; };
static_assert(sizeof(State) <= 4096, "reports must fit shared page");
struct Area {
    void *memory;
    State *state;
    Area() : memory(mmap(nullptr, 4096, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0)),
             state(nullptr) {
        require(memory != MAP_FAILED, "report mapping failed");
        state = new(memory) State;
    }
    ~Area() { state->~State(); munmap(memory, 4096); }
};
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
        require(memory != MAP_FAILED, "word mmap failed");
        require(!requested || reinterpret_cast<uintptr_t>(memory) == requested, "address not reused");
        new(memory) Word;
    }
    void close() {
        if (memory != MAP_FAILED) {
            word().~Word(); require(munmap(memory, size) == 0, "word munmap failed");
            memory = MAP_FAILED;
        }
    }
    ~Mapping() { close(); }
};
static long wake(uintptr_t address) {
    return syscall(SYS_futex, address, FUTEX_WAKE_PRIVATE, INT_MAX, nullptr, nullptr, 0);
}
static void confirm_unmapped(uintptr_t address, size_t size) {
    unsigned char residency = 0;
    errno = 0;
    require(mincore(reinterpret_cast<void *>(address), size, &residency) == -1 && errno == ENOMEM,
            "old address remains mapped");
}
static void wait_once(Report &r, uintptr_t address) {
    r.address = address;
    r.tid = int(syscall(SYS_gettid));
    timespec relative = as_time(duration_ns);
    r.begin_ns = now_ns();
    r.phase.store(1, std::memory_order_release);
    errno = 0;
    // Exactly one user invocation. Linux performs any stop/continue restart internally.
    r.result = syscall(SYS_futex, address, FUTEX_WAIT_PRIVATE, 7, &relative, nullptr, 0);
    r.error = r.result < 0 ? errno : 0;
    r.end_ns = now_ns();
    // No post-return dereference through the original address.
    r.phase.store(3, std::memory_order_release);
}
static long confirm_sleep(pid_t process, Report &r, bool restarted) {
    const uint64_t deadline = now_ns() + 100000000;
    while (now_ns() < deadline && r.phase.load(std::memory_order_acquire) < 3) {
        if (r.phase.load(std::memory_order_acquire) != 1) { std::this_thread::yield(); continue; }
        std::string base = "/proc/" + std::to_string(process) + "/task/" + std::to_string(r.tid) + "/";
        std::string state, channel;
        { std::ifstream f(base + "stat"); std::getline(f, state); }
        long call = -1;
        unsigned long long address = 0;
        unsigned operation = 0;
        { std::ifstream f(base + "syscall"); f >> call >> std::hex >> address >> operation; }
        { std::ifstream f(base + "wchan"); f >> channel; }
        auto end = state.rfind(')');
        bool asleep = end != std::string::npos && end + 2 < state.size() && state[end + 2] == 'S';
        bool expected = restarted ? call == SYS_restart_syscall :
                        call == SYS_futex && address == r.address && operation == FUTEX_WAIT_PRIVATE;
        if (asleep && expected && channel.find("futex") != std::string::npos) return call;
        std::this_thread::yield();
    }
    throw std::runtime_error("task not observed in expected sleeping futex syscall");
}
struct Waiter {
    Report &report;
    const uintptr_t address;
    std::thread thread;
    Waiter(Report &r, uintptr_t a) : report(r), address(a), thread([&r,a] { wait_once(r,a); }) { }
    void join() { if (thread.joinable()) thread.join(); }
    ~Waiter() { if (thread.joinable()) { wake(address); join(); } }
};
static void wait_done(Report &r) {
    const uint64_t deadline = now_ns() + 1000000000;
    while (r.phase.load(std::memory_order_acquire) < 3 && now_ns() < deadline)
        sleep_until(now_ns() + 1000000);
    require(r.phase.load(std::memory_order_acquire) == 3, "wait did not return");
}
static void child_run(Report &r, int policy, size_t page_size) {
    try {
        {
            Mapping original(page_size);
            uintptr_t address = original.address();
            if (policy < 0) {
                wait_once(r, address);
            } else {
                Waiter waiter(r, address);
                confirm_sleep(getpid(), r, false);
                if (policy != retained_stop) {
                    require(original.word().value.load() == 7, "old condition changed");
                    uint64_t start = now_ns();
                    original.close(); confirm_unmapped(address, page_size);
                    r.unmapped_seen = 1;
                    confirm_sleep(getpid(), r, false);
                    r.survived_unmap = 1;
                    if (policy == reused_same_stop || policy == reused_changed_stop) {
                        original.map(address);
                        original.word().value.store(policy == reused_changed_stop ? 8 : 7,
                                                    std::memory_order_release);
                        r.same_address = original.address() == address;
                        r.replacement_value = original.word().value.load();
                    }
                    r.mutation_ns = now_ns() - start;
                    confirm_sleep(getpid(), r, false);
                }
                r.ready.store(1, std::memory_order_release);
                wait_done(r); waiter.join();
                if (policy == unmapped_no_stop || policy == unmapped_stop)
                    confirm_unmapped(address, page_size);
                if (policy == reused_same_stop || policy == reused_changed_stop)
                    require(original.word().value.load() == r.replacement_value, "restart changed replacement");
            }
            r.final_wake = wake(address);
            require(r.final_wake == 0, "wait registration retained after return");
        }
        r.clean.store(1, std::memory_order_release);
        _exit(0);
    } catch (const std::exception &e) {
        std::printf("PX1_CHILD_FAILURE message=%s\n", e.what()); std::fflush(stdout);
        r.phase.store(4, std::memory_order_release); _exit(1);
    }
}
struct Child {
    pid_t pid;
    Child(Report &r, int policy, size_t page_size) : pid(fork()) {
        require(pid >= 0, "fork failed");
        if (pid == 0) child_run(r, policy, page_size);
    }
    ~Child() {
        if (pid > 0) {
            kill(pid, SIGKILL);
            while (waitpid(pid, nullptr, 0) < 0 && errno == EINTR) { }
        }
    }
    void collect() {
        int status = 0; pid_t found;
        do { found = waitpid(pid, &status, 0); } while (found < 0 && errno == EINTR);
        require(found == pid && WIFEXITED(status) && WEXITSTATUS(status) == 0, "child failed");
        pid = -1;
    }
};
static void run_case(unsigned index, Policy policy, size_t page_size) {
    Area area;
    Report &r = area.state->candidate, &ref = area.state->reference;
    Child reference(ref, -1, page_size), candidate(r, policy, page_size);
    confirm_sleep(reference.pid, ref, false);
    const uint64_t ready_deadline = now_ns() + 150000000;
    while (!r.ready.load(std::memory_order_acquire) && now_ns() < ready_deadline && r.phase.load() < 3)
        sleep_until(now_ns() + 100000);
    require(r.ready.load() == 1 && r.phase.load() == 1, "candidate not ready while waiting");
    confirm_sleep(candidate.pid, r, false);
    sleep_until(r.begin_ns + stop_at_ns);
    uint64_t stopped_ns = 0, continue_begin = 0;
    long post_call = -1;
    if (policy != unmapped_no_stop) {
        require(r.phase.load() == 1 && kill(candidate.pid, SIGSTOP) == 0, "stop failed or wait ended early");
        int status = 0; pid_t found;
        do { found = waitpid(candidate.pid, &status, WUNTRACED); } while (found < 0 && errno == EINTR);
        require(found == candidate.pid && WIFSTOPPED(status) && WSTOPSIG(status) == SIGSTOP,
                "child not observed stopped");
        uint64_t stopped_begin = now_ns();
        sleep_until(stopped_begin + 20000000);
        continue_begin = now_ns();
        stopped_ns = continue_begin - stopped_begin;
        require(kill(candidate.pid, SIGCONT) == 0, "continue failed");
        if (policy == retained_stop || policy == reused_same_stop)
            post_call = confirm_sleep(candidate.pid, r, true);
    } else post_call = confirm_sleep(candidate.pid, r, false);
    wait_done(r); wait_done(ref);
    candidate.collect(); reference.collect();
    const int expected = policy == unmapped_stop ? EFAULT : policy == reused_changed_stop ? EAGAIN : ETIMEDOUT;
    require(r.result == -1 && r.error == expected && ref.result == -1 && ref.error == ETIMEDOUT,
            "candidate/reference outcome differs from stated control");
    require(r.clean.load(std::memory_order_acquire) == 1 && ref.clean.load(std::memory_order_acquire) == 1,
            "child cleanup incomplete");
    uint64_t elapsed = r.end_ns - r.begin_ns, reference_elapsed = ref.end_ns - ref.begin_ns;
    uint64_t after_continue = continue_begin ? r.end_ns - continue_begin : 0;
    require(!continue_begin || r.end_ns >= continue_begin, "wait returned before continue");
    std::printf("PX1_RESTART index=%u policy=%u user_attempts=1 pre_sleep=1 unmapped_seen=%u survived_unmap=%u same_address=%u replacement_value=%u stopped=%u post_call=%ld wait_result=%ld wait_errno=%d reference_errno=%d elapsed_ns=%llu reference_elapsed_ns=%llu delta_ns=%lld stopped_ns=%llu after_continue_ns=%llu mutation_ns=%llu final_wake=0 children_reaped=2 old_dereference=0 error=0\n",
                index, unsigned(policy), r.unmapped_seen, r.survived_unmap, r.same_address,
                r.replacement_value, unsigned(policy != unmapped_no_stop), post_call, r.result,
                r.error, ref.error, (unsigned long long)elapsed, (unsigned long long)reference_elapsed,
                (long long)elapsed - (long long)reference_elapsed, (unsigned long long)stopped_ns,
                (unsigned long long)after_continue, (unsigned long long)r.mutation_ns);
    std::fflush(stdout);
}
int main() {
    unsigned cases = 0;
    try {
        const long size = sysconf(_SC_PAGESIZE);
        require(size > 0, "page size missing");
        for (unsigned index = 0; index < 30; ++index) {
            run_case(index, Policy(index / 6), size_t(size)); ++cases;
        }
        std::printf("PX1_RESULT cases=%u expected_cases=30 children_reaped=%u error=0\n", cases, cases * 2);
        return 0;
    } catch (const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n", e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=30 error=1\n", cases); return 1;
    }
}
