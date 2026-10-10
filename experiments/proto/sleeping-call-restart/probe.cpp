#include <atomic>
#include <chrono>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <stdexcept>
#include <string>
#include <thread>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <sys/ioctl.h>
#include <unistd.h>

static uint64_t now() {
 return std::chrono::duration_cast<std::chrono::nanoseconds>(
  std::chrono::steady_clock::now().time_since_epoch()).count();
}
static void interrupt(int) { }
static void require(bool ok, const char *message) {
 if (!ok) throw std::runtime_error(message);
}
static void wait_done(const std::atomic<bool> &done) {
 const auto deadline = now()+2000000000;
 while (!done.load()) {
  require(now() < deadline, "interrupted write did not return");
  std::this_thread::sleep_for(std::chrono::microseconds(100));
 }
}
__attribute__((noinline)) static ssize_t old_call(int fd, const std::string &data) {
 return write(fd, data.data(), data.size());
}
__attribute__((noinline)) static ssize_t new_call(int fd, const char *data, size_t size) {
 return write(fd, data, size);
}
static size_t test(int mode) {
 int fds[2];
 require(pipe(fds) == 0, "pipe");
 require(fcntl(fds[1], F_SETPIPE_SZ, 4096) == 4096, "pipe capacity");
 require(fcntl(fds[0], F_SETFL, O_NONBLOCK) == 0, "nonblocking reader");
 const std::string input = std::string(4096, 'A')+std::string(4096, 'B');
 std::atomic<bool> done{false};
 ssize_t old_result = -1, next_result = 0;
 std::thread old([&] { old_result = old_call(fds[1], input); done = true; });
 const auto deadline = now()+2000000000;
 int available = 0;
 do {
  require(ioctl(fds[0], FIONREAD, &available) == 0, "queued bytes");
  require(now() < deadline && !done.load(), "write must remain blocked");
  std::this_thread::sleep_for(std::chrono::microseconds(100));
 } while (available != 4096);
 const auto request = now();
 uint64_t retired = 0;
 if (mode == 0) std::this_thread::sleep_for(std::chrono::milliseconds(150));
 else {
  require(pthread_kill(old.native_handle(), SIGUSR1) == 0, "interrupt sleeper");
  wait_done(done);
  old.join();
  retired = now();
  require(old_result == 4096, "native write should return partial progress");
 }
 std::thread replacement;
 if (mode != 0) {
  done = false;
  const size_t offset = mode == 2 ? size_t(old_result) : 0;
  replacement = std::thread([&,offset] {
   next_result = new_call(fds[1], input.data()+offset, input.size()-offset);
   done = true;
  });
 }
 std::string output;
 char buffer[4096];
 const auto read_deadline = now()+2000000000;
 for (;;) {
  const ssize_t n = read(fds[0], buffer, sizeof(buffer));
  if (n > 0) output.append(buffer, size_t(n));
  else {
   require(n < 0 && errno == EAGAIN, "pipe read");
   if (done.load()) break;
   require(now() < read_deadline, "writer timed out");
   std::this_thread::sleep_for(std::chrono::microseconds(100));
  }
 }
 if (mode == 0) { old.join(); retired = now(); }
 else replacement.join();
 close(fds[0]); close(fds[1]);
 const bool equal = output == input;
 const size_t duplicate = output.size()-input.size();
 std::printf("PX1_SLEEP mode=%d first_queued=%d old_return=%zd new_return=%zd retire_ns=%llu bytes=%zu duplicate=%zu equal_native=%u\n",
  mode, available, old_result, next_result, (unsigned long long)(retired-request),
  output.size(), duplicate, equal);
 require(mode == 1 ? output == std::string(4096, 'A')+input : equal,
         "unexpected byte sequence");
 return duplicate;
}
int main() {
 try {
  struct sigaction sa{};
  sa.sa_handler = interrupt;
  sigemptyset(&sa.sa_mask);
  require(sigaction(SIGUSR1, &sa, nullptr) == 0, "signal handler");
  test(0);
  const auto duplicate = test(1);
  test(2);
  std::printf("PX1_RESULT baseline_preserved=1 naive_duplicate_bytes=%zu progress_resume_preserved=1\n", duplicate);
  return duplicate == 4096 ? 0 : 1;
 } catch (const std::exception &e) { std::printf("PX1_ERROR %s\n", e.what()); return 1; }
}
