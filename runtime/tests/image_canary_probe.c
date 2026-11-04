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
#include <stdatomic.h>
#include <signal.h>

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
static void container_work(int index, int channel, uint64_t minimum)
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
 uint64_t remaining = 0;int expected = 0;
 for (;;) {
  unsigned char command;ssize_t n = read(channel, &command, 1);
  if (n == 1) {
   if (command == 'q') break;
   expected = command == 'v' ? EAGAIN : 0;remaining = minimum;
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
 close(ready[1]);close(release[0]);char byte[64];record_io(ready[0], byte, sizeof(byte), 0);need(byte[0] == 'r', "published owner");close(ready[0]);
 return (struct owner){pid, release[1]};
}
static void restore(struct owner owner)
{
 char byte[64] = {'q'};record_io(owner.release, byte, sizeof(byte), 1);close(owner.release);
 int status;need(waitpid(owner.pid, &status, 0) == owner.pid, "wait owner");
 need(WIFEXITED(status) && WEXITSTATUS(status) == 0, "owner restoration");
}
static int containers(uint64_t minimum)
{
 need(!mount("none", "/sys/fs/cgroup", "cgroup2", 0, NULL), "mount cgroups");
 for (int i = 0; i < 2; ++i) {char path[128];snprintf(path, sizeof(path), "/sys/fs/cgroup/%c", 'a'+i);need(!mkdir(path, 0755), "make cgroup");}
 int channels[2][2];pid_t children[2];
 for (int i = 0; i < 2; ++i) need(!socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, channels[i]), "workload channel");
 for (int i = 0; i < 2; ++i) {
  children[i] = fork();need(children[i] >= 0, "workload fork");
  if (!children[i]) {
   for (int j = 0; j < 2; ++j) {close(channels[j][0]);if (i != j) close(channels[j][1]);}
   container_work(i, channels[i][1], minimum);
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
 fputs("phase,container,fsync_errno,iterations,checked_iterations,page0_pfn,page1_pfn,lower_inode,lower_device,mount_ns,net_ns,pid_ns\n", output);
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
   need(value.loops >= previous[i].loops+minimum, "workload continues");
   fprintf(output, "%s,%c,%d,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n", phases[phase], 'a'+i,
    value.fsync_errno, (unsigned long long)(value.loops-previous[i].loops), (unsigned long long)minimum,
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

/* Ordinary application syscalls, controlled by shared memory so no reporting
 * read/write enters the selected worker's stable-argument interval. The peer
 * retains its own process view over the same retained file and page cache. */
struct uc1_state {
 _Atomic int command, done, ready, error;
 int witness, error_observations[4];
 uint64_t ns, inode, device, pfn, sync_inode, sync_device, sync_pfn;
};
static void uc1_wait(_Atomic int *value, int expected)
{ while (atomic_load(value) != expected) usleep(100); }
static void uc1_worker(struct uc1_state *state, const char *operation,
                       int file, int overlay, int rpc, int transfer)
{
 char buffer[8192];memset(buffer, 'u', sizeof(buffer));
 struct stat identity;
 if (fstat(file, &identity)) _exit(3);
 state->inode = identity.st_ino;state->device = identity.st_dev;
 void *mapping = mmap(NULL, 8192, PROT_READ, MAP_SHARED, file, 0);
 if (mapping == MAP_FAILED || *(volatile char *)mapping != 'u') _exit(3);
 int pagemap = open("/proc/self/pagemap", O_RDONLY);
 if (pagemap < 0) _exit(3);
 state->pfn = shared_pfn(pagemap, mapping);
 if(fstat(overlay,&identity)) _exit(3);
 state->sync_inode=identity.st_ino;state->sync_device=identity.st_dev;
 void *sync_mapping=mmap(NULL,8192,PROT_READ,MAP_SHARED,overlay,0);
 if(sync_mapping==MAP_FAILED || *(volatile char *)sync_mapping!='a') _exit(3);
 state->sync_pfn=shared_pfn(pagemap,sync_mapping);close(pagemap);
 int write_only=open("/lower/data/uc1work",O_WRONLY);if(write_only<0) _exit(3);
 int dead[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,dead)) _exit(3);close(dead[1]);
 atomic_store(&state->ready, 1);
 int previous = 0;
 for (;;) {
  int command;while ((command = atomic_load(&state->command)) == previous) usleep(100);
  previous = command;
  if (command == -1) break;
  if(command==12) {
   int failed=0;
   if(!strcmp(operation,"read")) {
    errno=0;state->error_observations[0]=pread(file,(void *)(uintptr_t)1,64,0);state->error_observations[1]=errno;
    errno=0;state->error_observations[2]=pread(write_only,buffer,64,0);state->error_observations[3]=errno;
    failed=state->error_observations[0]!=-1 || state->error_observations[1]!=EFAULT || state->error_observations[2]!=-1 || state->error_observations[3]!=EBADF;
   } else if(!strcmp(operation,"write")) {
    errno=0;state->error_observations[0]=pwrite(file,(void *)(uintptr_t)1,64,0);state->error_observations[1]=errno;
    errno=0;state->error_observations[2]=pwrite(overlay,buffer,64,0);state->error_observations[3]=errno;
    failed=state->error_observations[0]!=-1 || state->error_observations[1]!=EFAULT || state->error_observations[2]!=-1 || state->error_observations[3]!=EBADF;
   } else if(!strcmp(operation,"stat")) {
    struct stat value;errno=0;
    state->error_observations[0]=syscall(SYS_newfstatat,AT_FDCWD,"/lower/data/uc1-missing",&value,0);state->error_observations[1]=errno;
    errno=0;state->error_observations[2]=syscall(SYS_newfstatat,AT_FDCWD,(void *)(uintptr_t)1,&value,0);state->error_observations[3]=errno;
    failed=state->error_observations[0]!=-1 || state->error_observations[1]!=ENOENT || state->error_observations[2]!=-1 || state->error_observations[3]!=EFAULT;
   } else if(!strcmp(operation,"rpc")) {
    errno=0;state->error_observations[0]=send(rpc,(void *)(uintptr_t)1,64,MSG_NOSIGNAL);state->error_observations[1]=errno;
    errno=0;state->error_observations[2]=send(dead[0],buffer,64,MSG_NOSIGNAL);state->error_observations[3]=errno;
    failed=state->error_observations[0]!=-1 || state->error_observations[1]!=EFAULT || state->error_observations[2]!=-1 || state->error_observations[3]!=EPIPE;
   }
   if(failed) atomic_store(&state->error,1);
   atomic_store(&state->done,command);continue;
  }
  if (command == 9 || command == 10) {
   int failed=0;
   if(command==9) {
    memset(buffer,'v',64);failed=pwrite(file,buffer,64,0)!=64;
   } else {
    failed=pread(file,buffer,64,0)!=64;
    for(int j=0;j<64 && !failed;++j) failed=buffer[j]!='v';
    memset(buffer,'u',sizeof(buffer));
    if(pwrite(file,buffer,64,0)!=64) failed=1;
   }
   if(failed) atomic_store(&state->error,1);
   memset(buffer,'u',sizeof(buffer));atomic_store(&state->done,command);continue;
  }
  if(command==11) {
   if(fdatasync(overlay)) atomic_store(&state->error,1);
   atomic_store(&state->done,command);continue;
  }
  if (command == 8) {
   /* Untimed, deliberately outside the producer's argument promise. Buffers
    * have 8192 bytes; observe the actual returned count, never wait for 65. */
   int result = -1;
   if (!strcmp(operation,"read")) result=pread(file,buffer,65,0);
   if (!strcmp(operation,"write")) result=pwrite(file,buffer,65,0);
   if (!strcmp(operation,"rpc")) {
    result=send(rpc,buffer,65,0);
    if(result>0 && recv(rpc,buffer,result,MSG_WAITALL)!=result) result=-1;
   }
   if (!strcmp(operation,"stat")) {
    struct stat value;
    result=syscall(SYS_newfstatat,AT_FDCWD,"/lower/data/uc1link",&value,AT_SYMLINK_NOFOLLOW);
    if(!result) result=value.st_mode&S_IFMT;
   }
   state->witness=result;atomic_store(&state->done,command);continue;
  }
  int count = command >= 100 ? 16 : 20000;
  size_t bytes = command >= 100 ? 4096 : 64;
  uint64_t start = now();
  for (int i = 0; i < count; ++i) {
   int failed = 0;
   if (!strcmp(operation, "read")) {
    failed = pread(file, buffer, bytes, 0) != (ssize_t)bytes;
    for (size_t j = 0; j < bytes && !failed; ++j) failed = buffer[j] != 'u';
   } else if (!strcmp(operation, "write")) {
    failed = pwrite(file, buffer, bytes, 0) != (ssize_t)bytes;
   } else if (!strcmp(operation, "stat")) {
    struct stat value;
    if(command>=100)
     failed=syscall(SYS_newfstatat,AT_FDCWD,"/lower/data/uc1link",&value,AT_SYMLINK_NOFOLLOW) || !S_ISLNK(value.st_mode);
    else
     failed = syscall(SYS_newfstatat, AT_FDCWD, "/lower/data/uc1work", &value, 0) ||
              value.st_ino != state->inode || value.st_dev != state->device;
   } else if (!strcmp(operation, "sync")) {
    failed = command >= 100 ? fsync(overlay) : fdatasync(overlay);
   } else if (!strcmp(operation, "rpc")) {
    failed = send(rpc, buffer, bytes, 0) != (ssize_t)bytes ||
             recv(rpc, buffer, bytes, MSG_WAITALL) != (ssize_t)bytes;
    for (size_t j = 0; j < bytes && !failed; ++j) failed = buffer[j] != 'u';
   } else failed = 1;
   if (failed) {atomic_store(&state->error, 1);break;}
  }
  state->ns = now()-start;
  if (command == 100) {
   /* Actual SCM_RIGHTS transfer after restoration. Keep the same open file. */
   char byte;struct iovec io = {&byte, 1};char control[CMSG_SPACE(sizeof(int))];
   struct msghdr message = {.msg_iov=&io,.msg_iovlen=1,.msg_control=control,.msg_controllen=sizeof(control)};
   if (recvmsg(transfer, &message, 0) != 1) atomic_store(&state->error, 1);
   else {
    struct cmsghdr *c = CMSG_FIRSTHDR(&message);int received = -1;
    if (!c || c->cmsg_level != SOL_SOCKET || c->cmsg_type != SCM_RIGHTS) atomic_store(&state->error, 1);
    else {
     memcpy(&received, CMSG_DATA(c), sizeof(received));struct stat value;
     if (fstat(received, &value) || value.st_ino != state->inode ||
         value.st_dev != state->device || pread(received, buffer, 4096, 0) != 4096)
      atomic_store(&state->error, 1);
     close(received);
    }
   }
  }
  atomic_store(&state->done, command);
 }
 close(write_only);close(dead[0]);munmap(mapping, 8192);munmap(sync_mapping,8192);close(file);close(overlay);close(rpc);close(transfer);_exit(0);
}
static int uc1(const char *operation, int active)
{
 need(!mount("none", "/sys/fs/cgroup", "cgroup2", 0, NULL), "mount cgroups");
 for (int i=0;i<2;++i) {char path[64];snprintf(path,sizeof(path),"/sys/fs/cgroup/%c",'a'+i);need(!mkdir(path,0755),"make cgroup");}
 int file = open("/lower/data/uc1work", O_RDWR|O_CREAT, 0644);
 need(file >= 0, "open UC1 shared file");char data[8192];memset(data,'u',sizeof(data));
 need(pwrite(file,data,sizeof(data),0)==sizeof(data),"initialize shared file");
 unlink("/lower/data/uc1link");need(!symlink("uc1work","/lower/data/uc1link"),"diagnostic symlink");
 int overlay = open("/merged/shared",O_RDONLY);need(overlay>=0,"open overlay lower");
 struct uc1_state *state=mmap(NULL,2*sizeof(*state),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);
 need(state!=MAP_FAILED,"shared workload control");memset(state,0,2*sizeof(*state));
 pid_t workers[2],servers[2];int transfers[2];
 for(int i=0;i<2;++i) {
  int rpc[2],transfer[2];need(!socketpair(AF_UNIX,SOCK_STREAM,0,rpc),"RPC pair");
  need(!socketpair(AF_UNIX,SOCK_STREAM,0,transfer),"transfer pair");
  servers[i]=fork();need(servers[i]>=0,"RPC server");
  if(!servers[i]) {
   close(rpc[0]);close(transfer[0]);close(transfer[1]);
   for(;;) {ssize_t n=read(rpc[1],data,sizeof(data));if(!n)break;if(n<0)_exit(3);record_io(rpc[1],data,n,1);}
   _exit(0);
  }
  workers[i]=fork();need(workers[i]>=0,"workload fork");
  if(!workers[i]) {close(rpc[1]);close(transfer[0]);uc1_worker(&state[i],operation,file,overlay,rpc[0],transfer[1]);}
  close(rpc[0]);close(rpc[1]);close(transfer[1]);transfers[i]=transfer[0];
  uc1_wait(&state[i].ready,1);
  char path[80],pid[32];snprintf(path,sizeof(path),"/sys/fs/cgroup/%c/cgroup.procs",'a'+i);
  int group=open(path,O_WRONLY);need(group>=0,"open worker cgroup");
  int size=snprintf(pid,sizeof(pid),"%d",workers[i]);need(write(group,pid,size)==size,"move stopped worker");close(group);
 }
 need(state[0].inode==state[1].inode && state[0].device==state[1].device &&
      state[0].pfn && state[0].pfn==state[1].pfn,"same inode and physical page");
 struct owner owner={};uint64_t publish_ns=0,restore_ns=0;
 if(active) {uint64_t start=now();owner=publish(0);publish_ns=now()-start;}
 printf("operation,active,trial,worker,iterations,nanoseconds,inode,device,pfn\n");
 for(int trial=1;trial<=(active==3?0:7);++trial) for(int position=0;position<2;++position) {
  int i=(position+trial)%2;atomic_store(&state[i].command,trial);uc1_wait(&state[i].done,trial);
  need(!atomic_load(&state[i].error),"ordinary workload output");
  printf("%s,%d,%d,%c,20000,%llu,%llu,%llu,%llu\n",operation,active,trial,'a'+i,
   (unsigned long long)state[i].ns,(unsigned long long)state[i].inode,
   (unsigned long long)state[i].device,(unsigned long long)state[i].pfn);
 }
 if(active==3 && strcmp(operation,"sync")) {
  for(int i=0;i<2;++i) {
   atomic_store(&state[i].command,12);uc1_wait(&state[i].done,12);
   fprintf(stderr,"UC1_ERRNO operation=%s worker=%c return1=%d errno1=%d return2=%d errno2=%d\n",operation,'a'+i,state[i].error_observations[0],state[i].error_observations[1],state[i].error_observations[2],state[i].error_observations[3]);
   need(!atomic_load(&state[i].error),"original fault/error behavior at stable arguments");
  }
  fprintf(stderr,"UC1_ERRORS operation=%s selected_and_peer=1 original_errno_oracles=1 PASS\n",operation);
 }
 if(!strcmp(operation,"write")) {
  atomic_store(&state[0].command,9);uc1_wait(&state[0].done,9);
  atomic_store(&state[1].command,10);uc1_wait(&state[1].done,10);
  need(!atomic_load(&state[0].error) && !atomic_load(&state[1].error),"selected write visible to unselected peer");
  fputs("UC1_WRITE_EFFECT selected_pattern=v peer_readback=v restored_pattern=u PASS\n",stderr);
 }
 if(!strcmp(operation,"sync")) {
  need(state[0].sync_inode==state[1].sync_inode && state[0].sync_device==state[1].sync_device &&
       state[0].sync_pfn && state[0].sync_pfn==state[1].sync_pfn,"same actual sync descriptor inode and page");
  for(int i=0;i<2;++i) {atomic_store(&state[i].command,11);uc1_wait(&state[i].done,11);need(!atomic_load(&state[i].error),"sync descriptor operation");}
  fprintf(stderr,"UC1_SYNC_IDENTITY inode=%llu device=%llu pfn=%llu both_workers=1 PASS\n",(unsigned long long)state[0].sync_inode,(unsigned long long)state[0].sync_device,(unsigned long long)state[0].sync_pfn);
 }
 if(strcmp(operation,"sync")) {
  for(int i=0;i<2;++i) {atomic_store(&state[i].command,8);uc1_wait(&state[i].done,8);}
  fprintf(stderr,"UC1_WITNESS operation=%s active=%d selected=%d peer=%d assumption_violation=1 untimed=1\n",operation,active,state[0].witness,state[1].witness);
 }
 if(active) {uint64_t start=now();restore(owner);restore_ns=now()-start;}
 /* Change shared open flags and call sizes only after detach has completed. */
 need(fcntl(file,F_SETFL,O_NONBLOCK)==0,"change shared handle flags");
 for(int i=0;i<2;++i) {
  atomic_store(&state[i].command,100);
  char byte='f';struct iovec io={&byte,1};char control[CMSG_SPACE(sizeof(int))]={};
  struct msghdr message={.msg_iov=&io,.msg_iovlen=1,.msg_control=control,.msg_controllen=sizeof(control)};
  struct cmsghdr *c=CMSG_FIRSTHDR(&message);c->cmsg_level=SOL_SOCKET;c->cmsg_type=SCM_RIGHTS;c->cmsg_len=CMSG_LEN(sizeof(int));
  memcpy(CMSG_DATA(c),&file,sizeof(file));need(sendmsg(transfers[i],&message,0)==1,"transfer retained descriptor");
  uc1_wait(&state[i].done,100);need(!atomic_load(&state[i].error),"restored changed assumptions and transferred handle");
  atomic_store(&state[i].command,-1);close(transfers[i]);
 }
 if(!strcmp(operation,"stat")) fputs("UC1_STAT_RESTORE nofollow=1 both_workers=1 PASS\n",stderr);
 for(int i=0;i<2;++i) {
  int status;need(waitpid(workers[i],&status,0)==workers[i] && WIFEXITED(status) && !WEXITSTATUS(status),"worker cleanup");
  need(!kill(servers[i],SIGTERM),"stop echo server");need(waitpid(servers[i],&status,0)==servers[i],"server cleanup");
  char path[64];snprintf(path,sizeof(path),"/sys/fs/cgroup/%c",'a'+i);need(!rmdir(path),"retire cgroup");
 }
 fprintf(stderr,"UC1_CONTROL operation=%s active=%d publish_ns=%llu restore_ns=%llu changed_size=4096 flags_changed=1 scm_rights=1 shared_page=1 PASS\n",operation,active,(unsigned long long)publish_ns,(unsigned long long)restore_ns);
 close(file);close(overlay);munmap(state,2*sizeof(*state));need(!umount("/sys/fs/cgroup"),"unmount cgroups");return 0;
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
 if ((argc == 2 || argc == 3) && !strcmp(argv[1], "--containers")) {
  char *end = NULL;errno = 0;
  uint64_t minimum = argc == 3 ? strtoull(argv[2], &end, 10) : 128;
  need(minimum && !errno && (argc == 2 || (end != argv[2] && !*end)), "iteration count");
  return containers(minimum);
 }
 if (argc == 4 && !strcmp(argv[1], "--uc1")) return uc1(argv[2],atoi(argv[3]));
 if (argc == 4 && !strcmp(argv[1], "--hold")) {
  int release = atoi(argv[2]), ready = atoi(argv[3]);char byte[64] = {'r'};
  record_io(ready, byte, sizeof(byte), 1);close(ready);record_io(release, byte, sizeof(byte), 0);close(release);return byte[0] == 'q' ? 0 : 2;
 }
 long pgid = syscall(SYS_getpgid, 0), sid = syscall(SYS_getsid, 0);
 printf("%ld,%ld\n", pgid, sid);
 if (argc != 2) return 2;
 if (!strcmp(argv[1], "canary")) return pgid == 63001 && sid == 63002 ? 0 : 1;
 if (!strcmp(argv[1], "native")) return pgid >= 0 && sid >= 0 && pgid != 63001 && sid != 63002 ? 0 : 1;
 return 2;
}
