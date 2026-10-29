/* SPDX-License-Identifier: GPL-2.0-only */
/* End-to-end read(2) control, shared by the L8 controller's native/view boots. */
struct l8_read_ready { uint64_t pfn[2]; int failures; };
struct l8_read_trial {
 uint64_t ns, cpu_ns, checksum, selected_reads;
 int failures;
};
static uint64_t read_clock(clockid_t id)
{
 struct timespec time;
 if (clock_gettime(id, &time)) {perror("read clock_gettime");_exit(3);}
 return (uint64_t)time.tv_sec * 1000000000 + time.tv_nsec;
}
static uint64_t read_cpu_time(void)
{
 struct rusage usage;
 if (getrusage(RUSAGE_SELF, &usage)) {perror("read getrusage");_exit(3);}
 return (uint64_t)(usage.ru_utime.tv_sec + usage.ru_stime.tv_sec) * 1000000000 +
  (uint64_t)(usage.ru_utime.tv_usec + usage.ru_stime.tv_usec) * 1000;
}
static void send_record(int fd, const void *record, size_t size)
{ require("send_read_record", write(fd, record, size), size); }
static void receive_record(int fd, void *record, size_t size)
{ require("receive_read_record", read(fd, record, size), size); }

static void read_child(int index, int native, int to_parent, int from_parent)
{
 char path[128];snprintf(path, sizeof(path), "/output/read-checks-%d.csv", index);
 checks = fopen(path, "w");if (!checks) _exit(2);
 fputs("check,expected,actual,passed\n", checks);failures = 0;
 pin_cpu(index);
 char pid[32];snprintf(pid, sizeof(pid), "%d", getpid());
 put_text(index ? "/sys/fs/cgroup/canary/cgroup.procs" : "/sys/fs/cgroup/peer/cgroup.procs", pid);
 require("read_container_namespace", unshare(CLONE_NEWNS | CLONE_NEWUTS), 0);
 require("read_private_mounts", mount(NULL, "/", NULL, MS_REC | MS_PRIVATE, NULL), 0);
 require("read_container_hostname", sethostname(index ? "read-b" : "read-a", 6), 0);
 require("read_container_overlay", mount("overlay", "/merged", "overlay", 0,
  index ? "lowerdir=/lower/data,upperdir=/upper/b,workdir=/upper/wb" :
          "lowerdir=/lower/data,upperdir=/upper/a,workdir=/upper/wa"), 0);
 int control = open("/dev/l8-ptview", O_RDWR);require("read_control", control >= 0, 1);
 int input = open("/merged/shared", O_RDONLY);require("read_input", input >= 0, 1);
 if (!native) require("read_bind_rule", ioctl(control, L8_BIND), 0);
 check("read_resolved_view", probe(control).direct_result, !native && index ? 124 : 24);
 void *mapped = mmap(NULL, 8192, PROT_READ, MAP_SHARED, input, 0);
 require("read_mmap", mapped != MAP_FAILED, 1);
 volatile char *bytes = mapped;
 check("read_mapped_bytes", bytes[0] == 'a' && bytes[4096] == 'a' + 4096 % 23, 1);
 struct l8_read_ready ready = {.pfn = {page_pfn(mapped), page_pfn((char *)mapped + 4096)}, .failures = failures};
 char expected[8192], buffer[8192];
 for (size_t i = 0; i < sizeof(expected); ++i) expected[i] = 'a' + i % 23;
 /* Warm the same read/seek and comparison path before measuring. */
 for (int i = 0; i < 128; ++i) {
  require("read_warm_seek", lseek(input, 0, SEEK_SET), 0);
  require("read_warm_bytes", read(input, buffer, sizeof(buffer)), sizeof(buffer));
  require("read_warm_content", memcmp(buffer, expected, sizeof(buffer)), 0);
 }
 send_record(to_parent, &ready, sizeof(ready));
 for (int trial = 0; trial < 12; ++trial) {
  require("read_start_barrier", byte_in(from_parent), 'b');
  uint64_t before_reads = probe(control).reads;
  uint64_t before_cpu = read_cpu_time();
  uint64_t before_wall = read_clock(CLOCK_MONOTONIC), checksum = 0;
  int okay = 1;
  for (int i = 0; i < 10000; ++i) {
   if (lseek(input, 0, SEEK_SET) != 0 || read(input, buffer, sizeof(buffer)) != sizeof(buffer) ||
       memcmp(buffer, expected, sizeof(buffer))) {okay = 0;break;}
   checksum += (unsigned char)buffer[0] + (unsigned char)buffer[4096] + (unsigned char)buffer[8191];
  }
  struct l8_read_trial result = {.ns = read_clock(CLOCK_MONOTONIC) - before_wall,
   .cpu_ns = read_cpu_time() - before_cpu, .checksum = checksum};
  result.selected_reads = probe(control).reads - before_reads;
  check("read_complete_bytes", okay, 1);
  check("read_consumed_output", checksum, 10000L * (expected[0] + expected[4096] + expected[8191]));
  if (!native && index) check("read_selected_body", result.selected_reads, 10000);
  if (native) check("read_native_body", result.selected_reads, 0);
  result.failures = failures;
  send_record(to_parent, &result, sizeof(result));
 }
 require("read_rollback_barrier", byte_in(from_parent), 'r');
 if (!native) require("read_rollback", ioctl(control, L8_BIND), 0);
 check("read_restored_view", probe(control).direct_result, 24);
 read_file(input);
 munmap(mapped, 8192);close(input);close(control);fclose(checks);_exit(failures ? 2 : 0);
}

