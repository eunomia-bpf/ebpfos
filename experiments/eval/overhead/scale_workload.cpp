// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <signal.h>
#include <termios.h>
#include <linux/perf_event.h>
#include <linux/bpf.h>
#include <time.h>
#include <vector>
#include <string>
#include <dirent.h>
#include <grp.h>
#include <sys/mount.h>
#include <linux/kd.h>

static int waited(pid_t p) {
 int status = 0; pid_t r;
 do { r = waitpid(p, &status, 0); } while (r < 0 && errno == EINTR);
 return r != p || !WIFEXITED(status) || WEXITSTATUS(status);
}
static int signals() {
 sigset_t requested, original;
 sigemptyset(&requested); sigaddset(&requested, SIGUSR1); sigaddset(&requested, SIGRTMIN);
 if (sigprocmask(SIG_BLOCK, &requested, &original)) return 1;
 unsigned errors = 0;
 for (unsigned i = 0; i < 32 && !errors; ++i) {
  siginfo_t info{};
  if (kill(getpid(), SIGUSR1) || sigwaitinfo(&requested, &info) != SIGUSR1 ||
      info.si_signo != SIGUSR1 || info.si_code != SI_USER ||
      info.si_pid != getpid() || info.si_uid != getuid()) { ++errors; break; }
  sigval value{}; value.sival_int = 1000 + i;
  if (sigqueue(getpid(), SIGRTMIN, value) || sigwaitinfo(&requested, &info) != SIGRTMIN ||
      info.si_signo != SIGRTMIN || info.si_code != SI_QUEUE ||
      info.si_pid != getpid() || info.si_uid != getuid() ||
      info.si_value.sival_int != value.sival_int) { ++errors; break; }
  pid_t child = fork();
  if (!child) _exit(i);
  if (child < 0 || waitid(P_PID, child, &info, WEXITED) ||
      info.si_signo != SIGCHLD || info.si_code != CLD_EXITED ||
      info.si_pid != child || info.si_uid != getuid() || info.si_status != int(i)) ++errors;
 }
 errors += sigprocmask(SIG_SETMASK, &original, nullptr) != 0;
 if (!errors) puts("signals 32 user, 32 queued and 32 child-exit records; sender, code, payload and status checked");
 return errors ? 1 : 0;
}
static int files() {
 unsigned char expected[4096], actual[4096];
 for (unsigned i = 0; i < sizeof(expected); ++i) expected[i] = (i * 37 + 11) & 255;
 for (unsigned i = 0; i < 256; ++i) {
  int fd = open("/tmp/scale-file", O_RDWR | O_CREAT | O_TRUNC, 0600);
  struct stat st{};
  if (fd < 0 || write(fd, expected, sizeof(expected)) != sizeof(expected) ||
      fstat(fd, &st) || st.st_size != sizeof(expected) || lseek(fd, 0, SEEK_SET) ||
      read(fd, actual, sizeof(actual)) != sizeof(actual) || memcmp(expected, actual, sizeof(actual)) ||
      fsync(fd) || ftruncate(fd, 17) || fstat(fd, &st) || st.st_size != 17 || close(fd) ||
      rename("/tmp/scale-file", "/tmp/scale-renamed") || unlink("/tmp/scale-renamed")) return 1;
 }
 int input = open("/tmp/scale-copy-in",O_RDWR|O_CREAT|O_TRUNC,0600);
 int output = open("/tmp/scale-copy-out",O_RDWR|O_CREAT|O_TRUNC,0600);
 if(input<0 || output<0 || write(input,expected,sizeof(expected))!=sizeof(expected))return 1;
 for(unsigned i=0;i<64;++i) {
  off_t from=0,to=0;struct stat st{};
  if(ftruncate(output,0) ||
     syscall(SYS_copy_file_range,input,&from,output,&to,sizeof(expected),0)!=sizeof(expected) ||
     from!=sizeof(expected) || to!=sizeof(expected) ||
     lseek(input,0,SEEK_CUR)!=sizeof(expected) || lseek(output,0,SEEK_CUR)!=0 ||
     fstat(output,&st) || st.st_size!=sizeof(expected) ||
     pread(output,actual,sizeof(actual),0)!=sizeof(actual) ||
     memcmp(expected,actual,sizeof(actual)))return 1;
 }
 if(close(input) || close(output) || unlink("/tmp/scale-copy-in") || unlink("/tmp/scale-copy-out"))return 1;
 puts("files 256 4096-byte roundtrips and 64 kernel copies; contents, lengths, offsets, rename, unlink checked"); return 0;
}
static int tmpfs_files() {
 const char *directory="/tmp/scale-tmpfs", *path="/tmp/scale-tmpfs/value";
 if(mkdir(directory,0700) && errno!=EEXIST)return 1;
 if(mount("none",directory,"tmpfs",0,"size=16m"))return 1;
 unsigned errors=0;
 for(unsigned i=0;i<64 && !errors;++i) {
  uint64_t expected=UINT64_C(0x2468ace000000000)+i, actual=0;
  int fd=open(path,O_CREAT|O_EXCL|O_RDWR,0600);
  struct stat st{};
  if(fd<0) {++errors;break;}
  errors+=write(fd,&expected,sizeof(expected))!=sizeof(expected) ||
      pread(fd,&actual,sizeof(actual),0)!=sizeof(actual) || actual!=expected ||
      fstat(fd,&st) || st.st_size!=sizeof(expected) || (st.st_mode&0777)!=0600 ||
      st.st_nlink!=1;
  errors+=close(fd)!=0;
  errors+=unlink(path)!=0;
 }
 errors+=umount2(directory,0)!=0;
 errors+=rmdir(directory)!=0;
 if(!errors)puts("tmpfs 64 exclusive creates; contents, size, mode, link count, close, unlink and unmount checked");
 return errors?1:0;
}
static bool read_listing(const char *path, size_t chunk, std::string &contents) {
 int fd=open(path,O_RDONLY);
 if(fd<0)return false;
 contents.clear();
 char buffer[4096];
 bool valid=true;
 for(;;) {
  ssize_t n=read(fd,buffer,chunk);
  if(n<0 && errno==EINTR)continue;
  if(n<0) {valid=false;break;}
  if(!n)break;
  contents.append(buffer,size_t(n));
 }
 return close(fd)==0 && valid;
}
static int input_listings() {
 uint64_t digest=UINT64_C(14695981039346656037);
 size_t bytes=0;
 for(const char *path:{"/proc/bus/input/devices","/proc/bus/input/handlers"}) {
  std::string reference,actual;
  if(!read_listing(path,4096,reference) || reference.empty())return 1;
  for(unsigned i=0;i<64;++i) {
   if(!read_listing(path,i%2?17:4096,actual) || actual!=reference)return 1;
  }
  for(unsigned char c:reference) {digest^=c;digest*=UINT64_C(1099511628211);}
  bytes+=reference.size();
 }
 printf("input listings 130 complete reads; 17/4096-byte chunks, contents and EOF checked; bytes=%zu digest=%016llx\n",
        bytes,(unsigned long long)digest);
 return 0;
}
static int access_times() {
 const char *directory="/tmp/scale-atime", *path="/tmp/scale-atime/value";
 if(mkdir(directory,0700) && errno!=EEXIST)return 1;
 if(mount("none",directory,"tmpfs",MS_STRICTATIME,"size=16m"))return 1;
 int fd=open(path,O_CREAT|O_EXCL|O_RDWR,0600);
 uint64_t expected=UINT64_C(0x13579bdf2468ace0),actual=0;
 unsigned errors=fd<0;
 if(!errors)errors+=write(fd,&expected,sizeof(expected))!=sizeof(expected);
 for(unsigned i=0;i<64 && !errors;++i) {
  timespec old[2]={{946684800,0},{946684800,0}};
  struct stat before{},after{};
  errors+=futimens(fd,old)!=0 || fstat(fd,&before)!=0 ||
      before.st_atim.tv_sec!=old[0].tv_sec || before.st_atim.tv_nsec!=0 ||
      pread(fd,&actual,sizeof(actual),0)!=sizeof(actual) || actual!=expected ||
      fstat(fd,&after)!=0 || after.st_atim.tv_sec<=old[0].tv_sec ||
      after.st_mtim.tv_sec!=old[1].tv_sec || after.st_mtim.tv_nsec!=0 ||
      after.st_size!=sizeof(expected) || (after.st_mode&0777)!=0600;
 }
 if(fd>=0)errors+=close(fd)!=0;
 errors+=unlink(path)!=0;
 errors+=umount2(directory,0)!=0;
 errors+=rmdir(directory)!=0;
 if(!errors)puts("atime 64 strict-access-time reads; old timestamp, content, updated access time, unchanged modification time, mode, size and cleanup checked");
 return errors?1:0;
}
static int pipes() {
 int fds[2]; if (pipe(fds)) return 1;
 pid_t p = fork(); if (p < 0) return 1;
 if (!p) {
  close(fds[0]); unsigned char b[128];
  for (unsigned i = 0; i < 4096; ++i) {
   memset(b, i & 255, sizeof(b));
   if (write(fds[1], b, sizeof(b)) != sizeof(b)) _exit(2);
  }
  close(fds[1]); _exit(0);
 }
 close(fds[1]); unsigned char b[128]; int errors = 0;
 for (unsigned i = 0; i < 4096; ++i) {
  unsigned got = 0;
  while (got < sizeof(b)) { ssize_t n = read(fds[0], b + got, sizeof(b) - got); if (n < 0 && errno == EINTR) continue; if (n <= 0) { errors = 1; break; } got += n; }
  if (errors) break;
  for (unsigned j = 0; j < sizeof(b); ++j) if (b[j] != (i & 255)) errors = 1;
 }
 if (!errors && read(fds[0], b, 1) != 0) errors = 1;
 close(fds[0]); errors |= waited(p);
 if (!errors) puts("pipes 4096 128-byte messages; contents and EOF checked"); return errors;
}
static int processes() {
 for (unsigned i = 0; i < 128; ++i) {
  pid_t p = fork(); if (p < 0) return 1;
  if (!p) { execl("/bin/busybox", "busybox", "true", (char *)nullptr); _exit(127); }
  if (waited(p)) return 1;
 }
 puts("processes 128 fork/exec/wait sequences; all statuses checked"); return 0;
}
static int memory() {
 long page = sysconf(_SC_PAGESIZE); auto *p = (unsigned char *)mmap(nullptr, 3 * page, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
 if (p == MAP_FAILED) return 1;
 p[0] = 17; p[page] = 29; p[2 * page] = 43;
 for (unsigned i = 0; i < 1024; ++i)
  if (mprotect(p + page, page, PROT_READ) || p[page] != 29 ||
      mprotect(p + page, page, PROT_READ | PROT_WRITE) || p[0] != 17 || p[2 * page] != 43) return 1;
 if (munmap(p, 3 * page)) return 1;
 puts("memory 2048 protection calls; three page sentinels checked"); return 0;
}
static int syscalls() {
 for (unsigned i = 0; i < 256; ++i) {
  uid_t a, b, c; gid_t x, y, z;
  if (getresuid(&a, &b, &c) || getresgid(&x, &y, &z) ||
      a != getuid() || b != geteuid() || x != getgid() || y != getegid() ||
      setuid(a) || setgid(x) || setreuid(a, b) || setregid(x, y) ||
      setresuid(a, b, c) || setresgid(x, y, z) ||
      syscall(SYS_setfsuid, -1) != b || syscall(SYS_setfsgid, -1) != y ||
      syscall(SYS_tgkill, getpid(), syscall(SYS_gettid), 0) ||
      syscall(SYS_tkill, syscall(SYS_gettid), 0) || sched_yield()) return 1;
  struct rusage ru{}; unsigned cpu = 0;
  if (getrusage(RUSAGE_SELF, &ru) || syscall(SYS_getcpu, &cpu, nullptr, nullptr) || cpu >= 4) return 1;
  errno = 0; if (syscall(SYS_fallocate, -1, 0, 0LL, 4096LL) != -1 || errno != EBADF) return 1;
  errno = 0; if (syscall(SYS_readahead, -1, 0LL, 4096) != -1 || errno != EBADF) return 1;
  if (sched_get_priority_max(SCHED_OTHER) != 0 || sched_get_priority_min(SCHED_OTHER) != 0 ||
      sched_get_priority_max(SCHED_FIFO) != 99 || sched_get_priority_min(SCHED_FIFO) != 1) { puts("priority range mismatch"); return 1; }
  errno = 0; long unshare_rc = syscall(SYS_unshare, 0); int unshare_error = errno;
  if (unshare_rc && !(unshare_rc == -1 && unshare_error == ENOSYS)) { printf("unshare rc=%ld errno=%d\n", unshare_rc, unshare_error); return 1; }
  errno = 0; long iopl_rc = syscall(SYS_iopl, 4); int iopl_error = errno;
  if (iopl_rc != -1 || (iopl_error != EINVAL && iopl_error != ENOSYS && iopl_error != EPERM)) { printf("iopl rc=%ld errno=%d\n", iopl_rc, iopl_error); return 1; }
  errno = 0; long ioperm_rc = syscall(SYS_ioperm, 65536UL, 1UL, 1UL); int ioperm_error = errno;
  if (ioperm_rc != -1 || (ioperm_error != EINVAL && ioperm_error != ENOSYS && ioperm_error != EPERM)) { printf("ioperm rc=%ld errno=%d\n", ioperm_rc, ioperm_error); return 1; }
  if (!i) printf("availability unshare=%ld/%d iopl=%ld/%d ioperm=%ld/%d\n", unshare_rc, unshare_error, iopl_rc, iopl_error, ioperm_rc, ioperm_error);
 }
 puts("syscalls 256 credential, signal-zero, CPU and error-path sets; results checked"); return 0;
}
static int devices() {
 unsigned char value = 37, copy = 0;
 int input = open("/dev/null", O_RDONLY), output = open("/dev/null", O_WRONLY), full = open("/dev/full", O_WRONLY);
 if (input < 0 || output < 0 || full < 0) return 1;
 for (unsigned i = 0; i < 256; ++i) {
  if (read(input, &copy, 1) != 0 || write(output, &value, 1) != 1) return 1;
  errno = 0; if (write(full, &value, 1) != -1 || errno != ENOSPC) return 1;
 }
 close(input); close(output); close(full);
 int master = open("/dev/ptmx", O_RDWR | O_NOCTTY); if (master < 0) return 1;
 unsigned number = 0; int locked = 0;
 if (ioctl(master, TIOCGPTN, &number) || ioctl(master, TIOCSPTLCK, &locked)) return 1;
 char path[64]; snprintf(path, sizeof(path), "/dev/pts/%u", number);
 int slave = open(path, O_RDWR | O_NOCTTY); if (slave < 0) return 1;
 termios modes{}; if (tcgetattr(slave, &modes)) return 1; cfmakeraw(&modes);
 if (tcsetattr(slave, TCSANOW, &modes)) return 1;
 for (unsigned i = 0; i < 256; ++i) {
  value = (i * 11 + 7) & 255;
  if (write(master, &value, 1) != 1 || read(slave, &copy, 1) != 1 || copy != value ||
      write(slave, &value, 1) != 1 || read(master, &copy, 1) != 1 || copy != value) return 1;
 }
 if (close(slave) || close(master)) return 1;
 int console = open("/dev/console", O_WRONLY | O_NOCTTY); if (console < 0) return 1;
 if (write(console, "SCALE_UART_CHECK\n", 17) != 17 || close(console)) return 1;
 puts("devices 256 null/full and 512 PTY roundtrips; contents, EOF and ENOSPC checked"); return 0;
}
static int perf() {
 unsigned available = 0;
 for (unsigned i = 0; i < 8; ++i) {
  perf_event_attr attr{}; attr.size = sizeof(attr); attr.type = PERF_TYPE_SOFTWARE;
  attr.config = PERF_COUNT_SW_CPU_CLOCK; attr.sample_period = 1000000; attr.disabled = 1; attr.exclude_hv = 1;
  int fd = syscall(SYS_perf_event_open, &attr, 0, -1, -1, 0UL);
  if (fd < 0) {
   if (errno != EACCES && errno != EPERM && errno != ENOSYS && errno != ENODEV && errno != EOPNOTSUPP) return 1;
   continue;
  }
  ++available;
  if (ioctl(fd, PERF_EVENT_IOC_RESET, 0) || ioctl(fd, PERF_EVENT_IOC_ENABLE, 0)) return 1;
  for (unsigned j = 0; j < 8192; ++j) if (syscall(SYS_getpid) <= 0) return 1;
  uint64_t count = 0;
  if (ioctl(fd, PERF_EVENT_IOC_DISABLE, 0) || read(fd, &count, sizeof(count)) != sizeof(count) || close(fd)) return 1;
 }
 printf("perf %u/8 counters opened; valid fd or kernel permission/availability refusal checked\n", available); return 0;
}
static int controls() {
 unsigned value = 0; FILE *source = fopen("/proc/sys/fs/pipe-max-size", "r");
 if (!source || fscanf(source, "%u", &value) != 1 || !value || fclose(source)) return 1;
 char text[32]; int length = snprintf(text, sizeof(text), "%u\n", value);
 for (unsigned i = 0; i < 128; ++i) {
  int fd = open("/proc/sys/fs/pipe-max-size", O_WRONLY);
  if (fd < 0 || write(fd, text, length) != length || close(fd)) return 1;
  source = fopen("/proc/sys/fs/pipe-max-size", "r"); unsigned actual = 0;
  if (!source || fscanf(source, "%u", &actual) != 1 || actual != value || fclose(source)) return 1;
  fd = open("/dev/kmsg", O_RDONLY | O_NONBLOCK);
  if (fd < 0 || lseek(fd, 0, SEEK_END) < 0 || close(fd)) return 1;
 }
 const char *online="/sys/devices/system/cpu/cpu3/online";
 struct stat original{}, actual{};
 if(stat(online,&original)) return 1;
 for(unsigned i=0;i<128;++i)
  if(chmod(online,original.st_mode&07777) || stat(online,&actual) ||
     (actual.st_mode&07777)!=(original.st_mode&07777) ||
     actual.st_uid!=original.st_uid || actual.st_gid!=original.st_gid) return 1;
 printf("controls 128 unchanged pipe-max-size writes (%u), readbacks and kernel-log end seeks checked\n", value);
 puts("sysfs 128 same-mode changes; mode, uid and gid checked"); return 0;
}
static int serial_controls() {
 int fd=open("/dev/ttyS0",O_RDWR|O_NOCTTY|O_NONBLOCK); if(fd<0) return 1;
 int expected=0; unsigned errors=ioctl(fd,TIOCMGET,&expected)!=0;
 for(unsigned i=0;i<128 && !errors;++i) {
  int actual=0;
  if(ioctl(fd,TIOCMGET,&actual) || actual!=expected) ++errors;
 }
 termios original{};
 if(tcgetattr(fd,&original)) {close(fd);return 1;}
 const speed_t rates[]={B9600,B19200,B38400,B115200};
 for(unsigned i=0;i<32 && !errors;++i) {
  termios requested=original,actual{};speed_t rate=rates[i%4];
  if(cfsetispeed(&requested,rate) || cfsetospeed(&requested,rate) ||
     tcsetattr(fd,TCSANOW,&requested) || tcgetattr(fd,&actual) ||
     cfgetispeed(&actual)!=rate || cfgetospeed(&actual)!=rate)++errors;
 }
 termios restored{};
 errors+=tcsetattr(fd,TCSANOW,&original)!=0;
 errors+=tcgetattr(fd,&restored)!=0;
 errors+=cfgetispeed(&restored)!=cfgetispeed(&original) ||
         cfgetospeed(&restored)!=cfgetospeed(&original) ||
         restored.c_cflag!=original.c_cflag;
 errors+=close(fd)!=0;
 if(errors) return 1;
 printf("serial 128 modem-status readbacks; unchanged value %d checked\n",expected);
 puts("serial 32 baud changes; both speeds read back and original setting restored");
 return controls();
}
static int sysfs_write(const std::string &path, const char *value) {
 int fd=open(path.c_str(),O_WRONLY); if(fd<0) return 1;
 size_t size=strlen(value); ssize_t written=write(fd,value,size); int rc=close(fd);
 return written!=ssize_t(size) || rc;
}
static std::string sysfs_text(const std::string &path) {
 FILE *f=fopen(path.c_str(),"r"); if(!f) return {};
 char value[256]{}; bool read=fgets(value,sizeof(value),f); int rc=fclose(f);
 if(!read || rc) return {};
 value[strcspn(value,"\n")]=0; return value;
}
static std::string sysfs_driver(const std::string &port) {
 char target[256]{}; ssize_t size=readlink((port+"/driver").c_str(),target,sizeof(target)-1);
 return size<0?std::string():std::string(target,size);
}
static std::vector<std::string> sysfs_input_names(const std::string &port) {
 std::vector<std::string> names; DIR *d=opendir((port+"/input").c_str()); if(!d) return names;
 while(auto *entry=readdir(d)) if(!strncmp(entry->d_name,"input",5))
  names.push_back(sysfs_text(port+"/input/"+entry->d_name+"/name"));
 closedir(d); return names;
}
static int serio() {
 const std::string base="/sys/bus/serio/devices/"; std::string port,driver;
 DIR *d=opendir(base.c_str()); if(!d) return 1;
 while(auto *entry=readdir(d)) {
  auto path=base+entry->d_name, target=sysfs_driver(path);
  if(target.size()>=8 && target.substr(target.size()-8)=="/psmouse") {port=path;driver=target;break;}
 }
 closedir(d); if(port.empty()) {fputs("no bound PS/2 mouse found\n",stderr);return 1;}
 auto mode=sysfs_text(port+"/bind_mode"); auto names=sysfs_input_names(port);
 if((mode!="auto" && mode!="manual") || names.size()!=1 || names[0].empty()) return 1;
 if(sysfs_write(port+"/bind_mode","manual")) return 1;
 unsigned errors=0;
 for(unsigned i=0;i<8 && !errors;++i) {
  int disconnected=sysfs_write(port+"/drvctl","none"); errors+=disconnected;
  auto detached_driver=sysfs_driver(port); auto detached_names=sysfs_input_names(port);
  if(!detached_driver.empty() || !detached_names.empty()) ++errors;
  int rc=sysfs_write(port+"/drvctl","psmouse"); errors+=rc;
  auto actual_driver=sysfs_driver(port); auto actual_names=sysfs_input_names(port);
  if(actual_driver!=driver || actual_names!=names) ++errors;
  if(errors) {
   fprintf(stderr,"serio cycle %u: disconnect=%d detached_driver=%s detached_inputs=%zu bind=%d driver=%s expected_driver=%s inputs=%zu expected_inputs=%zu\n",
    i,disconnected,detached_driver.c_str(),detached_names.size(),rc,actual_driver.c_str(),driver.c_str(),actual_names.size(),names.size());
   for(auto &name:actual_names) fprintf(stderr,"actual input name: %s\n",name.c_str());
   for(auto &name:names) fprintf(stderr,"expected input name: %s\n",name.c_str());
  }
 }
 // Restore the original driver and automatic-binding mode even after a failed check.
 if(sysfs_driver(port)!=driver) errors+=sysfs_write(port+"/drvctl","psmouse");
 errors+=sysfs_write(port+"/bind_mode",mode.c_str());
 if(sysfs_driver(port)!=driver || sysfs_text(port+"/bind_mode")!=mode ||
    sysfs_input_names(port)!=names) ++errors;
 if(errors) return 1;
 puts("serio 8 PS/2 mouse disconnect/bind cycles; driver, input name and final mode checked");
 return files() || pipes() || processes();
}
static int witnesses() {
 pid_t child=fork(); if(child<0) return 1;
 if(!child) {
  gid_t groups[16],actual[16];
  for(unsigned round=0;round<64;++round) {
   for(unsigned i=0;i<16;++i)groups[i]=200+(i*7+round)%16;
   if(setgroups(16,groups) || getgroups(16,actual)!=16) _exit(2);
   for(unsigned i=0;i<16;++i)if(actual[i]!=200+i)_exit(3);
  }
  _exit(0);
 }
 if(waited(child))return 1;
 const char *directory="/tmp/scale-mount",*path="/tmp/scale-mount/value";
 if(mkdir(directory,0700) && errno!=EEXIST)return 1;
 for(unsigned i=0;i<32;++i) {
  if(mount("none",directory,"ramfs",0,nullptr))return 1;
  int fd=open(path,O_CREAT|O_RDWR|O_TRUNC,0600);uint64_t value=0;
  bool failed=fd<0;
  if(fd>=0) {
   uint64_t expected=UINT64_C(0x13579bdf00000000)+i;
   failed=write(fd,&expected,sizeof(expected))!=sizeof(expected) ||
          pread(fd,&value,sizeof(value),0)!=sizeof(value) || value!=expected;
   failed|=close(fd)!=0;
  }
  int rc=umount2(directory,0);if(failed || rc)return 1;
 }
 if(rmdir(directory))return 1;
 unsigned palettes=0;
 int fd=open("/dev/tty0",O_RDWR|O_NOCTTY);
 if(fd>=0) {
  unsigned char original[48]{},actual[48]{};
  if(ioctl(fd,GIO_CMAP,original)) {int saved=errno;close(fd);fprintf(stderr,"palette read failed: errno=%d\n",saved);return 1;}
  for(unsigned i=0;i<32;++i) {
   if(ioctl(fd,PIO_CMAP,original) || ioctl(fd,GIO_CMAP,actual) || memcmp(original,actual,sizeof(actual))) {close(fd);return 1;}
   ++palettes;
  }
  if(close(fd))return 1;
 } else if(errno!=ENOENT && errno!=ENODEV) return 1;
 puts("witnesses 64 group sorts with complete readback and 32 ramfs mount/write/read/unmount cycles checked");
 printf("palette %u unchanged 48-byte console-palette writes/readbacks\n",palettes);
 return 0;
}
static int percpu() {
 long cpus = sysconf(_SC_NPROCESSORS_CONF);
 if (cpus <= 0 || cpus > 4096) return 1;
 constexpr unsigned bytes = 16384, entries = 16, maps = 8, rounds = 4;
 std::vector<unsigned char> expected(bytes*cpus), actual(expected.size());
 for (unsigned round=0; round<rounds; ++round) {
  int fds[maps]; for (auto &fd : fds) fd=-1;
  int errors=0;
  for (unsigned m=0; m<maps && !errors; ++m) {
   union bpf_attr attr{}; attr.map_type=BPF_MAP_TYPE_PERCPU_ARRAY;
   attr.key_size=sizeof(unsigned); attr.value_size=bytes; attr.max_entries=entries;
   fds[m]=syscall(SYS_bpf,BPF_MAP_CREATE,&attr,sizeof(attr));
   if(fds[m]<0) { errors=1; break; }
   for(unsigned key=0; key<entries && !errors; ++key) {
    for(long cpu=0;cpu<cpus;++cpu)
     memset(expected.data()+cpu*bytes,(round*31+m*17+key*7+cpu)&255,bytes);
    attr={}; attr.map_fd=fds[m]; attr.key=(uintptr_t)&key;
    attr.value=(uintptr_t)expected.data(); attr.flags=BPF_ANY;
    if(syscall(SYS_bpf,BPF_MAP_UPDATE_ELEM,&attr,sizeof(attr))) { errors=1; break; }
    memset(actual.data(),0,actual.size()); attr.value=(uintptr_t)actual.data();
    if(syscall(SYS_bpf,BPF_MAP_LOOKUP_ELEM,&attr,sizeof(attr)) || actual!=expected) errors=1;
   }
  }
  for(unsigned m=maps;m>0;--m) if(fds[m-1]>=0 && close(fds[m-1])) errors=1;
  if(errors) return 1;
 }
 printf("percpu 32 maps, 512 elements, %ld possible CPUs; every 16384-byte value checked\n",cpus);
 return 0;
}
static int timers() {
 const unsigned window=getenv("SCALE_WINDOW")?strtoul(getenv("SCALE_WINDOW"),nullptr,10):0;
 constexpr uint64_t second=1000000000ULL;
 // Use an offset away from the kernel's periodic tick deadlines.
 uint64_t base=(10ULL+window)*second+123457;
 timespec now{};
 if(clock_gettime(CLOCK_MONOTONIC,&now) ||
    uint64_t(now.tv_sec)*second+now.tv_nsec>=base || prctl(PR_SET_TIMERSLACK,1UL)) return 1;
 FILE *out=fopen("/output/timer-requests.csv","a"); if(!out) return 1;
 if(ftell(out)==0) fputs("window,request,deadline_ns,wake_ns,errors\n",out);
 unsigned errors=0;
 for(unsigned i=0;i<64;++i) {
  uint64_t deadline=base+i*2000000ULL;
  timespec target{time_t(deadline/second),long(deadline%second)};
  int rc;
  do { rc=clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&target,nullptr); } while(rc==EINTR);
  if(rc || clock_gettime(CLOCK_MONOTONIC,&now)) { errors=1; break; }
  uint64_t wake=uint64_t(now.tv_sec)*second+now.tv_nsec;
  unsigned early=wake<deadline; errors+=early;
  fprintf(out,"%u,%u,%llu,%llu,%u\n",window,i,(unsigned long long)deadline,(unsigned long long)wake,early);
 }
 if(fclose(out)) ++errors;
 puts("timers 64 absolute monotonic deadlines at 2 ms intervals; no early wakeups");
 return errors?1:0;
}
static int jit() {
 const char license[]="GPL";
 bpf_insn code[]={{__u8(BPF_ALU64|BPF_MOV|BPF_K),BPF_REG_0,0,0,0},
                  {__u8(BPF_JMP|BPF_EXIT),0,0,0,0}};
 for(unsigned i=0;i<128;++i) {
  union bpf_attr attr{}; attr.prog_type=BPF_PROG_TYPE_SYSCALL;
  attr.insn_cnt=2; attr.insns=(uintptr_t)code; attr.license=(uintptr_t)license;
  attr.prog_flags=BPF_F_SLEEPABLE;
  int fd=syscall(SYS_bpf,BPF_PROG_LOAD,&attr,sizeof(attr)); if(fd<0) return 1;
  attr={}; attr.test.prog_fd=fd;
  int rc=syscall(SYS_bpf,BPF_PROG_TEST_RUN,&attr,sizeof(attr));
  int closed=close(fd);
  if(rc || attr.test.retval || closed) return 1;
 }
 puts("jit 128 two-instruction syscall programs loaded, run and closed; every result checked");
 return 0;
}
static int faultreads() {
 // Exercise Linux's ordinary no-fault BPF read helper. Its source address is
 // either immutable kernel banner text or NULL, never a mutable object.
 FILE *symbols=fopen("/proc/kallsyms","r"); if(!symbols)return 1;
 unsigned long long address=0,current=0;char kind=0,name[512]{};
 char line[1024];
 while(fgets(line,sizeof(line),symbols))
  if(sscanf(line,"%llx %c %511s",&current,&kind,name)==3 &&
     !strcmp(name,"linux_banner")){address=current;break;}
 if(fclose(symbols) || !address)return 1;
 const char license[]="GPL";
 auto word=[](uint8_t code,uint8_t dst,uint8_t src,int16_t off,int32_t imm) {
  bpf_insn v{};v.code=code;v.dst_reg=dst;v.src_reg=src;v.off=off;v.imm=imm;return v;
 };
 constexpr uint64_t expected=UINT64_C(0x65762078756e694c); // "Linux ve"
 for(unsigned bad=0;bad<2;++bad) {
  uint64_t source=bad?0:address;
  std::vector<bpf_insn> code={
   word(BPF_ALU64|BPF_MOV|BPF_X,1,10,0,0),word(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8),
   word(BPF_ALU64|BPF_MOV|BPF_K,2,0,0,8),
   word(BPF_LD|BPF_DW|BPF_IMM,3,0,0,uint32_t(source)),word(0,0,0,0,source>>32),
   word(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_probe_read_kernel)};
  if(bad) {
   code.push_back(word(BPF_JMP|BPF_JEQ|BPF_K,0,0,2,-ERANGE));
   code.push_back(word(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,1));
   code.push_back(word(BPF_JMP|BPF_EXIT,0,0,0,0));
   code.push_back(word(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0));
  } else {
   code.push_back(word(BPF_JMP|BPF_JNE|BPF_K,0,0,5,0));
   code.push_back(word(BPF_LDX|BPF_DW|BPF_MEM,1,10,-8,0));
   code.push_back(word(BPF_LD|BPF_DW|BPF_IMM,2,0,0,uint32_t(expected)));
   code.push_back(word(0,0,0,0,expected>>32));
   code.push_back(word(BPF_JMP|BPF_JEQ|BPF_X,1,2,2,0));
   code.push_back(word(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,1));
   code.push_back(word(BPF_JMP|BPF_EXIT,0,0,0,0));
   code.push_back(word(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0));
  }
  code.push_back(word(BPF_JMP|BPF_EXIT,0,0,0,0));
  union bpf_attr attr{};attr.prog_type=BPF_PROG_TYPE_SYSCALL;
  attr.insn_cnt=code.size();attr.insns=(uintptr_t)code.data();attr.license=(uintptr_t)license;
  attr.prog_flags=BPF_F_SLEEPABLE;
  int fd=syscall(SYS_bpf,BPF_PROG_LOAD,&attr,sizeof(attr));
  if(fd<0){fprintf(stderr,"read program load: errno=%d\n",errno);return 1;}
  for(unsigned i=0;i<128;++i) {
   attr={};attr.test.prog_fd=fd;
   if(syscall(SYS_bpf,BPF_PROG_TEST_RUN,&attr,sizeof(attr)) || attr.test.retval) {
    fprintf(stderr,"read program run: case=%u result=%u errno=%d\n",bad,attr.test.retval,errno);close(fd);return 1;
   }
  }
  if(close(fd))return 1;
 }
 puts("faultreads 128 immutable eight-byte kernel-banner reads and 128 NULL failures through Linux BPF helper; every result checked");
 return 0;
}
static int jitpack() {
 // Keep enough generated code live to require more than one Linux code pack.
 // Straight-line additions make every program's result independently checkable.
 constexpr unsigned count=128, length=8192;
 const char license[]="GPL";
 bpf_insn code[length]{};
 code[0]={__u8(BPF_ALU64|BPF_MOV|BPF_K),BPF_REG_0,0,0,0};
 for(unsigned i=1;i+1<length;++i)
  code[i]={__u8(BPF_ALU64|BPF_ADD|BPF_K),BPF_REG_0,0,0,1};
 code[length-1]={__u8(BPF_JMP|BPF_EXIT),0,0,0,0};
 int descriptors[count]; unsigned made=0,errors=0; uint64_t bytes=0;
 for(;made<count;++made) {
  union bpf_attr attr{}; attr.prog_type=BPF_PROG_TYPE_SYSCALL;
  attr.insn_cnt=length; attr.insns=(uintptr_t)code; attr.license=(uintptr_t)license;
  attr.prog_flags=BPF_F_SLEEPABLE;
  int fd=syscall(SYS_bpf,BPF_PROG_LOAD,&attr,sizeof(attr)); if(fd<0) {++errors;break;}
  descriptors[made]=fd;
  attr={}; attr.test.prog_fd=fd;
  if(syscall(SYS_bpf,BPF_PROG_TEST_RUN,&attr,sizeof(attr)) || attr.test.retval!=length-2)
   ++errors;
  struct bpf_prog_info info{}; attr={}; attr.info.bpf_fd=fd;
  attr.info.info_len=sizeof(info); attr.info.info=(uintptr_t)&info;
  if(syscall(SYS_bpf,BPF_OBJ_GET_INFO_BY_FD,&attr,sizeof(attr)) || !info.jited_prog_len)
   ++errors;
  bytes+=info.jited_prog_len;
 }
 for(unsigned i=0;i<made;++i) errors+=close(descriptors[i])!=0;
 if(!errors && made==count)
  printf("jitpack 128 concurrent 8192-instruction programs; %llu JIT bytes; every result and close checked\n",
         (unsigned long long)bytes);
 return errors || made!=count?1:0;
}
static int balance() {
 pid_t children[4]; unsigned made=0;
 for(;made<4;++made) {
  pid_t p=fork(); if(p<0) break;
  if(!p) {
   cpu_set_t one,all; CPU_ZERO(&one); CPU_SET(0,&one); CPU_ZERO(&all);
   for(unsigned cpu=0;cpu<4;++cpu) CPU_SET(cpu,&all);
   if(sched_setaffinity(0,sizeof(one),&one)) _exit(2);
   volatile uint64_t sum=0;
   for(unsigned phase=0;phase<64;++phase) {
    if(!made && sched_setaffinity(0,sizeof(all),&all)) _exit(3);
    for(uint64_t i=0;i<2000000;++i) sum+=i;
    if(!made && sched_setaffinity(0,sizeof(one),&one)) _exit(4);
   }
   _exit(sum==UINT64_C(127999936000000)?0:5);
  }
  children[made]=p;
 }
 unsigned errors=made!=4;
 for(unsigned i=0;i<made;++i) errors+=waited(children[i]);
 if(!errors) puts("balance four workers, one alternating CPU affinity; every checksum and exit checked");
 return errors?1:0;
}
int main(int argc, char **argv) {
 if (argc != 2) return 2;
 if (!strcmp(argv[1], "files")) return files();
 if (!strcmp(argv[1], "tmpfs")) return tmpfs_files();
 if (!strcmp(argv[1], "input-listings")) return input_listings();
 if (!strcmp(argv[1], "atime")) return access_times();
 if (!strcmp(argv[1], "signals")) return signals();
 if (!strcmp(argv[1], "pipes")) return pipes();
 if (!strcmp(argv[1], "processes")) return processes();
 if (!strcmp(argv[1], "memory")) return memory();
 if (!strcmp(argv[1], "syscalls")) return syscalls();
 if (!strcmp(argv[1], "devices")) return devices();
 if (!strcmp(argv[1], "perf")) return perf();
 if (!strcmp(argv[1], "controls")) return controls();
 if (!strcmp(argv[1], "serial-controls")) return serial_controls();
 if (!strcmp(argv[1], "serio")) return serio();
 if (!strcmp(argv[1], "witnesses")) return witnesses();
 if (!strcmp(argv[1], "percpu")) return percpu();
 if (!strcmp(argv[1], "timers")) return timers();
 if (!strcmp(argv[1], "jit")) return jit();
 if (!strcmp(argv[1], "faultreads")) return faultreads();
 if (!strcmp(argv[1], "jitpack")) return jitpack();
 if (!strcmp(argv[1], "balance")) return balance();
 return 2;
}
