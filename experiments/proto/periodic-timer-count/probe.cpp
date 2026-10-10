// SPDX-License-Identifier: GPL-2.0
// Native Linux timerfd diagnostic; no replacement code on the product path.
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
constexpr unsigned repeats = 8;
enum Policy { retain_timer, reset_interval, phase_count_notifications, phase_count_expiries };
static unsigned live_fds;

static void require(bool condition, const char *message) {
    if (!condition) throw std::runtime_error(message);
}
static uint64_t now_ns() {
    timespec ts{};
    if (clock_gettime(CLOCK_MONOTONIC, &ts))
        throw std::system_error(errno, std::generic_category(), "clock_gettime");
    return uint64_t(ts.tv_sec) * 1000000000 + ts.tv_nsec;
}
static timespec as_timespec(uint64_t ns) {
    return {time_t(ns / 1000000000), long(ns % 1000000000)};
}
static void pause_ms(unsigned ms) {
    timespec delay = as_timespec(uint64_t(ms) * 1000000);
    while (nanosleep(&delay, &delay)) {
        if (errno != EINTR)
            throw std::system_error(errno, std::generic_category(), "nanosleep");
    }
}
class Timer {
    int fd_ = -1;
public:
    Timer() {
        fd_ = timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK | TFD_CLOEXEC);
        if (fd_ < 0) throw std::system_error(errno, std::generic_category(), "timerfd_create");
        ++live_fds;
    }
    Timer(const Timer &) = delete;
    Timer &operator=(const Timer &) = delete;
    ~Timer() { close_timer(); }
    void close_timer() {
        if (fd_ >= 0) { close(fd_); fd_ = -1; --live_fds; }
    }
    void arm(uint64_t first, bool absolute) {
        itimerspec spec{};
        spec.it_value = as_timespec(first);
        spec.it_interval = as_timespec(period_ns);
        if (timerfd_settime(fd_, absolute ? TFD_TIMER_ABSTIME : 0, &spec, nullptr))
            throw std::system_error(errno, std::generic_category(), "timerfd_settime");
    }
    struct Read { uint64_t count, begin, end; };
    Read read_count() {
        pollfd p{fd_, POLLIN, 0};
        int ret;
        do { ret = poll(&p, 1, 2000); } while (ret < 0 && errno == EINTR);
        require(ret == 1 && (p.revents & POLLIN), "timer notification timeout or poll failure");
        uint64_t count = 0;
        ssize_t size;
        const uint64_t begin = now_ns();
        do { size = read(fd_, &count, sizeof(count)); } while (size < 0 && errno == EINTR);
        const uint64_t end = now_ns();
        require(size == sizeof(count) && count > 0, "timerfd count read failed");
        return {count, begin, end};
    }
};
struct OldState { uint32_t id; uint64_t ticks, next_deadline; };
struct NewState { uint64_t next_deadline, ticks; uint32_t added, id; };

static uint64_t due(uint64_t now, uint64_t first) {
    return now < first ? 0 : (now - first) / period_ns + 1;
}
static void run_case(unsigned index, Policy policy) {
    uint64_t old_count, new_count, reference_count, reported_count, expected_count;
    uint64_t close_ns = 0, switch_ns = 0, arm_ns = 0, read_begin, read_end;
    uint64_t pause_begin, actual_pause_ns, phase_ns;
    int64_t phase_shift_ns = 0;
    {
        Timer reference, component;
        const uint64_t first = now_ns() + period_ns;
        reference.arm(first, true);
        component.arm(first, true);
        const auto initial = component.read_count();
        old_count = initial.count;
        // A delayed first read may contain multiple expiries; retain them all.
        require(due(initial.begin, first) == old_count && due(initial.end, first) == old_count,
                "initial read crossed another phase boundary");
        OldState old{index + 1, old_count, first + old_count * period_ns};
        NewState replacement{};
        uint64_t switch_begin = now_ns();
        if (policy != retain_timer) {
            const uint64_t close_begin = now_ns();
            component.close_timer(); // No further old notification producer.
            close_ns = now_ns() - close_begin;
            replacement.next_deadline = old.next_deadline;
            replacement.ticks = old.ticks;
            replacement.id = old.id;
            replacement.added = 17;
            old = {}; // The resumed version must use the transferred fields.
        }
        pause_begin = now_ns();
        pause_ms(350);
        actual_pause_ns = now_ns() - pause_begin;
        phase_ns = policy == retain_timer ? old.next_deadline : replacement.next_deadline;
        require(now_ns() > phase_ns + 2 * period_ns, "pause did not cross several deadlines");
        if (policy == retain_timer) {
            switch_ns = now_ns() - switch_begin;
            const auto next = component.read_count();
            const auto oracle = reference.read_count();
            new_count = next.count;
            reference_count = oracle.count;
            read_begin = next.begin;
            read_end = oracle.end;
            reported_count = old.ticks + new_count;
        } else {
            Timer resumed;
            arm_ns = now_ns();
            resumed.arm(policy == reset_interval ? arm_ns + period_ns : phase_ns, true);
            switch_ns = now_ns() - switch_begin;
            const auto next = resumed.read_count();
            const auto oracle = reference.read_count();
            new_count = next.count;
            reference_count = oracle.count;
            read_begin = next.begin;
            read_end = oracle.end;
            reported_count = replacement.ticks +
                (policy == phase_count_notifications ? 1 : new_count);
            require(replacement.id == index + 1 && replacement.added == 17 &&
                    replacement.ticks == old_count && replacement.next_deadline == phase_ns,
                    "transferred fields changed");
            if (policy == reset_interval)
                phase_shift_ns = int64_t((arm_ns - first) % period_ns);
        }
        expected_count = due(read_end, first);
        // Reject a boundary-crossing comparison instead of attributing two
        // different source observation times to migration behavior.
        require(due(read_begin, first) == expected_count, "reference read crossed phase boundary");
        require(reference_count == expected_count, "reference count disagreed with observed time");
        if (policy == retain_timer || policy == phase_count_expiries)
            require(reported_count == reference_count, "retained phase/count lost expiries");
        else
            require(reported_count < reference_count, "negative control did not lose expiries");
        require(policy == reset_interval || new_count >= 3, "missed periods were not accumulated");
        require(policy != reset_interval || new_count == 1, "reset control gained extra expiries");
    }
    require(live_fds == 0, "timer descriptors retained after cleanup");
    std::printf("PX1_PERIODIC index=%u policy=%u old_count=%llu new_count=%llu reported=%llu reference=%llu expected=%llu lost=%llu close_ns=%llu pause_ns=%llu switch_ns=%llu phase_shift_ns=%lld live_fds=%u error=0\n",
        index, unsigned(policy), (unsigned long long)old_count, (unsigned long long)new_count,
        (unsigned long long)reported_count, (unsigned long long)reference_count,
        (unsigned long long)expected_count, (unsigned long long)(reference_count - reported_count),
        (unsigned long long)close_ns, (unsigned long long)actual_pause_ns,
        (unsigned long long)switch_ns, (long long)phase_shift_ns, live_fds);
}
int main() {
    unsigned cases = 0;
    try {
        for (unsigned index = 0; index < repeats * 4; ++index) {
            run_case(index, Policy(index / repeats));
            ++cases;
        }
        std::printf("PX1_RESULT cases=%u expected_cases=%u live_fds=%u error=0\n",
                    cases, repeats * 4, live_fds);
        return 0;
    } catch (const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n", e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=%u live_fds=%u error=1\n",
                    cases, repeats * 4, live_fds);
        return 1;
    }
}
