// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>
#include "../link/entry_bpf.h"
#include "../link/kernel_rule.h"
#include "ptview_fixture.h"

static FILE *checks;
static int failures;
static void check(const char *name, long actual, long expected)
{
 fprintf(checks, "%s,%ld,%ld,%d\n", name, expected, actual, actual == expected);
 fflush(checks);
 if (actual != expected) {fprintf(stderr, "%s: got %ld, expected %ld (errno %d)\n", name, actual, expected, errno);++failures;}
}
static void require(const char *name, long actual, long expected)
{ check(name, actual, expected);if (failures) exit(2); }
static void put_text(const char *path, const char *text)
{
 int fd = open(path, O_WRONLY);require("open_control_file", fd >= 0, 1);
 require("write_control_file", write(fd, text, strlen(text)), strlen(text));close(fd);
}
static void byte_out(int fd, char value) { require("pipe_write", write(fd, &value, 1), 1); }
static char byte_in(int fd) { char value;require("pipe_read", read(fd, &value, 1), 1);return value; }
static int module_btf(void)
{
 uint32_t id = 0;
 while (!bpf_btf_get_next_id(id, &id)) {
  int fd = bpf_btf_get_fd_by_id(id);if (fd < 0) continue;
  char name[128] = {};
  struct bpf_btf_info info = {.name = (uintptr_t)name, .name_len = sizeof(name)};
  uint32_t size = sizeof(info);
  if (!bpf_btf_get_info_by_fd(fd, &info, &size) && !strcmp(name, "ptview_fixture")) return fd;
  close(fd);
 }
 return -1;
}
#define INS(C,D,S,O,I) ((struct bpf_insn){.code=(C),.dst_reg=(D),.src_reg=(S),.off=(O),.imm=(I)})
static int rule(uint64_t cgroup)
{
 struct bpf_insn code[] = {
  INS(BPF_LDX|BPF_MEM|BPF_DW, 2, 1, offsetof(struct bpf_kernel_rule_ctx,cgroup), 0),
  INS(BPF_LD|BPF_DW|BPF_IMM, 3, 0, 0, (uint32_t)cgroup), INS(0, 0, 0, 0, cgroup >> 32),
  INS(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 0),
  INS(BPF_JMP|BPF_JNE|BPF_X, 2, 3, 1, 0),
  INS(BPF_ALU64|BPF_MOV|BPF_K, 0, 0, 0, 1), INS(BPF_JMP|BPF_EXIT, 0, 0, 0, 0),
 };
 char log[65536] = {};
 int fd = rt_kernel_rule_load(code, sizeof(code)/sizeof(code[0]), log, sizeof(log), "l8_cgroup");
 if (fd < 0) fprintf(stderr, "rule: %s\n", log);
 return fd;
}

