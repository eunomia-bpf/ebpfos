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
static std::string hex_data(const __u8 *data)
{
 const char *hex = "0123456789abcdef";
 std::string result;
 for (unsigned i = 0; i < PX3_BUFFER; i++) {
  result += hex[data[i] >> 4]; result += hex[data[i] & 15];
 }
 return result;
}

int main()
{
 static char log[8 << 20];
 unsigned failures = 0, native_calls = 0, compiled_calls = 0, timer_calls = 0, faults = 0;
 bpf_object_open_opts opts = {};
 opts.sz = sizeof(opts); opts.kernel_log_buf = log;
 opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
 auto *object = bpf_object__open_file("/reader.o", &opts);
 if (libbpf_get_error(object)) return 2;
 int err = bpf_object__load(object);
 std::ofstream("/reader.log") << log;
 printf("PX3_STOREPERM_ADMIT error=%d\n", err);
 if (err) return 2;
 auto *program = bpf_object__next_program(object, nullptr);
 auto *link = bpf_program__attach_raw_tracepoint(program, "px3_store_permissions_tp");
 if (libbpf_get_error(link)) return 2;
 bpf_prog_info info = {};
 __u32 size = sizeof(info);
 if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
 if (!save_machine(bpf_program__fd(program), "/reader", info)) return 2;
 printf("PX3_STOREPERM_PROGRAM insns=%u jit_bytes=%u\n", info.xlated_prog_len / 8, info.jited_prog_len);
 auto *map = bpf_object__find_map_by_name(object, ".bss");
 if (!map || bpf_map__value_size(map) != sizeof(px3_compiled)) return 2;
 unsigned key = 0;
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0, &cpus);
 if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 2;
 int fd = open("/dev/px3-store-permissions", O_RDWR);
 if (fd < 0) return 2;
 for (unsigned variant = 0; variant < 6; variant++) {
  unsigned length = px3_length(variant);
  for (unsigned readonly = 0; readonly < 2; readonly++) {
   px3_compiled zero = {};
   if (bpf_map_update_elem(bpf_map__fd(map), &key, &zero, BPF_ANY)) return 2;
   px3_request native = {}; native.variant = variant; native.readonly = readonly;
   if (ioctl(fd, PX3_RUN, &native)) return 2;
   failures += native.cpu != 0 || native.timeout || !native.mapped || !native.same_pfn ||
               native.ro_writable || !native.rw_writable || !native.wp ||
               native.entry_depth || native.exit_depth;
   printf("PX3_STOREPERM_MAPPING variant=%u length=%u readonly=%u mapped=%u same_pfn=%u ro_writable=%u rw_writable=%u wp=%u cpu=%u timeout=%u entry_depth=%d exit_depth=%d\n",
          variant, length, readonly, native.mapped, native.same_pfn, native.ro_writable,
          native.rw_writable, native.wp, native.cpu, native.timeout, native.entry_depth, native.exit_depth);
   px3_compiled compiled = {};
   if (bpf_map_lookup_elem(bpf_map__fd(map), &key, &compiled)) return 2;
   for (unsigned kind = 0; kind < 2; kind++) {
    for (unsigned phase = 0; phase < PX3_PHASES; phase++) {
     for (unsigned offset = 0; offset < PX3_CASES; offset++) {
      const auto &n = native.cell[kind][phase][offset];
      const auto &c = compiled.cell[kind][phase][offset];
      int depth = phase * 2;
      long status = readonly ? -14 : 0;
      __u64 expected;
      memcpy(&expected, n.data + offset, sizeof(expected));
      failures += n.calls != PX3_CALLS || n.errors || n.status != status ||
          n.faults != (readonly ? n.calls : 0) || n.load_context_changed || n.entry_context_changed ||
          n.hard != (kind ? n.calls : 0) || n.irq_disabled != (kind ? n.calls : 0) ||
          n.before != depth || n.after != depth;
      failures += c.calls != PX3_CALLS || c.errors || c.depth_error || c.rcu_error ||
          c.status || c.value != expected || c.before != depth || c.after != depth;
      for (unsigned i = 0; i < PX3_BUFFER; i++) {
       unsigned char want = !readonly && i >= offset && i < offset + length ? 0x40+i-offset : PX3_FILL;
       failures += n.data[i] != want;
      }
      native_calls += n.calls; compiled_calls += c.calls; faults += n.faults;
      if (kind) timer_calls += n.calls;
      printf("PX3_STOREPERM_NATIVE variant=%u length=%u readonly=%u kind=%u phase=%u offset=%u calls=%llu faults=%llu status=%lld errors=%llu load_context_changed=%llu entry_context_changed=%llu hard=%llu irq_disabled=%llu before=%d after=%d data=%s\n",
             variant,length,readonly,kind,phase,offset,n.calls,n.faults,n.status,n.errors,
             n.load_context_changed,n.entry_context_changed,n.hard,n.irq_disabled,n.before,n.after,hex_data(n.data).c_str());
      printf("PX3_STOREPERM_COMPILED variant=%u length=%u readonly=%u kind=%u phase=%u offset=%u calls=%llu status=%lld value=%016llx errors=%llu depth_error=%llu rcu_error=%llu before=%d after=%d\n",
             variant,length,readonly,kind,phase,offset,c.calls,c.status,c.value,c.errors,c.depth_error,c.rcu_error,c.before,c.after);
     }
    }
   }
  }
 }
 info = {}; size = sizeof(info);
 if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
 failures += info.recursion_misses != 0;
 printf("PX3_STOREPERM_RECURSION misses=%llu\n",info.recursion_misses);
 printf("PX3_STOREPERM_DONE native_calls=%u compiled_calls=%u timer_calls=%u native_faults=%u failures=%u\n",
        native_calls, compiled_calls, timer_calls, faults, failures);
 bpf_link__destroy(link); bpf_object__close(object); close(fd);
 return failures ? 2 : 0;
}
