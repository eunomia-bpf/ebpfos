// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
/* Reuse the existing diagnostic device and public context/u32 entry. */
#define main original_direct_slot_main
#include "direct-slot-runner.c"
#undef main
struct published_state {
        uint64_t starts, completed, iterations, value;
        uint32_t cpu, cpu_errors;
};
int main(void)
{
        setbuf(stdout, NULL);
        require(sysconf(_SC_NPROCESSORS_CONF) == 4, "four CPUs");
        ctl = open("/dev/ebpfos", O_RDWR);
        int device = open("/dev/p-direct-step", O_RDWR);
        require(ctl >= 0 && device >= 0, "devices");
        reject_original();
        struct provider provider = load("/parent.o");
        publish(&provider, P_STEP_OBJECT);
        struct bpf_map *map = bpf_object__find_map_by_name(provider.object, ".bss");
        require(map && bpf_map__value_size(map) == sizeof(struct published_state), "fixture state");
        int stats = bpf_enable_stats(BPF_STATS_RUN_TIME);
        require(stats >= 0, "statistics");
        const uint64_t edges[] = {1, 63, 64, 65, 128, 129, 257, 1024};
        uint64_t seed = 7, calls = 0, iterations = 0;
        for (unsigned cpu = 0; cpu < 4; ++cpu) {
                cpu_set_t mask;
                CPU_ZERO(&mask); CPU_SET(cpu, &mask);
                require(!sched_setaffinity(0, sizeof(mask), &mask), "affinity");
                /* Serialize fixture globals; L1 still pins each whole call. */
                for (unsigned i = 0; i < 70; ++i) {
                        seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
                        struct p_step_call call = {.iterations = edges[i % 8], .seed = seed};
                        require(!ioctl(device, P_STEP_CALL, &call), "published call");
                        require(!call.error && !call.result, "discarded typed result");
                        ++calls; iterations += call.iterations;
                        struct published_state state;
                        unsigned key = 0;
                        require(!bpf_map_lookup_elem(bpf_map__fd(map), &key, &state), "fixture memory");
                        require(state.starts == calls && state.completed == calls &&
                                state.iterations == iterations && state.cpu == cpu && !state.cpu_errors &&
                                state.value == seed + call.iterations * (call.iterations + 1) / 2,
                                "once-only effects and same-CPU memory");
                }
        }
        binding_counts(&provider, calls);
        struct bpf_prog_info info = {};
        uint32_t size = sizeof(info);
        require(!bpf_obj_get_info_by_fd(provider.prog, &info, &size) && info.run_cnt == calls,
                "one statistic per logical call");
        close(stats);
        printf("P_PUBLISHED_STEP_PASS calls=%llu iterations=%llu cpus=4 starts=once completions=once leases=once stats=once\n",
               (unsigned long long)calls, (unsigned long long)iterations);
        return 0;
}