static struct l8_probe probe(int fd)
{ struct l8_probe value = {};require("probe", ioctl(fd, L8_PROBE, &value), 0);return value; }
static uint64_t page_pfn(void *address)
{
 uint64_t entry;
 int fd = open("/proc/self/pagemap", O_RDONLY);require("pagemap", fd >= 0, 1);
 require("pagemap_read", pread(fd, &entry, 8, (uintptr_t)address / 4096 * 8), 8);close(fd);
 require("page_present", entry >> 63, 1);
 return entry & ((UINT64_C(1) << 55) - 1);
}
static void pin_cpu(int cpu)
{ cpu_set_t set;CPU_ZERO(&set);CPU_SET(cpu, &set);require("pin_cpu", sched_setaffinity(0, sizeof(set), &set), 0); }
static void read_file(int fd)
{
 char text[8192];memset(text, 0, sizeof(text));
 require("overlay_pread", pread(fd, text, sizeof(text), 0), 8192);
 for (size_t i = 0; i < sizeof(text); ++i) if (text[i] != (char)('a' + i % 23)) {
  check("overlay_bytes", 0, 1);return;
 }
 check("overlay_bytes", 1, 1);
}
static void benchmarks(int fd, int selected)
{
 char path[128];snprintf(path, sizeof(path), "/output/cost-%d.csv", selected);
 FILE *output = fopen(path, "w");require("open_cost", !!output, 1);
 fputs("trial,arm,iterations,ns,cycles,dtlb,itlb,dtlb_error,itlb_error,checksum,boundary_cycles,instruction_probe_cycles,data_probe_cycles\n", output);
 for (int trial = 0; trial < 24; ++trial) for (int offset = 0; offset < (selected ? 3 : 1); ++offset) {
  /* Alternate ordering of L6/CR3/same-view trials. Native is a separate
   * unbound execution of the same image and code, without a private mm. */
  int arm = selected ? 1 + (trial + offset) % 3 : 0;
  struct l8_bench result = {.arm = arm, .iterations = 10000};
  require("benchmark", ioctl(fd, L8_BENCH, &result), 0);
  uint64_t wanted = (uint64_t)result.iterations * (result.iterations - 1) +
   (uint64_t)result.iterations * (arm == 3 ? 236 : arm ? 136 : 36);
  check("benchmark_executed_bodies", result.checksum, wanted);
  fprintf(output, "%d,%d,%u,%llu,%llu,%llu,%llu,%d,%d,%llu,%llu,%llu,%llu\n", trial, arm, result.iterations,
   (unsigned long long)result.ns, (unsigned long long)result.cycles,
   (unsigned long long)result.dtlb, (unsigned long long)result.itlb,
   result.dtlb_error, result.itlb_error, (unsigned long long)result.checksum,
   (unsigned long long)result.boundary_cycles, (unsigned long long)result.instruction_probe_cycles,
   (unsigned long long)result.data_probe_cycles);
 }
 fclose(output);
}

