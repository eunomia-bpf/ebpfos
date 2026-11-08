// SPDX-License-Identifier: GPL-2.0-only
// The same observation protocol in separate original-Linux and BPF guests.
#include <atomic>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <cstdint>
#include <thread>
#include <vector>
#include <pthread.h>
#include <sched.h>
#ifdef NATIVE_ORACLE
extern "C" unsigned native_irq_work_claim(void *);
extern "C" unsigned native_ring_buffer_record_off(void *);
extern "C" unsigned native___acpi_release_global_lock(void *) __attribute__((weak));
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#endif
int main(int argc, char **argv) {
  if (argc != 4) return 2;
  bool claim = strcmp(argv[2], "irq_work_claim") == 0;
  bool release = strcmp(argv[2], "__acpi_release_global_lock") == 0;
  unsigned extent = std::strtoul(argv[3], nullptr, 10), key = 0;
  unsigned offset = release ? 0 : 8;
  if (extent < offset+4) return 3;
#ifndef NATIVE_ORACLE
  auto *object = bpf_object__open_file(argv[1], nullptr);
  if (!object || libbpf_get_error(object) || bpf_object__load(object)) return 4;
  bpf_map *map = nullptr, *candidate;
  bpf_object__for_each_map(candidate, object)
    if (strstr(bpf_map__name(candidate), ".bss")) {
      if (map) return 5;
      map = candidate;
    }
  auto *program = bpf_object__find_program_by_name(object, "__wk_load_test");
  if (!map || !program || bpf_map__value_size(map) != extent) return 6;
#endif
  std::vector<unsigned char> memory(extent), before(extent);
  std::atomic<unsigned> errors{0};
  auto invoke = [&]() -> unsigned {
#ifdef NATIVE_ORACLE
    if (release) {
      if (!native___acpi_release_global_lock) { ++errors; return 0; }
      return native___acpi_release_global_lock(memory.data());
    }
    return claim ? native_irq_work_claim(memory.data()) : native_ring_buffer_record_off(memory.data());
#else
    LIBBPF_OPTS(bpf_test_run_opts, options);
    if (bpf_prog_test_run_opts(bpf_program__fd(program), &options)) ++errors;
    return options.retval;
#endif
  };
  auto publish = [&]() {
#ifndef NATIVE_ORACLE
    if (bpf_map_update_elem(bpf_map__fd(map), &key, memory.data(), BPF_ANY)) ++errors;
#endif
  };
  auto observe = [&]() {
#ifndef NATIVE_ORACLE
    if (bpf_map_lookup_elem(bpf_map__fd(map), &key, memory.data())) ++errors;
#endif
  };
  auto record = [&](const char *kind, unsigned index, uint32_t input,
                    unsigned answer, unsigned cpus) {
    uint32_t word; std::memcpy(&word, memory.data()+offset, 4);
    unsigned outside = 0;
    for (unsigned j = 0; j < extent; ++j)
      if ((j < offset || j >= offset+4) && memory[j] != before[j]) ++outside;
    std::printf("%s,%u,%u,%u,%u,%u,%u,%u,", kind, index, input, answer,
                word, outside, cpus, errors.load());
    for (unsigned char byte : memory) std::printf("%02x", byte);
    std::putchar('\n');
  };
  std::puts("kind,case,initial,return_sum,word,outside,cpu_mask,errors,object_bytes");
  for (unsigned i = 0; i < 4096; ++i) {
    const uint32_t seeds[] = {0,1,2,3,0xffffffff,0x80000000,0x7fffffff,0x100000};
    uint32_t value = i < 8 ? seeds[i] : uint32_t(i*2654435761U);
    for (unsigned j = 0; j < extent; ++j) memory[j] = uint8_t(j*17+i*13);
    std::memcpy(memory.data()+offset, &value, 4); before = memory;
    publish(); unsigned answer = invoke(); observe(); record("sequential", i, value, answer, 0);
  }
  for (unsigned round = 0; round < 32; ++round) {
    uint32_t value = release ? round*2654435761U : (round*2654435761U)&~1U;
    for (unsigned j = 0; j < extent; ++j) memory[j] = uint8_t(j*17+round*13);
    std::memcpy(memory.data()+offset, &value, 4); before = memory; publish();
    std::atomic<unsigned> answers{0}, cpus{0};
    pthread_barrier_t barrier; pthread_barrier_init(&barrier, nullptr, 4);
    std::vector<std::thread> workers;
    for (unsigned worker = 0; worker < 4; ++worker) workers.emplace_back([&, worker] {
      cpu_set_t mask; CPU_ZERO(&mask); CPU_SET(worker, &mask);
      if (pthread_setaffinity_np(pthread_self(), sizeof(mask), &mask)) ++errors;
      cpus.fetch_or(1U<<sched_getcpu());
      pthread_barrier_wait(&barrier);
      for (unsigned j = 0; j < 64; ++j) answers.fetch_add(invoke());
    });
    for (auto &worker : workers) worker.join(); pthread_barrier_destroy(&barrier);
    observe(); record("concurrent", round, value, answers, cpus);
  }
  return errors ? 7 : 0;
}
