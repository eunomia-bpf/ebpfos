// SPDX-License-Identifier: GPL-2.0
// Native Linux diagnostic: epoll watch identity with aliased timer files.
#include <sys/epoll.h>
#include <sys/timerfd.h>
#include <poll.h>
#include <unistd.h>
#include <time.h>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <string>
#include <stdexcept>
#include <system_error>

enum Policy { delete_reused_number, delete_alias_number, delete_before_close,
              restore_old_number };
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
    void close_owned() {
        if (fd_ >= 0) { close(fd_); fd_ = -1; --live_fds; }
    }
    void adopt(int fd) {
        require(fd_ < 0 && fd >= 0, "adopt descriptor failed");
        fd_ = fd; ++live_fds;
    }
    int get() const { return fd_; }
};
static int make_timer() {
    return timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC);
}
static void add_watch(int epoll, int timer, uint64_t cookie) {
    epoll_event event{};
    event.events = EPOLLIN; event.data.u64 = cookie;
    if (epoll_ctl(epoll, EPOLL_CTL_ADD, timer, &event))
        throw std::system_error(errno, std::generic_category(), "add watch");
}
static int delete_watch(int epoll, int timer) {
    errno = 0;
    int ret = epoll_ctl(epoll, EPOLL_CTL_DEL, timer, nullptr);
    require(ret == 0 || ret == -1, "invalid delete result");
    return ret == 0 ? 0 : errno;
}
static unsigned watches(int epoll) {
    std::ifstream file("/proc/self/fdinfo/" + std::to_string(epoll));
    require(file.is_open(), "epoll fdinfo unavailable");
    std::string line;
    unsigned count = 0;
    while (std::getline(file, line))
        if (line.rfind("tfd:", 0) == 0) ++count;
    return count;
}
static void arm(int timer, uint64_t deadline) {
    itimerspec spec{};
    spec.it_value = {time_t(deadline / 1000000000), long(deadline % 1000000000)};
    if (timerfd_settime(timer, TFD_TIMER_ABSTIME, &spec, nullptr))
        throw std::system_error(errno, std::generic_category(), "arm timer");
}
// The other timer is unarmed or has been drained. Polling does not consume expiry.
static int expire_and_observe(int epoll, int timer, uint64_t cookie,
                             uint64_t &event_lag_ns) {
    const uint64_t deadline = now_ns() + 10000000;
    arm(timer, deadline);
    pollfd p{timer, POLLIN, 0};
    int ready;
    do { ready = poll(&p, 1, 300); } while (ready < 0 && errno == EINTR);
    require(ready == 1 && (p.revents & POLLIN), "timer did not become ready");
    epoll_event events[2]{};
    int count = epoll_wait(epoll, events, 2, 0);
    require(count == 0 || count == 1, "unexpected event multiplicity");
    if (count) {
        require(events[0].data.u64 == cookie && (events[0].events & EPOLLIN),
                "event cookie or mask changed");
        event_lag_ns = now_ns() - deadline;
    }
    uint64_t expiries = 0;
    require(read(timer, &expiries, sizeof(expiries)) == sizeof(expiries) && expiries == 1,
            "timer expiry lost or duplicated");
    require(epoll_wait(epoll, events, 2, 0) == 0, "readiness survived source drain");
    return count;
}
static void run_case(unsigned index, Policy policy) {
    const bool stale_expected = policy == delete_reused_number || policy == delete_alias_number;
    int delete_errno = 0, old_first = 0, new_event = 0, old_after_new_delete = 0;
    unsigned after_replace = 0, after_new_delete = 0;
    uint64_t mutation_ns = 0, last_close_ns = 0;
    uint64_t first_lag_ns = 0, new_lag_ns = 0, second_lag_ns = 0;
    {
        Fd epoll(epoll_create1(EPOLL_CLOEXEC)), current(make_timer());
        const int original_number = current.get();
        const uint64_t cookie = 0x2222000000000000ULL + index;
        Fd old_alias(dup(current.get()));
        add_watch(epoll.get(), current.get(), cookie);
        require(watches(epoll.get()) == 1, "initial watch missing");

        uint64_t begin = now_ns();
        if (policy == delete_before_close)
            require(delete_watch(epoll.get(), current.get()) == 0, "early delete failed");
        current.close_owned(); // Alias still owns the old file.
        current.adopt(make_timer());
        require(current.get() == original_number, "descriptor number was not reused");
        if (policy == delete_reused_number)
            delete_errno = delete_watch(epoll.get(), current.get());
        else if (policy == delete_alias_number)
            delete_errno = delete_watch(epoll.get(), old_alias.get());
        else if (policy == restore_old_number) {
            Fd new_alias(dup(current.get())); // Keep replacement alive while borrowing its number.
            require(dup2(old_alias.get(), original_number) == original_number,
                    "restore old file at original number failed");
            delete_errno = delete_watch(epoll.get(), original_number);
            require(dup2(new_alias.get(), original_number) == original_number,
                    "restore replacement at original number failed");
        }
        require(delete_errno == (stale_expected ? ENOENT : 0), "unexpected old-watch delete result");
        add_watch(epoll.get(), current.get(), cookie);
        mutation_ns = now_ns() - begin;
        after_replace = watches(epoll.get());
        require(after_replace == (stale_expected ? 2U : 1U), "old-watch lifetime mismatch");

        old_first = expire_and_observe(epoll.get(), old_alias.get(), cookie, first_lag_ns);
        require(old_first == int(stale_expected), "old effect was not isolated from replacement");
        new_event = expire_and_observe(epoll.get(), current.get(), cookie, new_lag_ns);
        require(new_event == 1, "replacement event absent");
        require(delete_watch(epoll.get(), current.get()) == 0, "replacement watch delete failed");
        after_new_delete = watches(epoll.get());
        require(after_new_delete == unsigned(stale_expected), "new delete removed wrong watch");
        old_after_new_delete = expire_and_observe(epoll.get(), old_alias.get(), cookie, second_lag_ns);
        require(old_after_new_delete == int(stale_expected), "old watch unexpectedly retired");

        // Arm once more, then close the last old reference; its pending timer must not notify epoll.
        arm(old_alias.get(), now_ns() + 10000000);
        begin = now_ns();
        old_alias.close_owned();
        last_close_ns = now_ns() - begin;
        require(watches(epoll.get()) == 0, "old watch survived final file release");
        epoll_event extra{};
        require(epoll_wait(epoll.get(), &extra, 1, 30) == 0, "old timer notified after final release");
    }
    require(live_fds == 0, "descriptors retained after cleanup");
    std::printf("PX1_ALIAS index=%u policy=%u same_fd=1 delete_errno=%d watches_after_replace=%u old_first=%d new_event=%d watches_after_new_delete=%u old_after_new_delete=%d cookie_ok=1 expiry_reads=3 watches_final=0 post_release_events=0 mutation_ns=%llu last_close_ns=%llu first_lag_ns=%llu new_lag_ns=%llu second_lag_ns=%llu live_fds=%u error=0\n",
        index, unsigned(policy), delete_errno, after_replace, old_first, new_event,
        after_new_delete, old_after_new_delete, (unsigned long long)mutation_ns,
        (unsigned long long)last_close_ns, (unsigned long long)first_lag_ns,
        (unsigned long long)new_lag_ns, (unsigned long long)second_lag_ns, live_fds);
    std::fflush(stdout);
}
int main() {
    unsigned cases = 0;
    try {
        for (unsigned index = 0; index < 32; ++index) {
            run_case(index, Policy(index / 8)); ++cases;
        }
        std::printf("PX1_RESULT cases=%u expected_cases=32 live_fds=%u error=0\n", cases, live_fds);
        return 0;
    } catch (const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n", e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=32 live_fds=%u error=1\n", cases, live_fds);
        return 1;
    }
}