struct child_result { uint64_t pfn[2], table_va, entry_va; int failures; };
static void child(int selected, int to_parent, int from_parent)
{
 char name[128];snprintf(name, sizeof(name), "/output/checks-%d.csv", selected);
 checks = fopen(name, "w");if (!checks) _exit(2);
 fputs("check,expected,actual,passed\n", checks);failures = 0;
 pin_cpu(selected);
 char group[128];snprintf(group, sizeof(group), "/sys/fs/cgroup/%s/cgroup.procs", selected ? "canary" : "peer");
 char pid[32];snprintf(pid, sizeof(pid), "%d", getpid());put_text(group, pid);
 require("container_mount_namespace", unshare(CLONE_NEWNS | CLONE_NEWUTS), 0);
 require("private_mounts", mount(NULL, "/", NULL, MS_REC | MS_PRIVATE, NULL), 0);
 require("container_hostname", sethostname(selected ? "view-b" : "view-a", 6), 0);
 require("container_overlay", mount("overlay", "/merged", "overlay", 0,
  selected ? "lowerdir=/lower/data,upperdir=/upper/b,workdir=/upper/wb" :
             "lowerdir=/lower/data,upperdir=/upper/a,workdir=/upper/wa"), 0);
 int control = open("/dev/l8-ptview", O_RDWR);require("open_device", control >= 0, 1);
 int file = open("/merged/shared", O_RDONLY);require("open_overlay", file >= 0, 1);
 struct l8_probe before = probe(control);
 if (selected) require("start_lazy_borrower", ioctl(control, L8_LAZY_START), 0);
 require("bind_rule", ioctl(control, L8_BIND), 0);
 if (selected) {
  struct l8_lazy_result lazy;require("finish_lazy_borrower", ioctl(control, L8_LAZY_END, &lazy), 0);
  check("borrower_before_publication", lazy.before, 24);
  check("borrower_after_publication_global", lazy.after, 24);
 }
 struct l8_probe active = probe(control);
 check("table_address_unchanged", active.table_va, before.table_va);
 check("entry_address_unchanged", active.entry_va, before.entry_va);
 check("direct_call_view", active.direct_result, selected ? 124 : 24);
 check("cross_page_before", before.cross_page_value, 0);
 check("cross_page_selected", active.cross_page_value, selected ? UINT64_C(0x1122334455667788) : 0);
 check("cross_page_neighbours", active.cross_page_neighbours, 0xa55a);
 check("same_view_no_cr3_write", active.same_view_token, 0);
 const uint64_t pfn_mask = UINT64_C(0x000ffffffffff000), global_bit = 1 << 8;
 check("table_mapping_private", !!((active.table_leaf ^ active.original_table_leaf) & pfn_mask), selected);
 check("entry_mapping_private", !!((active.entry_leaf ^ active.original_entry_leaf) & pfn_mask), selected);
 check("table_not_global", !!(active.table_leaf & global_bit), 0);
 check("entry_not_global", !!(active.entry_leaf & global_bit), 0);
 check("unchanged_neighbour_stays_global", !!(active.neighbour_leaf & global_bit), !!(active.original_neighbour_leaf & global_bit));
 check("unchanged_neighbour_same_page", (active.neighbour_leaf ^ active.original_neighbour_leaf) & pfn_mask, 0);
 FILE *leaves;snprintf(name, sizeof(name), "/output/leaves-%d.csv", selected);
 leaves = fopen(name, "w");require("leaf_output", !!leaves, 1);
 fputs("leaf,before,global,active\n", leaves);
 fprintf(leaves, "table,%llu,%llu,%llu\nentry,%llu,%llu,%llu\n",
  (unsigned long long)active.before_table_leaf, (unsigned long long)active.original_table_leaf,
  (unsigned long long)active.table_leaf, (unsigned long long)active.before_entry_leaf,
  (unsigned long long)active.original_entry_leaf, (unsigned long long)active.entry_leaf);fclose(leaves);
 uint64_t initial_reads = active.reads;
 for (int i = 0; i < 128; ++i) read_file(file);
 active = probe(control);
 if (selected) check("ext4_selected_read_iter", active.reads >= initial_reads + 128, 1);
 void *mapping = mmap(NULL, 8192, PROT_READ, MAP_SHARED, file, 0);
 require("overlay_mmap", mapping != MAP_FAILED, 1);
 volatile char *bytes = mapping;check("mapped_bytes", bytes[0] == 'a' && bytes[4096] == 'a' + 4096 % 23, 1);
 struct child_result result = {.pfn = {page_pfn(mapping), page_pfn((char *)mapping + 4096)},
  .table_va = active.table_va, .entry_va = active.entry_va};
 require("nonzero_shared_pfn", result.pfn[0] != 0 && result.pfn[1] != 0, 1);
 /* Finish the preemption-disabled borrower control in both children before
  * either starts PMU setup under the shared fixture owner mutex. */
 byte_out(to_parent, 'b');require("micro_cold_setup_complete", byte_in(from_parent), 'b');
 benchmarks(control, selected);
 if (selected) require("queue_inherited_work", ioctl(control, L8_QUEUE), 0);
 result.failures = failures;
 require("send_container_state", write(to_parent, &result, sizeof(result)), sizeof(result));
 require("parent_removed_rule", byte_in(from_parent), 'r');
 if (selected) {
  check("busy_mm_rollback_refused", ioctl(control, L8_BIND), -1);
  check("busy_mm_errno", errno, EBUSY);
  require("release_work", ioctl(control, L8_RELEASE), 0);
  struct l8_work_result work;
  require("work_completes", ioctl(control, L8_WORK, &work), 0);
  check("queued_work_retains_view", work.work, 124);
  check("hardirq_defaults_global", work.hardirq_global, 24);
  check("hardirq_context", work.hardirq_context, 1);
  check("worker_restores_global", work.worker_after, 24);
  check("softirq_defaults_global", work.timer_global, 24);
  check("resolved_softirq_uses_view", work.timer_selected, 124);
  check("softirq_restores_global", work.timer_after, 24);
 }
 require("rollback_at_boundary", ioctl(control, L8_BIND), 0);
 struct l8_probe restored = probe(control);
 check("direct_call_rollback", restored.direct_result, 24);
 check("cross_page_rollback", restored.cross_page_value, 0);
 check("cross_page_rollback_neighbours", restored.cross_page_neighbours, 0xa55a);
 check("table_mapping_rollback", (restored.table_leaf ^ restored.original_table_leaf) & pfn_mask, 0);
 check("entry_mapping_rollback", (restored.entry_leaf ^ restored.original_entry_leaf) & pfn_mask, 0);
 uint64_t old_reads = restored.reads;
 read_file(file);restored = probe(control);
 check("ext4_read_rollback", restored.reads, old_reads);
 munmap(mapping, 8192);close(file);close(control);fclose(checks);_exit(failures ? 2 : 0);
}

