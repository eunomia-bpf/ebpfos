// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include <cstring>
#include <cerrno>
#include <fstream>
#include "abi.h"
static bpf_object *object;
static bpf_link *entry_link;
static int map_fd;
static bool load(void)
{
 static char log[1 << 20];
 bpf_object_open_opts opts = {}; opts.sz = sizeof(opts);
 opts.kernel_log_buf = log; opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
 object = bpf_object__open_file("/component.o", &opts);
 if (libbpf_get_error(object)) return false;
 int err = bpf_object__load(object);
 std::ofstream("/component.log") << log;
 printf("PX3_UCTX_ADMISSION accepted=%u error=%d\n", !err, err);
 if (err) return false;
 auto *program = bpf_object__next_program(object, nullptr);
 bpf_prog_info info = {}; __u32 size = sizeof(info);
 if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return false;
 printf("PX3_UCTX_PROGRAM type=%u insns=%u jit_bytes=%u\n", info.type, info.xlated_prog_len/8, info.jited_prog_len);
 auto *map = bpf_object__find_map_by_name(object, ".bss");
 if (!map || bpf_map__value_size(map) != sizeof(px3_output)) return false;
 map_fd = bpf_map__fd(map);
 entry_link = bpf_program__attach_raw_tracepoint(program, "px3_user_store_context_tp");
 return !libbpf_get_error(entry_link);
}
int main(int argc, char **argv)
{
 if (argc != 2 || (strcmp(argv[1], "native") && strcmp(argv[1], "bpf"))) return 2;
 bool compiled = !strcmp(argv[1], "bpf");
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0, &cpus);
 if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 2;
 unsigned long long task = (static_cast<unsigned long long>(getpid()) << 32) | syscall(SYS_gettid);
 if (compiled && !load()) return 2;
 int device = open("/dev/px3-user-store-context", O_RDWR);
 if (device < 0) return 2;
 unsigned long page_size = sysconf(_SC_PAGESIZE);
 auto *pages = static_cast<unsigned char *>(mmap(nullptr, page_size*2, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0));
 if (pages == MAP_FAILED) return 2;
 memset(pages, 0x55, page_size*2);
 if (mprotect(pages+page_size, page_size, PROT_READ)) return 2;
 unsigned failures = 0, cases = 0, hard_calls = 0;
 for (unsigned sample = 0; sample < 32; sample++) {
  for (unsigned kind = 0; kind < 3; kind++) {
   for (unsigned index = 0; index < 3; index++) {
    const char *name = index == 0 ? "resident" : index == 1 ? "null" : "crossing";
    unsigned char *address = index == 0 ? pages : index == 1 ? nullptr : pages+page_size-8;
    if (index == 0) memset(pages, 0x55, 16);
    if (index == 2) memset(pages+page_size-8, 0x55, 8);
    __u32 key = 0; px3_output output = {};
    if (compiled && bpf_map_update_elem(map_fd, &key, &output, 0)) return 2;
    px3_request request = {}; request.address = (unsigned long)address; request.kind = kind; request.compiled = compiled;
    if (ioctl(device, PX3_RUN, &request)) { perror("run"); return 2; }
    if (compiled && bpf_map_lookup_elem(map_fd, &key, &output)) return 2;
    int status = compiled ? output.status : request.status;
    int wanted = compiled && kind == 2 ? -EPERM : index == 0 ? 0 : -EFAULT;
    unsigned expected_changed = compiled && kind == 2 ? 0 : index == 0 ? 16 : index == 1 ? 0 : 8;
    unsigned changed = 0, changed_mask = 0, wrong = 0;
    if (address) for (unsigned i = 0; i < 16; i++) {
     if (address[i] == 0xa0+i) { changed++; changed_mask |= 1U<<i; }
     else wrong += address[i] != 0x55;
    }
    unsigned errors = status != wanted || changed != expected_changed || wrong || request.timeout || request.calls != 1 ||
     request.cpu != 0 || !request.same_task || !request.has_mm || request.task != task || request.changed_state ||
     request.irq_disabled != (kind != 0) || request.interrupt != (kind == 2) || request.hard != (kind == 2);
    errors += request.pagefault_before != 0 || request.pagefault_after != 0 || request.rcu_before != 0 || request.rcu_after != 0;
    if (compiled) errors += output.calls != 1 || output.task != task;
    failures += errors; cases++; hard_calls += request.hard;
    printf("PX3_UCTX_CASE method=%s name=%s sample=%u kind=%u status=%d wanted=%d changed=%u expected_changed=%u "
           "changed_mask=%u wrong=%u errors=%u calls=%u program_calls=%llu cpu=%u timeout=%u irq_disabled=%u "
           "interrupt=%u hard=%u has_mm=%u same_task=%u changed_state=%u pagefault_before=%d pagefault_after=%d "
           "rcu_before=%d rcu_after=%d preempt_before=%u preempt_after=%u\n",
           argv[1], name, sample, kind, status, wanted, changed, expected_changed, changed_mask, wrong, errors,
           request.calls, output.calls, request.cpu, request.timeout, request.irq_disabled, request.interrupt, request.hard,
           request.has_mm, request.same_task, request.changed_state, request.pagefault_before, request.pagefault_after,
           request.rcu_before, request.rcu_after, request.preempt_before, request.preempt_after);
   }
  }
 }
 printf("PX3_UCTX_DONE implementation=%s cases=%u hard_calls=%u failures=%u\n", argv[1], cases, hard_calls, failures);
 munmap(pages, page_size*2); close(device);
 if (compiled) { bpf_link__destroy(entry_link); bpf_object__close(object); }
 return failures ? 1 : 0;
}
