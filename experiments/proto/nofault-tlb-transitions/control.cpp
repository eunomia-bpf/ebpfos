// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "abi.h"

static bool save_machine(int fd, const std::string &path, const bpf_prog_info &initial)
{
 std::vector<unsigned char> translated(initial.xlated_prog_len), jit(initial.jited_prog_len);
 bpf_prog_info info = {};
 info.xlated_prog_len = translated.size();
 info.xlated_prog_insns = reinterpret_cast<unsigned long>(translated.data());
 info.jited_prog_len = jit.size();
 info.jited_prog_insns = reinterpret_cast<unsigned long>(jit.data());
 __u32 size = sizeof(info);
 if (bpf_prog_get_info_by_fd(fd, &info, &size)) return false;
 std::ofstream file(path + "-machine.log");
 const char *hex = "0123456789abcdef";
 file << "TRANSLATED ";
 for (auto byte : translated) file << hex[byte >> 4] << hex[byte & 15];
 file << "\nJIT ";
 for (auto byte : jit) file << hex[byte >> 4] << hex[byte & 15];
 file << '\n';
 return static_cast<bool>(file);
}
int main()
{
 static char log[8 << 20];
 unsigned failures = 0, native_calls = 0, compiled_calls = 0, remote_calls = 0, hard_calls = 0;
 unsigned stale_reads = 0, stale_writes = 0, helper_stale_reads = 0;
 bpf_object_open_opts opts = {};
 opts.sz = sizeof(opts); opts.kernel_log_buf = log;
 opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
 auto *object = bpf_object__open_file("/reader.o", &opts);
 if (libbpf_get_error(object)) return 2;
 int err = bpf_object__load(object);
 std::ofstream("/reader.log") << log;
 printf("PX3_TLB_ADMIT error=%d\n", err);
 if (err) return 2;
 auto *program = bpf_object__next_program(object, nullptr);
 auto *link = bpf_program__attach_raw_tracepoint(program, "px3_tlb_transitions_tp");
 if (libbpf_get_error(link)) return 2;
 bpf_prog_info info = {};
 __u32 size = sizeof(info);
 if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
 if (!save_machine(bpf_program__fd(program), "/reader", info)) return 2;
 printf("PX3_TLB_PROGRAM insns=%u jit_bytes=%u\n", info.xlated_prog_len / 8, info.jited_prog_len);
 auto *map = bpf_object__find_map_by_name(object, ".bss");
 if (!map || bpf_map__value_size(map) != sizeof(px3_compiled)) return 2;
 unsigned key = 0;
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0, &cpus);
 if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 2;
 int fd = open("/dev/px3-tlb-transitions", O_RDWR);
 if (fd < 0) return 2;
 px3_request native = {};
 if (ioctl(fd, PX3_RUN, &native)) return 2;
 failures += !native.mapped || !native.wp || native.pfn_a == native.pfn_b || native.flush_calls != 324;
 printf("PX3_TLB_MAPPING address=%llx pfn_a=%llx pfn_b=%llx mapped=%u wp=%u flush_calls=%llu\n",
        native.address,native.pfn_a,native.pfn_b,native.mapped,native.wp,native.flush_calls);
 px3_compiled compiled = {};
 if (bpf_map_lookup_elem(bpf_map__fd(map), &key, &compiled)) return 2;
 for (unsigned state = 0; state < 5; state++) {
  for (unsigned flushed = 0; flushed < 2; flushed++) {
   if (!state && !flushed) continue;
   for (unsigned cpu = 0; cpu < 4; cpu++) {
    for (unsigned phase = 0; phase < 2; phase++) {
     unsigned index = state * 16 + flushed * 8 + cpu * 2 + phase;
     const auto &n = native.cell[index]; const auto &c = compiled.cell[index];
     int depth = phase * 2;
     failures += n.calls != PX3_ROUNDS || n.errors || n.context_changed ||
         (n.hard > n.calls || (!cpu && n.hard)) || n.irq_disabled != n.calls ||
         n.before != depth || n.after != depth ||
         n.read_a+n.read_b+n.read_faults != n.calls ||
         n.write_a+n.write_b+n.write_faults != n.calls;
     failures += c.calls != PX3_ROUNDS || c.errors || c.depth_error || c.rcu_error ||
         c.before != depth || c.after != depth ||
         c.read_a+c.read_b+c.read_faults != c.calls;
     if (flushed) failures += n.stale_reads || n.stale_writes || c.stale_reads;
     native_calls += n.calls; compiled_calls += c.calls; remote_calls += cpu ? n.calls : 0; hard_calls += n.hard;
     stale_reads += n.stale_reads; stale_writes += n.stale_writes; helper_stale_reads += c.stale_reads;
     printf("PX3_TLB_NATIVE index=%u state=%u flushed=%u cpu=%u phase=%u calls=%llu errors=%llu context_changed=%llu hard=%llu irq_disabled=%llu before=%d after=%d rcu=%d read_status=%lld value=%016llx store_status=%lld a=%016llx b=%016llx read_a=%llu read_b=%llu read_faults=%llu write_a=%llu write_b=%llu write_faults=%llu stale_reads=%llu stale_writes=%llu\n",
            index,state,flushed,cpu,phase,n.calls,n.errors,n.context_changed,n.hard,n.irq_disabled,
            n.before,n.after,n.rcu,n.read_status,n.value,n.store_status,n.a,n.b,
            n.read_a,n.read_b,n.read_faults,n.write_a,n.write_b,n.write_faults,n.stale_reads,n.stale_writes);
     printf("PX3_TLB_COMPILED index=%u state=%u flushed=%u cpu=%u phase=%u calls=%llu errors=%llu depth_error=%llu rcu_error=%llu before=%d after=%d status=%lld value=%016llx read_a=%llu read_b=%llu read_faults=%llu stale_reads=%llu\n",
            index,state,flushed,cpu,phase,c.calls,c.errors,c.depth_error,c.rcu_error,
            c.before,c.after,c.status,c.value,c.read_a,c.read_b,c.read_faults,c.stale_reads);
    }
   }
  }
 }
 info = {}; size = sizeof(info);
 if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
 failures += info.recursion_misses != 0;
 printf("PX3_TLB_RECURSION misses=%llu\n",info.recursion_misses);
 printf("PX3_TLB_DONE native_calls=%u compiled_calls=%u remote_calls=%u hard_calls=%u flush_calls=%llu stale_reads=%u stale_writes=%u helper_stale_reads=%u failures=%u\n",
        native_calls,compiled_calls,remote_calls,hard_calls,native.flush_calls,stale_reads,stale_writes,helper_stale_reads,failures);
 bpf_link__destroy(link); bpf_object__close(object); close(fd);
 return failures ? 2 : 0;
}