static int prepare_choice(uint64_t cgroup)
{
 struct btf *base = btf__parse("/sys/kernel/btf/vmlinux", NULL);
 require("kernel_types", libbpf_get_error(base), 0);
 struct btf *types = btf__parse_split("/sys/kernel/btf/ptview_fixture", base);
 require("module_types", libbpf_get_error(types), 0);
 int btf = module_btf();require("module_btf", btf >= 0, 1);
 int type = btf__find_by_name_kind(types, "l8_methods", BTF_KIND_STRUCT);
 int var = btf__find_by_name_kind(types, "l8_original_methods", BTF_KIND_VAR);
 int func = btf__find_by_name_kind(types, "l8_selected_step", BTF_KIND_FUNC);
 require("method_type", type > 0, 1);require("method_table", var > 0, 1);require("method_body", func > 0, 1);
 int program = rt_native_program_load(btf, func, "l8_selected");require("load_native_version", program >= 0, 1);
 int map = rt_operations_map_create(btf, type, var, 8, "l8_selection");require("prepare_table", map >= 0, 1);
 uint32_t key = 0;uint64_t value = program;require("populate_table", bpf_map_update_elem(map, &key, &value, BPF_ANY), 0);
 int policy = rule(cgroup);require("verified_rule", policy >= 0, 1);
 struct bpf_kernel_rule_version version = {.operations_count = 1, .operations_fds = (uintptr_t)&map};
 int link = rt_kernel_rule_link(policy, &version, 1, 0);require("rule_link", link >= 0, 1);
 close(policy);close(map);close(program);close(btf);btf__free(types);btf__free(base);
 return link;
}

static void capabilities(int fd)
{
 struct l8_caps caps;
 require("capability_query", ioctl(fd, L8_CAPS, &caps), 0);
 FILE *output = fopen("/output/capabilities.csv", "w");require("capability_file", !!output, 1);
 fputs("pcid,invpcid,pcide,pti,la57,cr3,cr4\n", output);
 fprintf(output, "%u,%u,%u,%u,%u,%llu,%llu\n", caps.pcid, caps.invpcid,
  (unsigned)((caps.cr4 >> 17) & 1), caps.pti, caps.la57,
  (unsigned long long)caps.cr3, (unsigned long long)caps.cr4);fclose(output);
 FILE *clocks = fopen("/output/clocks.csv", "w");require("clock_probe_file", !!clocks, 1);
 fputs("clock,return_code,errno\n", clocks);
 const clockid_t ids[] = {CLOCK_MONOTONIC, CLOCK_MONOTONIC_RAW, CLOCK_PROCESS_CPUTIME_ID};
 const char *names[] = {"monotonic", "monotonic_raw", "process_cputime"};
 for (size_t i = 0; i < sizeof(ids)/sizeof(ids[0]); ++i) {
  struct timespec time;errno = 0;int result = clock_gettime(ids[i], &time);
  fprintf(clocks, "%s,%d,%d\n", names[i], result, errno);
 }
 fclose(clocks);
 if (getenv("L8_EXPECT_PTI")) check("requested_pti_active", caps.pti, atoi(getenv("L8_EXPECT_PTI")));
 if (getenv("L8_REQUIRE_PCID")) {
  check("requested_pcid_active", caps.pcid && caps.invpcid && ((caps.cr4 >> 17) & 1), 1);
 }
}

#include "ptview_read_check.h"

