// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <linux/bpf.h>
#include <stdlib.h>
#include <sched.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>

/* The same image-link owner used by LIVEAOT publishes the component. These
 * are workload controls only; no observer is installed in a kernel body. */
static void need(int okay, const char *operation)
{
 if (!okay) {perror(operation);exit(2);}
}
static void record_io(int fd, void *data, size_t size, int sending)
{
 char *p = data;
 while (size) {
  ssize_t n = sending ? write(fd, p, size) : read(fd, p, size);
  if (n < 0 && errno == EINTR) continue;
  if (!n) {fputs("workload or version owner closed its channel\n", stderr);exit(2);}
  need(n > 0, sending ? "send record" : "receive record");p += n;size -= n;
 }
}
static uint64_t now(void)
{
 struct timespec value;need(!clock_gettime(CLOCK_MONOTONIC, &value), "clock");
 return (uint64_t)value.tv_sec * 1000000000 + value.tv_nsec;
}
static void join_group(int index)
{
 char path[128];snprintf(path, sizeof(path), "/sys/fs/cgroup/%c/cgroup.procs", 'a'+index);
 int fd = open(path, O_WRONLY);need(fd >= 0, "open cgroup");
 need(write(fd, "0", 1) == 1, "join cgroup");close(fd);
}
static uint64_t identity(const char *path)
{ struct stat value;need(!stat(path, &value), path);return value.st_ino; }
static uint64_t shared_pfn(int pagemap, void *address)
{
 uint64_t value;
 need(pread(pagemap, &value, sizeof(value), (uintptr_t)address/4096*8) == sizeof(value), "pagemap read");
 need(value >> 63, "page present");return value & ((UINT64_C(1) << 55)-1);
}
struct sample {
 uint64_t pfn[2], lower_inode, lower_device, mount_ns, net_ns, pid_ns, loops;
 int fsync_errno;
};
static void container_work(int index, int channel)
{
 join_group(index);
 need(!unshare(CLONE_NEWNS | CLONE_NEWUTS | CLONE_NEWNET | CLONE_NEWPID), "container namespaces");
 pid_t init = fork();need(init >= 0, "container init");
 if (init) {int status;need(waitpid(init, &status, 0) == init, "wait init");_exit(WIFEXITED(status) ? WEXITSTATUS(status) : 3);}
 need(!mount(NULL, "/", NULL, MS_REC | MS_PRIVATE, NULL), "private mounts");
 need(!umount2("/proc", MNT_DETACH), "unmount proc");
 need(!mount("proc", "/proc", "proc", 0, NULL), "container proc");
 need(!sethostname(index ? "aot-b" : "aot-a", 5), "hostname");
 char options[256];snprintf(options, sizeof(options),
  "lowerdir=/lower/data,upperdir=/upper/%c,workdir=/upper/w%c,index=off", 'a'+index, 'a'+index);
 need(!mount("overlay", "/merged", "overlay", 0, options), "container overlay");
 int input = open("/merged/shared", O_RDONLY);need(input >= 0, "open shared lower");
 void *mapped = mmap(NULL, 8192, PROT_READ, MAP_SHARED, input, 0);need(mapped != MAP_FAILED, "shared mmap");
 volatile unsigned char *bytes = mapped;
 need(bytes[0] == 'a' && bytes[4096] == 'a'+4096%23, "mapped bytes");
 int pagemap = open("/proc/self/pagemap", O_RDONLY);need(pagemap >= 0, "pagemap");
 struct stat lower;need(!stat("/lower/data/shared", &lower), "shared lower inode");
 struct sample value = {.pfn = {shared_pfn(pagemap, mapped), shared_pfn(pagemap, (char *)mapped+4096)},
  .lower_inode = lower.st_ino, .lower_device = lower.st_dev,
  .mount_ns = identity("/proc/self/ns/mnt"), .net_ns = identity("/proc/self/ns/net"),
  .pid_ns = identity("/proc/self/ns/pid")};
 record_io(channel, &value, sizeof(value), 1);
 need(fcntl(channel, F_SETFL, O_NONBLOCK) == 0, "nonblocking commands");
 char wanted[8192], buffer[8192];for (size_t i = 0; i < sizeof(wanted); ++i) wanted[i] = 'a'+i%23;
 int remaining = 0, expected = 0;
 for (;;) {
  unsigned char command;ssize_t n = read(channel, &command, 1);
  if (n == 1) {
   if (command == 'q') break;
   expected = command == 'v' ? EAGAIN : 0;remaining = 128;
  } else need(n < 0 && (errno == EAGAIN || errno == EINTR), "workload command");
  need(pread(input, buffer, sizeof(buffer), 0) == sizeof(buffer), "shared read");
  need(!memcmp(buffer, wanted, sizeof(buffer)), "shared read bytes");
  errno = 0;int result = fsync(input);value.fsync_errno = result ? errno : 0;
  need((!result || result == -1) && (value.fsync_errno == 0 || value.fsync_errno == EAGAIN), "whole version output");
  ++value.loops;
  if (remaining) {
   if (value.fsync_errno != expected)
    fprintf(stderr, "container %c: fsync errno %d, expected %d\n", 'a'+index, value.fsync_errno, expected);
   need(value.fsync_errno == expected, "selected version output");
   if (!--remaining) {
    /* Re-observe both backing pages after every publication and rollback. */
    need(bytes[0] == 'a' && bytes[4096] == 'a'+4096%23, "retained shared bytes");
    value.pfn[0] = shared_pfn(pagemap, mapped);
    value.pfn[1] = shared_pfn(pagemap, (char *)mapped+4096);
    record_io(channel, &value, sizeof(value), 1);
   }
  }
 }
 need(!munmap(mapped, 8192), "unmap lower");close(input);close(pagemap);
 need(!umount("/merged"), "unmount overlay");close(channel);_exit(0);
}
struct owner { pid_t pid; int release; };
static struct owner publish(int index)
{
 int ready[2], release[2];need(!pipe(ready) && !pipe(release), "owner pipes");
 pid_t pid = fork();need(pid >= 0, "owner fork");
 if (!pid) {
  close(ready[0]);close(release[1]);char read_fd[32], write_fd[32], group[128], receipt[128], path[128];
  snprintf(read_fd, sizeof(read_fd), "%d", release[0]);snprintf(write_fd, sizeof(write_fd), "%d", ready[1]);
  snprintf(group, sizeof(group), "/sys/fs/cgroup/%c", 'a'+index);
  snprintf(receipt, sizeof(receipt), "/output/transaction-%c.json", 'a'+index);
  snprintf(path, sizeof(path), "/output/owner-%c.stdout", 'a'+index);
  int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);need(fd >= 0, "owner stdout");need(dup2(fd, 1) == 1, "owner stdout redirect");close(fd);
  snprintf(path, sizeof(path), "/output/owner-%c.stderr", 'a'+index);
  fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);need(fd >= 0, "owner stderr");need(dup2(fd, 2) == 2, "owner stderr redirect");close(fd);
  execl("/image-link", "image-link", "--result", receipt, "--cgroup", group,
   "/image/image.tsv", "--", "/probe", "--hold", read_fd, write_fd, NULL);perror("image-link");_exit(2);
 }
 close(ready[1]);close(release[0]);char byte;record_io(ready[0], &byte, 1, 0);need(byte == 'r', "published owner");close(ready[0]);
 return (struct owner){pid, release[1]};
}
static void restore(struct owner owner)
{
 char byte = 'q';record_io(owner.release, &byte, 1, 1);close(owner.release);
 int status;need(waitpid(owner.pid, &status, 0) == owner.pid, "wait owner");
 need(WIFEXITED(status) && WEXITSTATUS(status) == 0, "owner restoration");
}
static int containers(void)
{
 need(!mount("none", "/sys/fs/cgroup", "cgroup2", 0, NULL), "mount cgroups");
 for (int i = 0; i < 2; ++i) {char path[128];snprintf(path, sizeof(path), "/sys/fs/cgroup/%c", 'a'+i);need(!mkdir(path, 0755), "make cgroup");}
 int channels[2][2];pid_t children[2];
 for (int i = 0; i < 2; ++i) need(!socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, channels[i]), "workload channel");
 for (int i = 0; i < 2; ++i) {
  children[i] = fork();need(children[i] >= 0, "workload fork");
  if (!children[i]) {
   for (int j = 0; j < 2; ++j) {close(channels[j][0]);if (i != j) close(channels[j][1]);}
   container_work(i, channels[i][1]);
  }
 }
 struct sample previous[2];
 for (int i = 0; i < 2; ++i) {close(channels[i][1]);record_io(channels[i][0], &previous[i], sizeof(previous[i]), 0);}
 need(previous[0].pfn[0] && previous[0].pfn[1], "nonzero shared pages");
 need(previous[0].pfn[0] == previous[1].pfn[0] && previous[0].pfn[1] == previous[1].pfn[1], "same shared physical pages");
 need(previous[0].lower_inode == previous[1].lower_inode && previous[0].lower_device == previous[1].lower_device, "same lower object");
 need(previous[0].mount_ns != previous[1].mount_ns && previous[0].net_ns != previous[1].net_ns && previous[0].pid_ns != previous[1].pid_ns, "distinct namespaces");
 FILE *output = fopen("/output/versions.csv", "w");need(output != NULL, "version results");
 FILE *timing = fopen("/output/switches.csv", "w");need(timing != NULL, "switch results");
 fputs("phase,container,fsync_errno,iterations,page0_pfn,page1_pfn,lower_inode,lower_device,mount_ns,net_ns,pid_ns\n", output);
 fputs("operation,nanoseconds,settled_nanoseconds\n", timing);
 struct owner owners[2] = {};
 const char *phases[] = {"before", "b-selected", "both-selected", "b-rollback", "all-restored"};
 for (int phase = 0; phase < 5; ++phase) {
  uint64_t start = now();
  if (phase == 1) owners[1] = publish(1);
  if (phase == 2) owners[0] = publish(0);
  if (phase == 3) restore(owners[1]);
  if (phase == 4) restore(owners[0]);
  uint64_t control_ns = now()-start;
  for (int i = 0; i < 2; ++i) {
   char command = ((i == 1 && (phase == 1 || phase == 2)) || (i == 0 && (phase == 2 || phase == 3))) ? 'v' : 'o';
   record_io(channels[i][0], &command, 1, 1);
  }
  for (int i = 0; i < 2; ++i) {
   struct sample value;record_io(channels[i][0], &value, sizeof(value), 0);
   need(value.loops >= previous[i].loops+128, "workload continues");
   fprintf(output, "%s,%c,%d,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n", phases[phase], 'a'+i,
    value.fsync_errno, (unsigned long long)(value.loops-previous[i].loops),
    (unsigned long long)value.pfn[0], (unsigned long long)value.pfn[1],
    (unsigned long long)value.lower_inode, (unsigned long long)value.lower_device,
    (unsigned long long)value.mount_ns, (unsigned long long)value.net_ns, (unsigned long long)value.pid_ns);
   previous[i] = value;
  }
  fflush(output);
  if (phase) {
   fprintf(timing, "%s,%llu,%llu\n", phases[phase], (unsigned long long)control_ns,
    (unsigned long long)(now()-start));fflush(timing);
  }
 }
 for (int i = 0; i < 2; ++i) {char command = 'q';record_io(channels[i][0], &command, 1, 1);close(channels[i][0]);}
 for (int i = 0; i < 2; ++i) {
  int status;need(waitpid(children[i], &status, 0) == children[i], "wait workload");
  need(WIFEXITED(status) && WEXITSTATUS(status) == 0, "workload cleanup");
  char path[128];snprintf(path, sizeof(path), "/sys/fs/cgroup/%c", 'a'+i);need(!rmdir(path), "empty retired cgroup");
 }
 fclose(output);fclose(timing);puts("containers,versions,shared-pages,rollback,cleanup: PASS");return 0;
}
int main(int argc, char **argv)
{
 if (argc == 2 && !strcmp(argv[1], "--bpf-ids")) {
  const int commands[] = {BPF_PROG_GET_NEXT_ID, BPF_LINK_GET_NEXT_ID, BPF_MAP_GET_NEXT_ID};
  const char *labels[] = {"program", "link", "map"};
  for (size_t i = 0; i < sizeof(commands)/sizeof(commands[0]); ++i) {
   union bpf_attr attr = {};
   while (!syscall(SYS_bpf, commands[i], &attr, sizeof(attr))) {
    printf("%s,%u\n", labels[i], attr.next_id);attr.start_id = attr.next_id;
   }
   need(errno == ENOENT, "enumerate BPF objects");
  }
  return 0;
 }
 if (argc == 2 && !strcmp(argv[1], "--containers")) return containers();
 if (argc == 4 && !strcmp(argv[1], "--hold")) {
  int release = atoi(argv[2]), ready = atoi(argv[3]);char byte = 'r';
  record_io(ready, &byte, 1, 1);close(ready);record_io(release, &byte, 1, 0);close(release);return byte == 'q' ? 0 : 2;
 }
 long pgid = syscall(SYS_getpgid, 0), sid = syscall(SYS_getsid, 0);
 printf("%ld,%ld\n", pgid, sid);
 if (argc != 2) return 2;
 if (!strcmp(argv[1], "canary")) return pgid == 63001 && sid == 63002 ? 0 : 1;
 if (!strcmp(argv[1], "native")) return pgid >= 0 && sid >= 0 && pgid != 63001 && sid != 63002 ? 0 : 1;
 return 2;
}
