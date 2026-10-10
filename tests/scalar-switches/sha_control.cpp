// SPDX-License-Identifier: GPL-2.0-only
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cerrno>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <fstream>
#include <vector>
#else
extern "C" int sha_control(void *);
#endif
struct alignas(8) Packet { uint32_t state[8]; unsigned char input[128]; uint32_t output[8]; };
int main(int argc, char **argv) {
#ifndef NATIVE
  if (argc != 2 && argc != 3) return 2;
  bool loadOnly = argc == 3;
  std::vector<char> log(8 << 20);
  LIBBPF_OPTS(bpf_object_open_opts, open, .kernel_log_buf=log.data(),
      .kernel_log_size=log.size(), .kernel_log_level=
          loadOnly && !strcmp(argv[2], "verbose") ? 5u : 4u);
  auto *object = bpf_object__open_file(argv[1], &open);
  if (libbpf_get_error(object)) return 3;
  auto *types=bpf_object__btf(object);
  // WK preserves source identity under an encoded debug/BTF name.
  int root=types ? btf__find_by_name_kind(types,"__wk_btf_7368613235365f626c6f636b735f67656e65726963",BTF_KIND_FUNC) : -1;
  if (root < 0) { puts("SHA_BTF_MISSING"); return 3; }
  printf("SHA_BTF root_linkage=%u\n", btf_vlen(btf__type_by_id(types,root)));
  int rc = bpf_object__load(object);
  std::ofstream(std::string(argv[1])+".verifier.log") << log.data();
  printf("SHA_LOAD rc=%d errno=%d\n", rc, rc ? errno : 0);
  if (rc) return 4;
  if (loadOnly) { bpf_object__close(object); return 0; }
  auto *program = bpf_object__find_program_by_name(object, "sha_control");
  if (!program) return 5;
#endif
  for (unsigned n=0; n<128; ++n) {
    Packet packet{};
    uint32_t x=0x9e3779b9u ^ n;
    for (auto &word:packet.state) { x=x*1664525u+1013904223u; word=x; }
    for (auto &byte:packet.input) { x=x*1664525u+1013904223u; byte=x>>24; }
    if (n==0) memset(packet.input, 0, sizeof(packet.input));
    if (n==1) memset(packet.input, 255, sizeof(packet.input));
    auto before=packet;
#ifdef NATIVE
    if (sha_control(&packet)) return 6;
#else
    LIBBPF_OPTS(bpf_test_run_opts, run, .ctx_in=&packet, .ctx_size_in=sizeof(packet));
    rc=bpf_prog_test_run_opts(bpf_program__fd(program), &run);
    if (rc || run.retval) { printf("SHA_RUN_ERROR case=%u rc=%d errno=%d retval=%u\n",n,rc,errno,run.retval); return 6; }
#endif
    if (memcmp(&packet,&before,160)) return 7;
    printf("SHA case=%u output=",n);
    for (unsigned char byte:reinterpret_cast<unsigned char(&)[32]>(packet.output)) printf("%02x",byte);
    puts("");
  }
#ifndef NATIVE
  bpf_object__close(object);
#endif
  return 0;
}