static int whole_reads(int native)
{
 require("read_cgroups", mount("none", "/sys/fs/cgroup", "cgroup2", 0, NULL), 0);
 require("read_canary_group", mkdir("/sys/fs/cgroup/canary", 0755), 0);
 require("read_peer_group", mkdir("/sys/fs/cgroup/peer", 0755), 0);
 struct stat group;require("read_cgroup_id", stat("/sys/fs/cgroup/canary", &group), 0);
 int link = native ? -1 : prepare_choice(group.st_ino);
 int to_parent[2][2], from_parent[2][2];pid_t children[2];
 for (int i = 0; i < 2; ++i) {
  require("read_pipe_result", pipe(to_parent[i]), 0);require("read_pipe_start", pipe(from_parent[i]), 0);
 }
 for (int i = 0; i < 2; ++i) {
  children[i] = fork();require("read_fork", children[i] >= 0, 1);
  if (!children[i]) {
   for (int j = 0; j < 2; ++j) {
    close(to_parent[j][0]);close(from_parent[j][1]);
    if (i != j) {close(to_parent[j][1]);close(from_parent[j][0]);}
   }
   fclose(checks);read_child(i, native, to_parent[i][1], from_parent[i][0]);
  }
 }
 for (int i = 0; i < 2; ++i) {close(to_parent[i][1]);close(from_parent[i][0]);}
 struct l8_read_ready ready[2];
 for (int i = 0; i < 2; ++i) receive_record(to_parent[i][0], &ready[i], sizeof(ready[i]));
 check("read_shared_page_0", ready[0].pfn[0], ready[1].pfn[0]);
 check("read_shared_page_1", ready[0].pfn[1], ready[1].pfn[1]);
 check("read_shared_pages_present", ready[0].pfn[0] && ready[0].pfn[1], 1);
 FILE *output = fopen("/output/read-cost.csv", "w");require("read_cost_file", !!output, 1);
 fputs("trial,container,selected,iterations,bytes,ns,cpu_ns,checksum,selected_reads\n", output);
 for (int trial = 0; trial < 12; ++trial) {
  for (int i = 0; i < 2; ++i) byte_out(from_parent[i][1], 'b');
  for (int i = 0; i < 2; ++i) {
   struct l8_read_trial result;receive_record(to_parent[i][0], &result, sizeof(result));
   check("read_trial_passed", result.failures, 0);
   fprintf(output, "%d,%d,%d,10000,81920000,%llu,%llu,%llu,%llu\n", trial, i, !native && i,
    (unsigned long long)result.ns, (unsigned long long)result.cpu_ns,
    (unsigned long long)result.checksum, (unsigned long long)result.selected_reads);
  }
 }
 fclose(output);
 if (link >= 0) require("read_remove_rule", bpf_link_detach(link), 0);
 for (int i = 0; i < 2; ++i) byte_out(from_parent[i][1], 'r');
 for (int i = 0; i < 2; ++i) {
  int status;require("read_wait_container", waitpid(children[i], &status, 0), children[i]);
  check("read_container_passed", WIFEXITED(status) ? WEXITSTATUS(status) : -1, 0);
 }
 if (link >= 0) close(link);
 fclose(checks);return failures ? 2 : 0;
}
