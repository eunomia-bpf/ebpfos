// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

struct state { uint64_t target; uint32_t argument, pad; uint64_t result; };
static char verifier_log[4 * 1024 * 1024];
static uint64_t native_address(const char *symbol) {
  FILE *file = fopen("/proc/kallsyms", "r");
  char name[256], type;
  unsigned long long address;
  if (!file) return 0;
  while (fscanf(file, "%llx %c %255s", &address, &type, name) == 3)
    if (!strcmp(name, symbol)) { fclose(file); return address; }
  fclose(file); return 0;
}
static int initialize_private_map(struct bpf_map *map, const struct state *state) {
  unsigned size = bpf_map__value_size(map), flags = bpf_map__map_flags(map) & ~BPF_F_MMAPABLE;
  LIBBPF_OPTS(bpf_map_create_opts, options, .map_flags = flags);
  int key = 0, writable, readonly, error;
  struct bpf_map_info info = {};
  unsigned info_size = sizeof(info);
  size_t initial_size = 0;
  const void *initial = bpf_map__initial_value(map, &initial_size);
  void *value = calloc(1, size);
  if (!value) return -1;
  if (initial) memcpy(value, initial, initial_size < size ? initial_size : size);
  if (strstr(bpf_map__name(map), ".data")) memcpy(value, state, sizeof(*state));
  bpf_map__set_map_flags(map, flags);
  writable = bpf_map_create(bpf_map__type(map), bpf_map__name(map), bpf_map__key_size(map),
      size, bpf_map__max_entries(map), &options);
  if (writable < 0) { free(value); return writable; }
  error = bpf_map_update_elem(writable, &key, value, BPF_ANY);
  free(value);
  if (!error) error = bpf_obj_get_info_by_fd(writable, &info, &info_size);
  readonly = error ? -1 : bpf_map_get_fd_by_id_opts(info.id,
      &(struct bpf_get_fd_by_id_opts){.sz = sizeof(struct bpf_get_fd_by_id_opts), .open_flags = BPF_F_RDONLY});
  close(writable);
  if (error || readonly < 0) return -1;
  error = bpf_map__reuse_fd(map, readonly);
  close(readonly);
  return error;
}
int main(void) {
  uint64_t native = native_address("bpf_ebpfos_effect_tsc");
#ifdef I_STATIC_KEY
  uint64_t key_address = native_address("__SCK__pv_steal_clock");
  printf("INDIRECT_STATIC_KEY_ADDRESS %llx\n", (unsigned long long)key_address);
  if (!key_address) return 1;
#ifdef I_STATIC_KERNEL_TARGET
  uint64_t compiled_address = native_address("native_steal_clock");
  printf("INDIRECT_COMPILED_KERNEL_TARGET_ADDRESS %llx\n", (unsigned long long)compiled_address);
  if (!compiled_address) return 1;
#endif
#endif
  const uint64_t targets[] = {0x1000, 0x2000, native, 0, 0xdeadbeef
#ifdef I_STATIC_KEY
    , 0
#endif
#ifdef I_STATIC_KERNEL_TARGET
    , compiled_address
#endif
#ifdef I_STATIC_SELECTED_QUERY
    , 1, UINT64_MAX
#endif
  };
  if (!native) return 1;
  for (unsigned i = 0; i < sizeof(targets) / sizeof(targets[0]); ++i) {
    LIBBPF_OPTS(bpf_object_open_opts, open, .object_name = "i_fixture");
    struct bpf_object *object = bpf_object__open_file("/opt/fixture.o", &open);
    struct bpf_program *program;
    struct bpf_map *map, *data_map = NULL, *counter_map = NULL;
    struct state state = {.target = targets[i], .argument = 7};
#ifdef I_STATIC_KEY
    if (i == 5) state.argument = ~0U;
#endif
#ifdef I_STATIC_SELECTED_QUERY
    if (i >= 6) state.argument = ~0U;
#endif
    struct bpf_test_run_opts test = {.sz = sizeof(test)};
    uint64_t calls = 0;
    int data = -1, counter = -1, key = 0, error;
    if (libbpf_get_error(object)) return 1;
    bpf_object__for_each_map(map, object) {
      const char *name = bpf_map__name(map);
      if (strstr(name, ".data")) data_map = map;
      if (!strcmp(name, "i_native_calls")) counter_map = map;
      if (initialize_private_map(map, &state)) return 1;
    }
    bpf_object__for_each_program(program, object) {
      bpf_program__set_type(program, BPF_PROG_TYPE_SYSCALL);
      bpf_program__set_flags(program, BPF_F_SLEEPABLE | (1U << 10));
      bpf_program__set_log_buf(program, verifier_log, sizeof(verifier_log));
      bpf_program__set_log_level(program, 1);
    }
    error = bpf_object__load(object);
    printf("INDIRECT_BTF fd=%d\n", bpf_object__btf_fd(object));
    printf("INDIRECT_LOAD case=%u status=%d\nVERIFIER_LOG_BEGIN\n%s\nVERIFIER_LOG_END\n",
        i, error, verifier_log);
    if (error) return 1;
    program = bpf_object__next_program(object, NULL);
    data = data_map ? bpf_map__fd(data_map) : -1;
    counter = counter_map ? bpf_map__fd(counter_map) : -1;
    if (data < 0 || counter < 0 || !program) return 1;
    error = bpf_prog_test_run_opts(bpf_program__fd(program), &test);
    printf("INDIRECT_TEST_RUN case=%u error=%d\n", i, error);
    if (error || bpf_map_lookup_elem(data, &key, &state) ||
        bpf_map_lookup_elem(counter, &key, &calls)) return 1;
    printf("INDIRECT_RUN case=%u retval=%d result=%llu native_calls=%llu\n",
        i, (int32_t)test.retval, (unsigned long long)state.result,
        (unsigned long long)calls);
    if (i < 3 && test.retval) return 1;
    if (i == 0 && (state.result != 24 || calls)) return 1;
    if (i == 1 && (state.result != 21 || calls)) return 1;
    if (i == 2 && (!state.result || calls != 1)) return 1;
    int compiled_success = 0, query_success = 0;
#ifdef I_STATIC_KERNEL_TARGET
    compiled_success = i == 6;
#endif
#ifdef I_STATIC_QUERY_ONLY
    query_success = i == 5;
#ifdef I_STATIC_SELECTED_QUERY
    query_success |= i == 6;
#endif
    if (query_success)
      printf("INDIRECT_STATIC_QUERY_CURRENT address=%llx native_default=%llx kvm=%llx\n",
          (unsigned long long)state.result,
          (unsigned long long)native_address("native_steal_clock"),
          (unsigned long long)native_address("kvm_steal_clock"));
#endif
    if (compiled_success && (test.retval || state.result || calls)) return 1;
    if (query_success && (test.retval || !state.result || calls)) return 1;
#ifdef I_STATIC_QUERY_ONLY
    // This KVM fixture installs kvm_steal_clock at boot. Checking the updated
    // target catches a copied boot initializer masquerading as a live query.
    if (i == 5 && state.result != native_address("kvm_steal_clock")) return 1;
#ifdef I_STATIC_SELECTED_QUERY
    if (i == 6 && state.result != native_address("native_apic_mem_eoi") &&
        state.result != native_address("native_apic_msr_eoi")) return 1;
    if (i == 6) printf("INDIRECT_SELECTED_QUERY_CURRENT key=apic_call_native_eoi address=%llx\n",
        (unsigned long long)state.result);
#endif
#endif
    if (i >= 3 && !compiled_success && !query_success &&
        ((int32_t)test.retval != -14 || state.result || calls)) return 1;
    bpf_object__close(object);
  }
  puts("INDIRECT_FIXTURE_PASS compiled_targets=2 native_calls=1 faults=2");
#ifdef I_STATIC_KEY
#ifdef I_STATIC_QUERY_ONLY
  puts("INDIRECT_STATIC_QUERY_PASS real_kernel_key=pv_steal_clock current_pointer_read=1");
#else
  puts("INDIRECT_STATIC_KEY_PASS real_kernel_key=pv_steal_clock unmatched_current_target_fault=1");
#endif
#endif
#ifdef I_STATIC_KERNEL_TARGET
  puts("INDIRECT_COMPILED_KERNEL_TARGET_PASS target=native_steal_clock result=0 native_calls=0");
#endif
#ifdef I_STATIC_SELECTED_QUERY
  puts("INDIRECT_SELECTED_QUERY_PASS keys=2 unreadable_key_fault=1");
#endif
  return 0;
}
