// SPDX-License-Identifier: GPL-2.0
// Native Linux diagnostic: one-shot registration state during effect rebinding.
#include <sys/epoll.h>
#include <sys/timerfd.h>
#include <poll.h>
#include <fcntl.h>
#include <unistd.h>
#include <time.h>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <string>
#include <stdexcept>
#include <system_error>

enum Policy { retain_disabled, add_original_mask, modify_original_mask,
              add_observed_mask, modify_observed_mask };
enum Kind { timer_source, pipe_source };
constexpr uint32_t original_mask = EPOLLIN | EPOLLONESHOT;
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
    int fd_ = -1;
public:
    Fd() = default;
    explicit Fd(int fd) { adopt(fd); }
    Fd(const Fd &) = delete;
    Fd &operator=(const Fd &) = delete;
    ~Fd() { close_owned(); }
    void adopt(int fd) {
        require(fd_ < 0, "descriptor already owned");
        if (fd < 0) throw std::system_error(errno, std::generic_category(), "create descriptor");
        fd_ = fd; ++live_fds;
    }
    void close_owned() {
        if (fd_ >= 0) { close(fd_); fd_ = -1; --live_fds; }
    }
    int get() const { return fd_; }
};
struct Source {
    Kind kind;
    Fd reader, writer;
    explicit Source(Kind k) : kind(k) {
        if (kind == timer_source) {
            reader.adopt(timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC));
        } else {
            int ends[2];
            if (pipe2(ends, O_NONBLOCK | O_CLOEXEC))
                throw std::system_error(errno, std::generic_category(), "pipe2");
            reader.adopt(ends[0]); writer.adopt(ends[1]);
        }
    }
    void make_ready() {
        if (kind == pipe_source) {
            require(write(writer.get(), "x", 1) == 1, "pipe write failed");
        } else {
            const uint64_t deadline = now_ns() + 10000000;
            itimerspec spec{};
            spec.it_value = {time_t(deadline / 1000000000), long(deadline % 1000000000)};
            require(timerfd_settime(reader.get(), TFD_TIMER_ABSTIME, &spec, nullptr) == 0,
                    "timer arm failed");
        }
    }
    void require_ready() const {
        pollfd p{reader.get(), POLLIN, 0};
        int ret;
        do { ret = poll(&p, 1, 300); } while (ret < 0 && errno == EINTR);
        require(ret == 1 && (p.revents & POLLIN), "source progress not retained");
    }
    void drain() {
        if (kind == timer_source) {
            uint64_t count = 0;
            require(read(reader.get(), &count, sizeof(count)) == sizeof(count) && count == 1,
                    "timer expiry lost or duplicated");
        } else {
            char byte = 0;
            require(read(reader.get(), &byte, 1) == 1 && byte == 'x', "pipe byte changed");
            require(read(reader.get(), &byte, 1) == 0, "pipe EOF absent");
        }
    }
};
static void control(int epoll, int operation, int source, uint32_t mask, uint64_t cookie) {
    epoll_event event{};
    event.events = mask; event.data.u64 = cookie;
    if (epoll_ctl(epoll, operation, source, &event))
        throw std::system_error(errno, std::generic_category(), "epoll_ctl");
}
static uint32_t watch_mask(int epoll, int source) {
    std::ifstream file("/proc/self/fdinfo/" + std::to_string(epoll));
    require(file.is_open(), "epoll fdinfo unavailable");
    std::string line;
    unsigned watches = 0, events = 0;
    while (std::getline(file, line)) {
        int fd = -1;
        unsigned mask = 0;
        if (std::sscanf(line.c_str(), "tfd: %d events: %x", &fd, &mask) == 2) {
            require(fd == source, "unexpected watched descriptor");
            ++watches; events = mask;
        }
    }
    require(watches == 1, "registration missing or duplicated");
    return events;
}
static int observe(int epoll, uint64_t cookie, uint32_t needed) {
    epoll_event events[2]{};
    int count = epoll_wait(epoll, events, 2, 0);
    require(count == 0 || count == 1, "unexpected event multiplicity");
    if (count)
        require(events[0].data.u64 == cookie && (events[0].events & needed) == needed,
                "event identity or mask changed");
    return count;
}
static void run_case(unsigned index, Kind kind, Policy policy) {
    int replay = 0, hangup = 0;
    uint32_t observed_mask = 0, rebound_mask = 0;
    uint64_t mutation_ns = 0, rearm_ns = 0;
    {
        Source reference(kind), candidate(kind);
        Fd reference_epoll(epoll_create1(EPOLL_CLOEXEC));
        Fd candidate_epoll(epoll_create1(EPOLL_CLOEXEC));
        const uint64_t old_cookie = 0x3333000000000000ULL + index;
        const uint64_t new_cookie = 0x4444000000000000ULL + index;
        control(reference_epoll.get(), EPOLL_CTL_ADD, reference.reader.get(), original_mask, old_cookie);
        control(candidate_epoll.get(), EPOLL_CTL_ADD, candidate.reader.get(), original_mask, old_cookie);
        reference.make_ready(); candidate.make_ready();
        reference.require_ready(); candidate.require_ready();
        require(observe(reference_epoll.get(), old_cookie, EPOLLIN) == 1 &&
                observe(candidate_epoll.get(), old_cookie, EPOLLIN) == 1,
                "initial one-shot delivery absent");
        observed_mask = watch_mask(candidate_epoll.get(), candidate.reader.get());
        require(observed_mask == EPOLLONESHOT &&
                watch_mask(reference_epoll.get(), reference.reader.get()) == observed_mask,
                "delivered watch was not disabled");
        require(observe(reference_epoll.get(), old_cookie, EPOLLIN) == 0 &&
                observe(candidate_epoll.get(), old_cookie, EPOLLIN) == 0,
                "one-shot delivered again without rearm");

        const bool copied = policy == add_observed_mask || policy == modify_observed_mask;
        uint64_t begin = now_ns();
        if (policy != retain_disabled) {
            const bool add = policy == add_original_mask || policy == add_observed_mask;
            if (add)
                control(candidate_epoll.get(), EPOLL_CTL_DEL, candidate.reader.get(), 0, 0);
            control(candidate_epoll.get(), add ? EPOLL_CTL_ADD : EPOLL_CTL_MOD,
                    candidate.reader.get(), copied ? observed_mask : original_mask, new_cookie);
            mutation_ns = now_ns() - begin;
        }
        rebound_mask = watch_mask(candidate_epoll.get(), candidate.reader.get());
        uint32_t expected_mask = policy == retain_disabled ? uint32_t(EPOLLONESHOT) :
            (EPOLLONESHOT | EPOLLERR | EPOLLHUP | (copied ? 0U : uint32_t(EPOLLIN)));
        require(rebound_mask == expected_mask, "unexpected implicit watch bits");
        const uint64_t current_cookie = policy == retain_disabled ? old_cookie : new_cookie;
        reference.require_ready(); candidate.require_ready();
        replay = observe(candidate_epoll.get(), current_cookie, EPOLLIN);
        require(replay == int(policy == add_original_mask || policy == modify_original_mask),
                "unexpected progress replay");
        require(observe(reference_epoll.get(), old_cookie, EPOLLIN) == 0,
                "reference rearmed unexpectedly");

        if (kind == pipe_source) {
            reference.writer.close_owned(); candidate.writer.close_owned();
            hangup = observe(candidate_epoll.get(), current_cookie, EPOLLHUP);
            require(hangup == int(copied), "unexpected hangup delivery");
            require(observe(reference_epoll.get(), old_cookie, EPOLLHUP) == 0,
                    "disabled reference reported hangup");
        }
        require(observe(candidate_epoll.get(), current_cookie, EPOLLIN) == 0,
                "watch delivered repeatedly");
        // Explicit application rearm is allowed to report the still-unread progress.
        control(reference_epoll.get(), EPOLL_CTL_MOD, reference.reader.get(), original_mask, new_cookie);
        require(observe(reference_epoll.get(), new_cookie, EPOLLIN) == 1, "reference explicit rearm failed");
        begin = now_ns();
        control(candidate_epoll.get(), EPOLL_CTL_MOD, candidate.reader.get(), original_mask, new_cookie);
        require(observe(candidate_epoll.get(), new_cookie, EPOLLIN) == 1, "candidate explicit rearm failed");
        rearm_ns = now_ns() - begin;
        reference.drain(); candidate.drain();
        require(observe(reference_epoll.get(), new_cookie, EPOLLIN) == 0 &&
                observe(candidate_epoll.get(), new_cookie, EPOLLIN) == 0,
                "event survived explicit delivery and drain");
        control(reference_epoll.get(), EPOLL_CTL_DEL, reference.reader.get(), 0, 0);
        control(candidate_epoll.get(), EPOLL_CTL_DEL, candidate.reader.get(), 0, 0);
    }
    require(live_fds == 0, "descriptors retained after cleanup");
    std::printf("PX1_ONESHOT index=%u kind=%u policy=%u observed_mask=%u rebound_mask=%u replay=%d hangup=%d reference_replay=0 reference_hangup=0 explicit_rearm=1 progress_read=1 cookie_ok=1 mutation_ns=%llu rearm_ns=%llu live_fds=%u error=0\n",
        index, unsigned(kind), unsigned(policy), observed_mask, rebound_mask, replay, hangup,
        (unsigned long long)mutation_ns, (unsigned long long)rearm_ns, live_fds);
    std::fflush(stdout);
}
int main() {
    unsigned cases = 0;
    try {
        for (unsigned index = 0; index < 80; ++index) {
            run_case(index, Kind(index / 40), Policy((index % 40) / 8)); ++cases;
        }
        std::printf("PX1_RESULT cases=%u expected_cases=80 live_fds=%u error=0\n", cases, live_fds);
        return 0;
    } catch (const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n", e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=80 live_fds=%u error=1\n", cases, live_fds);
        return 1;
    }
}
