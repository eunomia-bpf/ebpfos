// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#ifdef RETURNING_CALLS
#define scalar outer
#define nested once
#define local output_parent
#define RETURNING_RECORD_WORDS 128
#else
#define RETURNING_RECORD_WORDS 32
#endif
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <fstream>
#endif
extern "C" uint64_t effects, capture;
extern "C" uint64_t scalar(uint64_t, uint64_t), nested(uint64_t, uint64_t), local(uint64_t, uint64_t);
extern "C" void escape(uint64_t *p) { *p += 1; }
#ifndef NATIVE
static int offset(const btf *types, const char *name) {
  int id = btf__find_by_name_kind(types, name, BTF_KIND_VAR);
  int section = btf__find_by_name_kind(types, ".bss", BTF_KIND_DATASEC);
  const btf_type *type = section > 0 ? btf__type_by_id(types, section) : nullptr;
  if (id < 0 || !type) return -1;
  auto *entries = btf_var_secinfos(type);
  for (unsigned i = 0; i < btf_vlen(type); ++i)
    if (entries[i].type == unsigned(id)) return entries[i].offset;
  return -1;
}
#endif
int main(int argc, char **argv) {
  if (argc != 2) return 2;
#ifndef NATIVE
  std::vector<char> log(2 << 20);
  bpf_object_open_opts open = {}; open.sz = sizeof(open);
  open.kernel_log_buf = log.data(); open.kernel_log_size = log.size(); open.kernel_log_level = 2;
  auto *object = bpf_object__open_file(argv[1], &open);
  int rc = libbpf_get_error(object); if (!rc) rc = bpf_object__load(object);
  std::ofstream("/output/verifier.log") << log.data();
  if (rc) { fprintf(stderr, "LOAD_FAILED %d\n", rc); return 3; }
  int fd = bpf_program__fd(bpf_object__next_program(object, nullptr)), mapfd = -1;
  unsigned bytes = 0; bpf_map *map;
  bpf_object__for_each_map(map, object) if (strstr(bpf_map__name(map), ".bss")) {
    mapfd = bpf_map__fd(map); bytes = bpf_map__value_size(map);
  }
  const btf *types = bpf_object__btf(object);
  int input = offset(types, "returning_input"), effectsAt = offset(types, "effects"), captureAt = offset(types, "capture");
  if (mapfd < 0 || input < 0 || effectsAt < 0 || captureAt < 0 ||
      unsigned(input + 24 + 8 * RETURNING_RECORD_WORDS) > bytes || unsigned(effectsAt + 8) > bytes || unsigned(captureAt + 8) > bytes) return 4;
  std::vector<unsigned char> image(bytes);
  unsigned key = 0, pending = 0, entries = 0;
  auto store = [&](unsigned at, uint64_t value) { memcpy(image.data() + at, &value, 8); };
  auto load = [&](unsigned at) { uint64_t value; memcpy(&value, image.data() + at, 8); return value; };
  auto run = [&]() {
    if (bpf_map_update_elem(mapfd, &key, image.data(), BPF_ANY)) return 3u;
    unsigned char packet[64] = {}; packet[12] = 8;
    bpf_test_run_opts test = {}; test.sz = sizeof(test); test.ctx_in = packet; test.ctx_size_in = sizeof(packet);
    int error = bpf_prog_test_run_opts(fd, &test);
    if (error) { fprintf(stderr, "TEST_RUN_FAILED %d\n", error); return 3u; }
    if (bpf_map_lookup_elem(mapfd, &key, image.data())) return 3u;
    ++entries; return test.retval;
  };
#else
  (void)argv;
#endif
  for (unsigned i = 0; i < 2048; ++i) {
    uint64_t n = i % 129, seed = uint64_t(i) * 0x9e3779b97f4a7c15ULL, which = i % 3;
    uint64_t result = 0, finalEffects = 0, finalCapture = 0;
#ifdef NATIVE
    effects = 7; capture = 11;
    result = which == 0 ? scalar(n, seed) : which == 1 ? nested(n, seed) : local(n, seed);
    finalEffects = effects; finalCapture = capture;
#else
    std::fill(image.begin(), image.end(), 0);
    store(effectsAt, 7); store(captureAt, 11);
    store(input, n); store(input + 8, seed); store(input + 16, which);
    unsigned status = 0, calls = 0;
    while (!status && ++calls < 1024) { status = run(); pending += !status; }
    if (status != 1) return 5;
    result = load(input + 32); finalEffects = load(effectsAt); finalCapture = load(captureAt);
    auto saved = image;
    if (run() != 1 || image != saved) return 6;
    store(input + 24, 9999); saved = image;
    if (run() != 2 || image != saved) return 7;
#endif
    printf("RESULT,%u,%llu,%llu,%llu\n", i, (unsigned long long)result,
        (unsigned long long)finalEffects, (unsigned long long)finalCapture);
  }
#ifdef RETURNING_CALLS
  uint64_t repaired, repairedEffects, repairedCapture;
#ifdef NATIVE
  effects = 7; capture = 11;
  repaired = nested(11, 19); repairedEffects = effects; repairedCapture = capture;
#else
  std::fill(image.begin(), image.end(), 0);
  store(effectsAt, 7); store(captureAt, 11);
  store(input, 11); store(input + 8, 19); store(input + 16, 3);
  store(input + 32, 0xdeadbeef);
  if (run() != 0 || load(input + 24) != RETURNING_PARENT_PHASE) return 8;
  unsigned child = input + 24 + RETURNING_CHILD_OFFSET;
  uint64_t good = load(child); store(child, 999999);
  auto before = image;
  uint64_t beforeEffects = load(effectsAt), beforeCapture = load(captureAt);
  if (run() != 2 || load(input + 24) != RETURNING_PARENT_PHASE || load(input + 32) != 0xdeadbeef ||
      load(effectsAt) != beforeEffects || load(captureAt) != beforeCapture ||
      memcmp(image.data() + child, before.data() + child, RETURNING_CHILD_BYTES)) return 9;
  before = image;
  for (unsigned i = 1; i < 128; ++i) if (run() != 2 || image != before) return 10;
  store(child, good); unsigned status = 0, calls = 0;
  while (!status && ++calls < 1024) { status = run(); pending += !status; }
  if (status != 1) return 11;
  repaired = load(input + 32); repairedEffects = load(effectsAt); repairedCapture = load(captureAt);
  printf("FAILED_RESUMES,128,source_effects,0,false_completions,0\n");
#endif
  printf("RESULT,2048,%llu,%llu,%llu\n", (unsigned long long)repaired,
      (unsigned long long)repairedEffects, (unsigned long long)repairedCapture);
#endif
#ifndef NATIVE
  printf("COMPLETED,%u,pending,%u,entries,%u,errors,0\n",
#ifdef RETURNING_CALLS
      2049u,
#else
      2048u,
#endif
      pending, entries);
  bpf_object__close(object);
#endif
  return 0;
}
