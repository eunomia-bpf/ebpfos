#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>

struct Report { unsigned long long begin, end; unsigned int bad; };
static unsigned long long now() {
 return std::chrono::duration_cast<std::chrono::nanoseconds>(
  std::chrono::steady_clock::now().time_since_epoch()).count();
}
static bool roundtrip(int fd, unsigned int tag) {
 char input[256], output[256];
 for (unsigned int i = 0; i < sizeof(input); ++i) input[i] = char((i+tag)%251);
 return write(fd, input, sizeof(input)) == sizeof(input) &&
        read(fd, output, sizeof(output)) == sizeof(output) &&
        !std::memcmp(input, output, sizeof(input));
}
int main() {
 setbuf(stdout, nullptr);
 auto *reports = static_cast<Report *>(mmap(nullptr, 2*sizeof(Report), PROT_READ|PROT_WRITE,
                                          MAP_SHARED|MAP_ANONYMOUS, -1, 0));
 if (reports == MAP_FAILED) return 1;
 prctl(PR_SET_NAME, "px1-a");
 const int inherited = open("/dev/px1pipe", O_RDWR|O_NONBLOCK);
 if (inherited < 0 || ioctl(inherited, 0) != 1) return 2;
 prctl(PR_SET_NAME, "px1-b");
 int ready[2], go[2];
 if (pipe(ready) || pipe(go)) return 3;
 pid_t children[2];
 for (unsigned int t = 0; t < 2; ++t) {
  children[t] = fork();
  if (children[t] < 0) return 4;
  if (!children[t]) {
   close(ready[0]); close(go[1]);
   prctl(PR_SET_NAME, t ? "px1-b" : "px1-a");
   if (t && (ioctl(inherited, 0) != 1 || !roundtrip(inherited, 42))) ++reports[t].bad;
   close(inherited);
   const int fd = open("/dev/px1pipe", O_RDWR|O_NONBLOCK);
   if (fd < 0 || ioctl(fd, 0) != int(t+1)) _exit(5);
   char byte = 0;
   if (write(ready[1], &byte, 1) != 1 || read(go[0], &byte, 1) != 1) _exit(6);
   reports[t].begin = now();
   for (unsigned int i = 0; i < 10000; ++i) {
    if (i == 5000 && !t) {
     prctl(PR_SET_NAME, "px1-b");
     const int changed = open("/dev/px1pipe", O_RDWR|O_NONBLOCK);
     if (changed < 0 || ioctl(changed, 0) != 2 || ioctl(fd, 0) != 1) ++reports[t].bad;
     if (changed >= 0) close(changed);
    }
    if (!roundtrip(fd, i+t*10000)) ++reports[t].bad;
   }
   reports[t].end = now();
   std::printf("PX1_PROCESS creator_view=%u iterations=10000 elapsed_ns=%llu bad=%u\n",
               t+1, reports[t].end-reports[t].begin, reports[t].bad);
   close(fd);
   _exit(reports[t].bad ? 7 : 0);
  }
 }
 close(ready[1]); close(go[0]);
 char byte = 0;
 for (int i = 0; i < 2; ++i) if (read(ready[0], &byte, 1) != 1) return 8;
 for (int i = 0; i < 2; ++i) if (write(go[1], &byte, 1) != 1) return 9;
 unsigned int bad = 0;
 for (auto child : children) {
  int status = 0;
  if (waitpid(child, &status, 0) != child || !WIFEXITED(status) || WEXITSTATUS(status)) ++bad;
 }
 const auto begin = std::max(reports[0].begin, reports[1].begin);
 const auto end = std::min(reports[0].end, reports[1].end);
 const auto overlap = end > begin ? end-begin : 0;
 std::printf("PX1_CLIENT overlap_ns=%llu inherited_object_view=1 task_view_after_change=2 bad=%u\n", overlap, bad);
 close(inherited); close(ready[0]); close(go[1]);
 munmap(reports, 2*sizeof(Report));
 return bad || !overlap ? 1 : 0;
}
