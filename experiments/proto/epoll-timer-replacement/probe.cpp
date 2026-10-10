// SPDX-License-Identifier: GPL-2.0
// Native Linux epoll/timerfd registration replacement diagnostic.
#include <sys/epoll.h>
#include <sys/timerfd.h>
#include <sys/syscall.h>
#include <poll.h>
#include <unistd.h>
#include <time.h>
#include <atomic>
#include <thread>
#include <fstream>
#include <string>
#include <cstdio>
#include <cstdint>
#include <cerrno>
#include <stdexcept>
#include <system_error>

constexpr unsigned repeats = 8;
enum Policy { retain_timer, replace_without_watch, add_before_expiry, add_after_expiry };
static unsigned live_fds;
static void require(bool ok, const char *why) {
    if (!ok) throw std::runtime_error(why);
}
static uint64_t now_ns() {
    timespec ts{};
    if (clock_gettime(CLOCK_MONOTONIC, &ts))
        throw std::system_error(errno, std::generic_category(), "clock_gettime");
    return uint64_t(ts.tv_sec) * 1000000000 + ts.tv_nsec;
}
class Fd {
    int fd_;
public:
    explicit Fd(int fd) : fd_(fd) {
        if (fd < 0) throw std::system_error(errno, std::generic_category(), "create descriptor");
        ++live_fds;
    }
    Fd(const Fd &) = delete;
    Fd &operator=(const Fd &) = delete;
    ~Fd() { close_owned(); }
    void close_owned() { if (fd_ >= 0) { close(fd_); fd_ = -1; --live_fds; } }
    void adopt(int fd) {
        require(fd_ < 0 && fd >= 0, "adopt replacement descriptor failed");
        fd_ = fd; ++live_fds;
    }
    int get() const { return fd_; }
};
static int make_timer() { return timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC); }
static void add_watch(int epoll, int timer, uint64_t cookie) {
    epoll_event event{};
    event.events = EPOLLIN; event.data.u64 = cookie;
    if (epoll_ctl(epoll, EPOLL_CTL_ADD, timer, &event))
        throw std::system_error(errno, std::generic_category(), "add timer watch");
}
static void arm_timer(int timer, uint64_t deadline) {
    itimerspec spec{};
    spec.it_value = {time_t(deadline / 1000000000), long(deadline % 1000000000)};
    if (timerfd_settime(timer, TFD_TIMER_ABSTIME, &spec, nullptr))
        throw std::system_error(errno, std::generic_category(), "arm timer");
}
static bool timer_ready(int timer, int timeout) {
    pollfd p{timer, POLLIN, 0};
    int ret;
    do { ret = poll(&p, 1, timeout); } while (ret < 0 && errno == EINTR);
    require(ret >= 0 && !(p.revents & (POLLERR | POLLNVAL)), "timer readiness probe failed");
    return ret == 1 && (p.revents & POLLIN);
}
struct Waiter {
    std::atomic<int> tid{0};
    std::atomic<bool> done{false};
    int count = -1, error = 0;
    epoll_event event{};
    uint64_t end_ns = 0;
    std::thread thread;
    explicit Waiter(int epoll) : thread([this, epoll] {
        tid.store(int(syscall(SYS_gettid)), std::memory_order_release);
        try {
            do { count = epoll_wait(epoll, &event, 1, 300); } while (count < 0 && errno == EINTR);
            error = count < 0 ? errno : 0;
            end_ns = now_ns();
        } catch (...) { count = -1; error = EIO; }
        done.store(true, std::memory_order_release);
    }) { }
    void join() { if (thread.joinable()) thread.join(); }
    ~Waiter() { join(); } // Error cleanup waits only for the bounded epoll timeout.
    std::string confirm_sleep() {
        const uint64_t deadline = now_ns() + 2000000000;
        std::string last_wchan;
        while (now_ns() < deadline && !done.load(std::memory_order_acquire)) {
            int task = tid.load(std::memory_order_acquire);
            if (!task) { std::this_thread::yield(); continue; }
            std::string base = "/proc/self/task/" + std::to_string(task) + "/";
            std::string stat;
            { std::ifstream f(base + "stat"); std::getline(f, stat); }
            long call = -1;
            { std::ifstream f(base + "syscall"); f >> call; }
            { std::ifstream f(base + "wchan"); f >> last_wchan; }
            auto end_name = stat.rfind(')');
            bool sleeping = end_name != std::string::npos &&
                            end_name + 2 < stat.size() && stat[end_name + 2] == 'S';
            if (sleeping && call == SYS_epoll_wait &&
                (last_wchan.find("ep_poll") != std::string::npos ||
                 last_wchan.find("epoll") != std::string::npos)) return last_wchan;
            std::this_thread::yield();
        }
        throw std::runtime_error("task not observed asleep in epoll_wait; wchan=" + last_wchan);
    }
};
static void run_case(unsigned index, Policy policy) {
    int mod_errno = 0, initial_events = 0, repaired_events = 0;
    unsigned ready_before_add = 0;
    uint64_t mutation_ns = 0, repair_ns = 0, event_lateness_ns = 0;
    std::string wchan;
    {
        Fd epoll(epoll_create1(EPOLL_CLOEXEC)), timer(make_timer());
        const int old_number = timer.get();
        const uint64_t cookie = 0x1111000000000000ULL + index;
        add_watch(epoll.get(), timer.get(), cookie);
        Waiter waiter(epoll.get());
        wchan = waiter.confirm_sleep();
        uint64_t mutation_begin = now_ns();
        if (policy != retain_timer) {
            timer.close_owned(); // Last reference to the old timer file.
            timer.adopt(make_timer());
            require(timer.get() == old_number, "replacement did not reuse descriptor number");
            epoll_event event{};
            event.events = EPOLLIN; event.data.u64 = cookie;
            errno = 0;
            int ret = epoll_ctl(epoll.get(), EPOLL_CTL_MOD, timer.get(), &event);
            mod_errno = errno;
            require(ret == -1 && mod_errno == ENOENT, "replacement inherited old watch");
            if (policy == add_before_expiry) add_watch(epoll.get(), timer.get(), cookie);
        }
        uint64_t deadline = now_ns() + 50000000;
        arm_timer(timer.get(), deadline);
        if (policy == add_after_expiry) {
            require(timer_ready(timer.get(), 2000), "replacement timer did not expire");
            ready_before_add = 1;
            require(!waiter.done.load(std::memory_order_acquire), "unwatched timer woke epoll task");
            add_watch(epoll.get(), timer.get(), cookie);
        }
        if (policy != retain_timer) mutation_ns = now_ns() - mutation_begin;
        waiter.join();
        require(waiter.error == 0, "epoll waiter failed");
        initial_events = waiter.count;
        if (policy == replace_without_watch) {
            require(initial_events == 0 && timer_ready(timer.get(), 0),
                    "negative did not leave a ready timer without an epoll event");
            uint64_t begin = now_ns();
            add_watch(epoll.get(), timer.get(), cookie); // Explicit repair after observation.
            epoll_event event{};
            repaired_events = epoll_wait(epoll.get(), &event, 1, 0);
            repair_ns = now_ns() - begin;
            require(repaired_events == 1 && event.data.u64 == cookie && (event.events & EPOLLIN),
                    "repair did not recover existing readiness");
        } else {
            require(initial_events == 1 && waiter.event.data.u64 == cookie &&
                    (waiter.event.events & EPOLLIN) && waiter.end_ns >= deadline,
                    "positive notification changed identity or deadline");
            event_lateness_ns = waiter.end_ns - deadline;
        }
        uint64_t count = 0;
        require(read(timer.get(), &count, sizeof(count)) == sizeof(count) && count == 1,
                "timer expiry was lost or duplicated");
        epoll_event extra{};
        require(epoll_wait(epoll.get(), &extra, 1, 0) == 0, "event remained after source drain");
        require(epoll_ctl(epoll.get(), EPOLL_CTL_DEL, timer.get(), nullptr) == 0,
                "final watch removal failed");
    }
    require(live_fds == 0, "owned descriptors retained after cleanup");
    std::printf("PX1_EPOLL index=%u policy=%u same_fd=1 sleeping=1 wchan=%s mod_errno=%d ready_before_add=%u initial_events=%d repaired_events=%d expiry_count=1 cookie_ok=1 mutation_ns=%llu repair_ns=%llu event_lateness_ns=%llu live_fds=%u error=0\n",
        index, unsigned(policy), wchan.c_str(), mod_errno, ready_before_add, initial_events,
        repaired_events, (unsigned long long)mutation_ns, (unsigned long long)repair_ns,
        (unsigned long long)event_lateness_ns, live_fds);
    std::fflush(stdout);
}
int main() {
    unsigned cases = 0;
    try {
        for (unsigned index = 0; index < repeats * 4; ++index) {
            run_case(index, Policy(index / repeats)); ++cases;
        }
        std::printf("PX1_RESULT cases=%u expected_cases=32 live_fds=%u error=0\n", cases, live_fds);
        return 0;
    } catch (const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n", e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=32 live_fds=%u error=1\n", cases, live_fds);
        return 1;
    }
}
