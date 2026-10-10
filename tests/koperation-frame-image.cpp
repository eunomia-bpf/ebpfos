// SPDX-License-Identifier: GPL-2.0-only
// Matching-image diagnostic. Frame addresses remain scalar observations.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <string>
#include <vector>
#include <unistd.h>

static bpf_insn insn(unsigned code, unsigned dst = 0, unsigned src = 0,
                     short off = 0, int imm = 0) {
  bpf_insn result = {};
  result.code = code; result.dst_reg = dst; result.src_reg = src;
  result.off = off; result.imm = imm; return result;
}

static int check(const char *operation, int id, bool dereference) {
  const std::string name = std::string(operation) + (dereference ? "-dereference" : "-scalar");
  std::vector<bpf_insn> code = {
    insn(BPF_ALU64 | BPF_MOV | BPF_K, id & 15, BPF_PSEUDO_KOP_SIDECAR,
         (id >> 4) & 65535, id >> 20),
    insn(BPF_JMP | BPF_CALL, 0, BPF_PSEUDO_KOP_CALL, 0, id),
  };
  if (dereference)
    code.push_back(insn(BPF_LDX | BPF_DW | BPF_MEM, 0, 0));
  else {
    // Observe only nonzero-ness; this is not a source-PC equality test.
    code.push_back(insn(BPF_JMP | BPF_JEQ | BPF_K, 0, 0, 1, 0));
    code.push_back(insn(BPF_ALU64 | BPF_MOV | BPF_K, 0, 0, 0, 1));
  }
  code.push_back(insn(BPF_JMP | BPF_EXIT));
  std::vector<char> log(1 << 20);
  LIBBPF_OPTS(bpf_prog_load_opts, opts, .prog_flags = BPF_F_SLEEPABLE,
    .log_level = 2, .log_size = static_cast<__u32>(log.size()), .log_buf = log.data());
  int fd = bpf_prog_load(BPF_PROG_TYPE_SYSCALL, "frame_image", "GPL",
                         code.data(), code.size(), &opts);
  std::ofstream(name + ".log") << log.data();
  std::printf("FRAME_LOAD operation=%s dereference=%d admitted=%d errno=%d\n",
              operation, dereference, fd >= 0, fd < 0 ? errno : 0);
  if (dereference) {
    if (fd >= 0) close(fd);
    return fd >= 0 || std::string(log.data()).find("invalid mem access 'scalar'") == std::string::npos;
  }
  if (fd < 0) return 1;
  bpf_prog_info info = {};
  unsigned size = sizeof(info);
  if (bpf_obj_get_info_by_fd(fd, &info, &size) || !info.jited_prog_len) {
    close(fd); return 1;
  }
  std::vector<unsigned char> jit(info.jited_prog_len);
  info = {}; info.jited_prog_len = jit.size(); info.jited_prog_insns = (__u64)jit.data();
  if (bpf_obj_get_info_by_fd(fd, &info, &size)) { close(fd); return 1; }
  std::ofstream bytes(name + "-jit.log");
  for (unsigned byte : jit) bytes << std::hex << std::setw(2) << std::setfill('0') << byte;
  bytes << '\n';
  std::vector<unsigned char> expected = std::string(operation) == "return_address0" ?
    std::vector<unsigned char>{0x48, 0x8b, 0x45, 0x08} :
    std::vector<unsigned char>{0x48, 0x89, 0xe8};
  bool emitted = std::search(jit.begin(), jit.end(), expected.begin(), expected.end()) != jit.end();
  LIBBPF_OPTS(bpf_test_run_opts, run);
  int rc = bpf_prog_test_run_opts(fd, &run);
  std::printf("FRAME_RUN operation=%s rc=%d nonzero=%u single_mov_found=%d jit_bytes=%zu\n",
              operation, rc, run.retval, emitted, jit.size());
  close(fd);
  return rc || run.retval != 1 || !emitted;
}

int main() {
  btf *types = btf__load_vmlinux_btf();
  if (libbpf_get_error(types)) return 2;
  int errors = 0;
  for (const char *operation : {"return_address0", "frame_address0"}) {
    std::string name = std::string("bpf_ebpfos_kop_") + operation;
    int id = btf__find_by_name_kind(types, name.c_str(), BTF_KIND_FUNC);
    std::printf("FRAME_DESCRIPTOR operation=%s id=%d\n", operation, id);
    if (id < 1) { errors++; continue; }
    errors += check(operation, id, false) + check(operation, id, true);
  }
  btf__free(types);
  std::printf("FRAME_DONE errors=%d source_body_execution=0 differential_pairs=0\n", errors);
  return errors != 0;
}