int main(void)
{
 checks = fopen("/output/checks.csv", "w");if (!checks) return 2;
 fputs("check,expected,actual,passed\n", checks);
 FILE *dev = fopen("/sys/class/misc/l8-ptview/dev", "r");require("device_description", !!dev, 1);
 unsigned int major, minor;require("device_numbers", fscanf(dev, "%u:%u", &major, &minor), 2);fclose(dev);
 require("device_node", !mknod("/dev/l8-ptview", S_IFCHR | 0600, makedev(major,minor)) || errno == EEXIST, 1);
 int caps_fd = open("/dev/l8-ptview", O_RDWR);require("capability_device", caps_fd >= 0, 1);
 capabilities(caps_fd);close(caps_fd);
 if (getenv("L8_WHOLE_ONLY")) return whole_reads(getenv("L8_NATIVE_ONLY") != NULL);
 if (getenv("L8_NATIVE_ONLY")) {
  pin_cpu(1);
  int control = open("/dev/l8-ptview", O_RDWR);require("native_device", control >= 0, 1);
  require("native_entry", probe(control).direct_result, 24);
  int input = open("/lower/data/shared", O_RDONLY);require("native_file", input >= 0, 1);
  read_file(input);benchmarks(control, 0);close(input);close(control);fclose(checks);return failures ? 2 : 0;
 }
 require("mount_cgroups", mount("none", "/sys/fs/cgroup", "cgroup2", 0, NULL), 0);
 require("canary_group", mkdir("/sys/fs/cgroup/canary", 0755), 0);
 require("peer_group", mkdir("/sys/fs/cgroup/peer", 0755), 0);
 struct stat info;require("canary_id", stat("/sys/fs/cgroup/canary", &info), 0);
 int link = prepare_choice(info.st_ino);
 int to_parent[2][2], from_parent[2][2];pid_t children[2];
 for (int i = 0; i < 2; ++i) {
  require("pipe_to_parent", pipe(to_parent[i]), 0);require("pipe_from_parent", pipe(from_parent[i]), 0);
 }
 for (int i = 0; i < 2; ++i) {
  children[i] = fork();require("fork_container", children[i] >= 0, 1);
  if (!children[i]) {
   for (int j = 0; j < 2; ++j) {
    close(to_parent[j][0]);close(from_parent[j][1]);
    if (j != i) {close(to_parent[j][1]);close(from_parent[j][0]);}
   }
   fclose(checks);child(i, to_parent[i][1], from_parent[i][0]);
  }
 }
 for (int i = 0; i < 2; ++i) {close(to_parent[i][1]);close(from_parent[i][0]);}
 for (int i = 0; i < 2; ++i) require("micro_child_ready", byte_in(to_parent[i][0]), 'b');
 for (int i = 0; i < 2; ++i) byte_out(from_parent[i][1], 'b');
 struct child_result state[2];
 for (int i = 0; i < 2; ++i) require("container_finished_reads", read(to_parent[i][0], &state[i], sizeof(state[i])), sizeof(state[i]));
 check("same_lower_page_0", state[0].pfn[0], state[1].pfn[0]);
 check("same_lower_page_1", state[0].pfn[1], state[1].pfn[1]);
 check("same_table_virtual_address", state[0].table_va, state[1].table_va);
 check("same_entry_virtual_address", state[0].entry_va, state[1].entry_va);
 for (int i = 0; i < 2; ++i) check("container_read_checks", state[i].failures, 0);
 FILE *shared = fopen("/output/shared-pages.csv", "w");
 fputs("container,page0_pfn,page1_pfn,table_va,entry_va\n", shared);
 for (int i = 0; i < 2; ++i) fprintf(shared, "%d,%llu,%llu,%llu,%llu\n", i,
  (unsigned long long)state[i].pfn[0], (unsigned long long)state[i].pfn[1],
  (unsigned long long)state[i].table_va, (unsigned long long)state[i].entry_va);
 fclose(shared);
 require("remove_rule", bpf_link_detach(link), 0);
 for (int i = 0; i < 2; ++i) byte_out(from_parent[i][1], 'r');
 for (int i = 0; i < 2; ++i) {int status;require("wait_container", waitpid(children[i], &status, 0), children[i]);check("container_passed", WIFEXITED(status) ? WEXITSTATUS(status) : -1, 0);}
 close(link);
 fclose(checks);return failures ? 2 : 0;
}
