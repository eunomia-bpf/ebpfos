// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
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
 static const char *variants[] = {"u8", "s8", "u16", "s16", "u32", "s32", "u64", "s64"};
 static char log[8 << 20];
 unsigned failures = 0, calls = 0;
 int fd = open("/dev/px3-narrow-fault", O_RDWR);
 if (fd < 0) return 2;
 for (unsigned variant = 0; variant < 8; variant++) {
  bpf_object *objects[2] = {};
  bpf_link *links[2] = {};
  for (unsigned target = 0; target < 2; target++) {
   std::string name = std::string(variants[variant]) + (target ? "-v4" : "-v3");
   std::string path = "/" + name;
   log[0] = 0;
   bpf_object_open_opts opts = {};
   opts.sz = sizeof(opts); opts.kernel_log_buf = log;
   opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
   auto *object = bpf_object__open_file((path + ".o").c_str(), &opts);
   if (libbpf_get_error(object)) return 2;
   int err = bpf_object__load(object);
   std::ofstream(path + ".log") << log;
   printf("PX3_NARROW_ADMIT name=%s variant=%u error=%d\n", name.c_str(), variant, err);
   if (err) return 2;
   objects[target] = object;
   auto *program = bpf_object__next_program(object, nullptr);
   links[target] = bpf_program__attach_raw_tracepoint(program, "px3_narrow_fault_tp");
   if (libbpf_get_error(links[target])) return 2;
   bpf_prog_info info = {};
   __u32 size = sizeof(info);
   if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
   if (!save_machine(bpf_program__fd(program), path, info)) return 2;
   printf("PX3_NARROW_PROGRAM name=%s variant=%u insns=%u jit_bytes=%u\n", name.c_str(),
          variant, info.xlated_prog_len / 8, info.jited_prog_len);
  }
  px3_request native = {};
  native.variant = variant;
  if (ioctl(fd, PX3_RUN, &native)) return 2;
  failures += native.failures + !native.mapped + !native.guard_unmapped;
  printf("PX3_NARROW_MAPPING variant=%u mapped=%u guard_unmapped=%u native_failures=%u\n",
         variant, native.mapped, native.guard_unmapped, native.failures);
  for (unsigned i = 0; i < PX3_CASES; i++)
   printf("PX3_NARROW_NATIVE variant=%u index=%u value=%llx status=%u\n", variant, i,
          native.answer[i].value, native.answer[i].status);
  for (unsigned target = 0; target < 2; target++) {
   std::string name = std::string(variants[variant]) + (target ? "-v4" : "-v3");
   auto *map = bpf_object__find_map_by_name(objects[target], ".bss");
   if (!map || bpf_map__value_size(map) != sizeof(px3_compiled)) return 2;
   unsigned key = 0;
   px3_compiled compiled = {};
   if (bpf_map_lookup_elem(bpf_map__fd(map), &key, &compiled)) return 2;
   for (unsigned i = 0; i < PX3_CASES; i++) {
    const auto &c = compiled.cell[i];
    failures += c.calls != PX3_CALLS || c.errors ||
        c.value != (native.answer[i].status ? 0 : native.answer[i].value);
    calls += c.calls;
    printf("PX3_NARROW_COMPILED name=%s variant=%u index=%u calls=%llu value=%llx errors=%llu\n",
           name.c_str(), variant, i, c.calls, c.value, c.errors);
   }
   bpf_link__destroy(links[target]); bpf_object__close(objects[target]);
  }
 }
 printf("PX3_NARROW_DONE calls=%u failures=%u\n", calls, failures);
 close(fd);
 return failures ? 2 : 0;
}
