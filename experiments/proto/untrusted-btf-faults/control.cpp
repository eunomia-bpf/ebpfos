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

static const char *names[] = {"typed", "helper", "scalar", "store"};
static bpf_object *objects[2];
static bpf_link *links[2];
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
 for (unsigned i = 0; i < 4; i++) {
  log[0] = 0;
  bpf_object_open_opts opts = {};
  opts.sz = sizeof(opts); opts.kernel_log_buf = log;
  opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
  std::string path = std::string("/") + names[i];
  auto *object = bpf_object__open_file((path + ".o").c_str(), &opts);
  if (libbpf_get_error(object)) return 2;
  int err = bpf_object__load(object);
  std::ofstream(path + ".log") << log;
  printf("PX3_BTF_ADMIT name=%s error=%d expected=%u\n", names[i], err, i < 2);
  if ((err == 0) != (i < 2)) return 2;
  if (i >= 2) { bpf_object__close(object); continue; }
  objects[i] = object;
  auto *program = bpf_object__next_program(object, nullptr);
  links[i] = bpf_program__attach_raw_tracepoint(program, "px3_btf_fault_tp");
  if (libbpf_get_error(links[i])) return 2;
  bpf_prog_info info = {};
  __u32 size = sizeof(info);
  if (bpf_prog_get_info_by_fd(bpf_program__fd(program), &info, &size)) return 2;
  if (!save_machine(bpf_program__fd(program), path, info)) return 2;
  printf("PX3_BTF_PROGRAM name=%s insns=%u jit_bytes=%u\n", names[i],
         info.xlated_prog_len / 8, info.jited_prog_len);
 }
 int fd = open("/dev/px3-btf-fault", O_RDWR);
 px3_request native = {};
 if (fd < 0 || ioctl(fd, PX3_RUN, &native)) return 2;
 unsigned failures = native.failures + !native.mapped + !native.guard_unmapped;
 printf("PX3_BTF_MAPPING mapped=%u guard_unmapped=%u native_failures=%u\n",
        native.mapped, native.guard_unmapped, native.failures);
 for (unsigned i = 0; i < PX3_CASES; i++)
  printf("PX3_BTF_NATIVE index=%u value=%llx status=%u\n", i,
         native.answer[i].value, native.answer[i].status);
 for (unsigned v = 0; v < 2; v++) {
  auto *map = bpf_object__find_map_by_name(objects[v], ".bss");
  if (!map || bpf_map__value_size(map) != sizeof(px3_compiled)) return 2;
  unsigned key = 0;
  px3_compiled compiled = {};
  if (bpf_map_lookup_elem(bpf_map__fd(map), &key, &compiled)) return 2;
  for (unsigned i = 0; i < PX3_CASES; i++) {
   const auto &c = compiled.cell[i];
   failures += c.calls != PX3_CALLS || c.errors ||
       c.value != (native.answer[i].status ? 0 : native.answer[i].value) ||
       c.status != (v == 1 && native.answer[i].status ? -14 : 0);
   printf("PX3_BTF_COMPILED name=%s index=%u calls=%llu value=%llx status=%lld errors=%llu\n",
          names[v], i, c.calls, c.value, c.status, c.errors);
  }
 }
 printf("PX3_BTF_DONE calls=%u failures=%u\n", 2 * PX3_CASES * PX3_CALLS, failures);
 close(fd);
 for (unsigned i = 0; i < 2; i++) {
  bpf_link__destroy(links[i]); bpf_object__close(objects[i]);
 }
 return failures ? 2 : 0;
}
