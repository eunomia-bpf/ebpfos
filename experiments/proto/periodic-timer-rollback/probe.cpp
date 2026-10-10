// SPDX-License-Identifier: GPL-2.0
// Native timerfd rollback diagnostic, isolated from the product path.
#include <sys/timerfd.h>
#include <poll.h>
#include <unistd.h>
#include <time.h>
#include <cerrno>
#include <cstdio>
#include <cstdint>
#include <stdexcept>
#include <system_error>

constexpr uint64_t period_ns = 100000000;
constexpr unsigned repeats = 4;
enum Policy { retain_registration, schedule_only, save_unread_count };
static unsigned live_fds;
static void require(bool ok, const char *message) {
    if (!ok) throw std::runtime_error(message);
}
static uint64_t now_ns() {
    timespec t{};
    if (clock_gettime(CLOCK_MONOTONIC, &t))
        throw std::system_error(errno, std::generic_category(), "clock_gettime");
    return uint64_t(t.tv_sec) * 1000000000 + t.tv_nsec;
}
static timespec time_spec(uint64_t ns) {
    return {time_t(ns / 1000000000), long(ns % 1000000000)};
}
static uint64_t ns_value(timespec t) {
    return uint64_t(t.tv_sec) * 1000000000 + t.tv_nsec;
}
static void pause_ms(unsigned ms) {
    timespec t = time_spec(uint64_t(ms) * 1000000);
    while (nanosleep(&t, &t)) {
        if (errno != EINTR)
            throw std::system_error(errno, std::generic_category(), "nanosleep");
    }
}
static uint64_t due(uint64_t at, uint64_t first) {
    return at < first ? 0 : (at - first) / period_ns + 1;
}
class Timer {
    int fd_;
public:
    Timer() : fd_(timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC)) {
        if (fd_ < 0) throw std::system_error(errno, std::generic_category(), "timerfd_create");
        ++live_fds;
    }
    Timer(const Timer &) = delete;
    Timer &operator=(const Timer &) = delete;
    ~Timer() { close(fd_); --live_fds; }
    int descriptor() const { return fd_; }
    void arm(uint64_t first) {
        itimerspec spec{time_spec(period_ns), time_spec(first)};
        if (timerfd_settime(fd_, TFD_TIMER_ABSTIME, &spec, nullptr))
            throw std::system_error(errno, std::generic_category(), "arm timer");
    }
    void disarm() {
        itimerspec spec{};
        if (timerfd_settime(fd_, 0, &spec, nullptr))
            throw std::system_error(errno, std::generic_category(), "disarm timer");
    }
    itimerspec schedule() {
        itimerspec spec{};
        if (timerfd_gettime(fd_, &spec))
            throw std::system_error(errno, std::generic_category(), "get timer schedule");
        return spec;
    }
    bool readable() {
        pollfd p{fd_, POLLIN, 0};
        int ret;
        do { ret = poll(&p, 1, 0); } while (ret < 0 && errno == EINTR);
        require(ret >= 0 && !(p.revents & (POLLERR | POLLNVAL)), "readiness probe failed");
        return p.revents & POLLIN;
    }
    struct Read { uint64_t count, begin, end; };
    Read read_count() {
        pollfd p{fd_, POLLIN, 0};
        int ret;
        do { ret = poll(&p, 1, 2000); } while (ret < 0 && errno == EINTR);
        require(ret == 1 && (p.revents & POLLIN), "timer read timed out");
        uint64_t count = 0;
        uint64_t begin = now_ns();
        ssize_t size;
        do { size = read(fd_, &count, sizeof(count)); } while (size < 0 && errno == EINTR);
        uint64_t end = now_ns();
        require(size == sizeof(count) && count, "expiry count read failed");
        return {count, begin, end};
    }
};
struct OldState { uint32_t id; uint64_t ticks, deadline; };
struct Candidate { uint64_t deadline, ticks; uint32_t added, id; };
static bool equal(const OldState &a, const OldState &b) {
    return a.id == b.id && a.ticks == b.ticks && a.deadline == b.deadline;
}
static void run_case(unsigned index, Policy policy, unsigned fail_after) {
    uint64_t drained = 0, pending_before, reported, reference_count, lost;
    uint64_t disarm_ns = 0, abort_ns, warmup_ns;
    unsigned ready_after_prepare, fields_written = 0;
    {
        Timer reference, component;
        int original_fd = component.descriptor();
        uint64_t first = now_ns() + period_ns;
        reference.arm(first); component.arm(first);
        auto initial = component.read_count();
        require(due(initial.begin, first) == initial.count &&
                due(initial.end, first) == initial.count, "initial read crossed phase boundary");
        OldState old{index + 1, initial.count, first + initial.count * period_ns};
        uint64_t warmup_begin = now_ns();
        pause_ms(350); // Accumulate unread periods before the migration attempt.
        warmup_ns = now_ns() - warmup_begin;
        uint64_t query_begin = now_ns();
        auto schedule = component.schedule();
        uint64_t query_end = now_ns();
        uint64_t elapsed = due(query_end, first);
        require(elapsed == due(query_begin, first), "schedule query crossed phase boundary");
        pending_before = elapsed - old.ticks;
        require(pending_before >= 3 && component.readable(), "no unread periodic backlog");
        require(ns_value(schedule.it_interval) == period_ns, "interval changed");
        // Recover the exact phase from its known origin, rather than adding
        // a relative gettime result to a later userspace clock sample.
        old.deadline = first + elapsed * period_ns;
        require(ns_value(schedule.it_value) <= old.deadline - query_begin &&
                ns_value(schedule.it_value) >= old.deadline - query_end,
                "gettime schedule disagreed with known phase");
        uint64_t abort_begin = now_ns();
        if (policy == save_unread_count) {
            auto unread = component.read_count();
            require(due(unread.begin, first) == elapsed && due(unread.end, first) == elapsed,
                    "drain crossed phase boundary");
            drained = unread.count;
            require(drained == pending_before, "drain lost pending expiries");
            old.ticks += drained;
        }
        if (policy != retain_registration) {
            uint64_t begin = now_ns();
            component.disarm();
            disarm_ns = now_ns() - begin;
            require(!component.readable(), "disarmed timer retained readiness");
        }
        ready_after_prepare = component.readable();
        require(ready_after_prepare == (policy == retain_registration), "unexpected prepared readiness");
        const OldState checkpoint = old;
        Candidate candidate{};
        candidate.added = 17;
        candidate.id = old.id; ++fields_written;
        pause_ms(10); // Failure occurs while the candidate is incomplete.
        if (fail_after >= 2) { candidate.ticks = old.ticks; ++fields_written; }
        if (fail_after >= 3) { candidate.deadline = old.deadline; ++fields_written; }
        require(fields_written == fail_after && candidate.id == old.id &&
                candidate.ticks == (fail_after >= 2 ? old.ticks : 0) &&
                candidate.deadline == (fail_after >= 3 ? old.deadline : 0),
                "failure was not injected after the requested field");
        candidate = {}; // Discard unpublished state; old code remains selected.
        require(equal(old, checkpoint), "candidate writes changed old fields");
        require(now_ns() < old.deadline, "attempt crossed the next deadline");
        if (policy != retain_registration) component.arm(old.deadline);
        abort_ns = now_ns() - abort_begin;
        require(component.descriptor() == original_fd, "rollback changed the timer object");
        auto resumed = component.read_count();
        auto oracle = reference.read_count();
        uint64_t expected = due(oracle.end, first);
        require(due(resumed.begin, first) == expected, "comparison crossed phase boundary");
        require(oracle.count == expected, "reference disagreed with observed phase");
        reported = old.ticks + resumed.count;
        reference_count = oracle.count;
        if (policy == schedule_only)
            require(reference_count - reported == pending_before, "negative lost a different count");
        else
            require(reported == reference_count, "rollback lost or duplicated expiries");
        lost = reference_count - reported;
        require(equal(old, checkpoint), "resumption changed retained checkpoint fields");
    }
    require(live_fds == 0, "timer descriptors retained after cleanup");
    std::printf("PX1_TIMER_ABORT index=%u policy=%u fail_after=%u fields_written=%u pending_before=%llu drained=%llu prepared_ready=%u reported=%llu reference=%llu lost=%llu old_fields_intact=1 candidate_published=0 phase_preserved=1 disarm_ns=%llu warmup_ns=%llu abort_ns=%llu live_fds=%u error=0\n",
        index, unsigned(policy), fail_after, fields_written,
        (unsigned long long)pending_before, (unsigned long long)drained, ready_after_prepare,
        (unsigned long long)reported, (unsigned long long)reference_count, (unsigned long long)lost,
        (unsigned long long)disarm_ns, (unsigned long long)warmup_ns,
        (unsigned long long)abort_ns, live_fds);
    std::fflush(stdout);
}
int main() {
    unsigned cases = 0;
    try {
        for (unsigned policy = 0; policy < 3; ++policy)
            for (unsigned fail_after = 1; fail_after <= 3; ++fail_after)
                for (unsigned repeat = 0; repeat < repeats; ++repeat) {
                    run_case(cases, Policy(policy), fail_after); ++cases;
                }
        std::printf("PX1_RESULT cases=%u expected_cases=36 live_fds=%u error=0\n", cases, live_fds);
        return 0;
    } catch (const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n", e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=36 live_fds=%u error=1\n", cases, live_fds);
        return 1;
    }
}
