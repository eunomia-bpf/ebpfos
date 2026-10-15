// SPDX-License-Identifier: GPL-2.0-only
// Load-only controls for the L1 write-declaration transport. The two-insn
// program never accesses storage or runs; unused records test copying only.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <algorithm>
#include <cerrno>
#include <cstring>
#include <cstdio>
#include <cstdint>
#include <string>
#include <sys/syscall.h>
#include <vector>
#include <unistd.h>

int main(int argc, char **argv)
{
 if (argc != 2) return 2;
 std::string prefix = argv[1];
 FILE *csv = fopen((prefix + ".csv").c_str(), "w");
 if (!csv) return 3;
 fprintf(csv, "control,records,expected_errno,observed_errno,passed,executed\n");
 btf *types = btf__new_empty();
 if (libbpf_get_error(types)) return 4;
 int integer = btf__add_int(types, "int", 4, BTF_INT_SIGNED);
 int prototype = btf__add_func_proto(types, integer);
 int function = btf__add_func(types, "transport_control", BTF_FUNC_GLOBAL, prototype);
 if (integer < 0 || prototype < 0 || function < 0) return 5;
 __u32 bytes = 0;
 const void *data = btf__raw_data(types, &bytes);
 std::vector<char> log(1024 * 1024);
 LIBBPF_OPTS(bpf_btf_load_opts, btf_options,
     .log_buf = log.data(), .log_level = 1, .log_size = (__u32)log.size());
 int types_fd = bpf_btf_load(data, bytes, &btf_options);
 if (types_fd < 0) {
  fprintf(stderr, "BTF load: %s\n%s\n", strerror(errno), log.data());
  return 6;
 }
 bpf_insn code[] = {
  { .code = BPF_ALU64 | BPF_MOV | BPF_K, .dst_reg = BPF_REG_0, .imm = 0 },
  { .code = BPF_JMP | BPF_EXIT },
 };
 bpf_func_info info = { .insn_off = 0, .type_id = (__u32)function };
 std::vector<bpf_ebpfos_field_access> fields(842,
     bpf_ebpfos_field_access{ .btf_id = 1, .offset = 0, .size = 4, .func_info_idx = 0 });
 unsigned failures = 0;
 auto check = [&](const char *name, unsigned count, int expected,
                  const bpf_ebpfos_field_access *records, bool component = true) {
  std::fill(log.begin(), log.end(), 0);
  // Exercise the actual kernel copy/validation, independently of libbpf's
  // versioned load-options structure and its own userspace validation.
  union bpf_attr attributes = {};
  attributes.prog_type = BPF_PROG_TYPE_SYSCALL;
  attributes.prog_btf_fd = types_fd;
  attributes.prog_flags = BPF_F_SLEEPABLE | (component ? BPF_F_EBPFOS_COMPONENT : 0);
  attributes.insns = reinterpret_cast<uintptr_t>(code);
  attributes.insn_cnt = sizeof(code) / sizeof(code[0]);
  attributes.license = reinterpret_cast<uintptr_t>("GPL");
  attributes.func_info = reinterpret_cast<uintptr_t>(&info);
  attributes.func_info_cnt = 1;
  attributes.func_info_rec_size = sizeof(info);
  attributes.log_level = 1;
  attributes.log_size = log.size();
  attributes.log_buf = reinterpret_cast<uintptr_t>(log.data());
  attributes.ebpfos_field_accesses = reinterpret_cast<uintptr_t>(records);
  attributes.ebpfos_field_access_cnt = count;
  errno = 0;
  int fd = syscall(__NR_bpf, BPF_PROG_LOAD, &attributes, sizeof(attributes));
  int observed = fd < 0 ? errno : 0;
  if (fd >= 0) close(fd);
  bool passed = observed == expected;
  failures += !passed;
  fprintf(csv, "%s,%u,%d,%d,%u,0\n", name, count, expected, observed, passed);
  FILE *output = fopen((prefix + "." + name + ".verifier").c_str(), "w");
  if (!output) { ++failures; return; }
  fputs(log.data(), output); fclose(output);
 };
 check("no_records", 0, 0, nullptr);
 check("one_page", 256, 0, fields.data());
 check("page_plus_one", 257, 0, fields.data());
 check("complete_table_size", fields.size(), 0, fields.data());
 // Corrupt the last copied record so validation must cover the entire table.
 fields.back().btf_id = 0;
 check("invalid_last_type", fields.size(), EINVAL, fields.data());
 fields.back().btf_id = 1; fields.back().func_info_idx = 1;
 check("invalid_last_owner", fields.size(), EINVAL, fields.data());
 fields.back().func_info_idx = 0; fields.back().size = 0;
 check("zero_last_size", fields.size(), EINVAL, fields.data());
 fields.back().size = 9;
 check("wide_last_size", fields.size(), EINVAL, fields.data());
 fields.back().size = 4;
 check("missing_pointer", 1, EINVAL, nullptr);
 check("missing_count", 0, EINVAL, fields.data());
 check("inaccessible_table", fields.size(), EFAULT,
       reinterpret_cast<const bpf_ebpfos_field_access *>(uintptr_t(1)));
 check("ordinary_program", fields.size(), EPERM, fields.data(), false);
 fclose(csv); close(types_fd); btf__free(types);
 return failures ? 1 : 0;
}
