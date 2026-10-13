// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <cstdarg>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <fstream>
#else
struct State;
#ifdef NESTED
extern "C" uint64_t nested_wide(volatile State *, uint64_t);
extern "C" uint64_t nested_large(volatile State *);
#else
extern "C" uint64_t bounded_poll(volatile State *);
extern "C" uint64_t bounded_chunks(volatile State *, unsigned);
#endif
#endif
struct State { uint64_t stop, reads, delays, prefix, sum, left, right; };
struct Input { State s; uint64_t n, mode, result; };
#ifndef NATIVE
static const char *diagnostic_btf;
#endif
int main(int argc, char **argv) {
    if (argc != 2) return 2;
#ifndef NATIVE
    libbpf_set_print([](libbpf_print_level, const char *format, va_list arguments) {
        if (diagnostic_btf && strstr(format, "BTF loading error"))
            std::ofstream("/output/btf.log") << diagnostic_btf;
        return vfprintf(stderr, format, arguments);
    });
    std::vector<char> log(8 << 20);
    diagnostic_btf=log.data();
    bpf_object_open_opts options={}; options.sz=sizeof(options); options.kernel_log_buf=log.data();
    options.kernel_log_size=log.size(); options.kernel_log_level=2;
    auto *object=bpf_object__open_file(argv[1], &options); int error=libbpf_get_error(object);
    if (!error) error=bpf_object__load(object);
    std::ofstream("/output/verifier.log") << log.data();
    if (error) { printf("LOAD_FAILED %d\n", error); return 3; }
    int fd=bpf_program__fd(bpf_object__next_program(object, nullptr)), mapfd=-1, offset=-1;
    unsigned bytes=0; bpf_map *map;
    bpf_object__for_each_map(map, object) if (strstr(bpf_map__name(map), ".bss")) {
        mapfd=bpf_map__fd(map); bytes=bpf_map__value_size(map);
    }
    const btf *types=bpf_object__btf(object);
    int var=btf__find_by_name_kind(types, "bounded_input", BTF_KIND_VAR);
    int section=btf__find_by_name_kind(types, ".bss", BTF_KIND_DATASEC);
    if (var>=0 && section>=0) { auto *type=btf__type_by_id(types, section); auto *items=btf_var_secinfos(type);
        for (unsigned i=0; i<btf_vlen(type); ++i) if (items[i].type==unsigned(var)) offset=items[i].offset; }
    if (mapfd<0 || offset<0 || unsigned(offset+sizeof(Input))>bytes) return 4;
    std::vector<unsigned char> image(bytes); unsigned key=0;
#else
    (void)argv;
#endif
#ifdef NESTED
    const uint64_t stops[]={0,1,63,8193};
    const uint64_t counts[]={0,1,8191,8192,8193,8388607,8388608,8388609,
                             8388610,1ULL<<46,(1ULL<<58)-1,~0ULL};
    constexpr unsigned cases=148;
#else
    constexpr unsigned cases=560;
    const uint64_t stops[]={0,1,2,63,64,8191,8192,8193,9998,9999,10000,10001,65536,~0ULL};
    const unsigned counts[]={0,1,999,1000,1001,8192,8193000,9999999,17000000,32000000};
#endif
    for (unsigned i=0; i<cases; ++i) {
#ifdef NESTED
        Input input={}; input.s.stop=stops[(i/4)%4]; input.n=counts[i/12%12]; input.mode=i%4;
        if (i>=144) { input.s.stop=8388609; input.n=i<146 ? 8388608 : ~0ULL; input.mode=i%2; }
#else
        Input input={}; input.s.stop=stops[(i/4)%14]; input.n=counts[i/56]; input.mode=i%4;
#endif
        input.s.sum=i*0x9e3779b97f4a7c15ULL; input.s.prefix=i*17;
        input.s.left=0x123456789abcdef0ULL; input.s.right=0xfedcba9876543210ULL;
        Input expected=input;
        if (input.mode&2) expected.result=7;
        else {
#ifdef NESTED
            uint64_t limit=input.mode&1 ? 8388610 : input.n;
            uint64_t visits=input.s.stop<limit ? input.s.stop : limit;
            ++expected.s.prefix; expected.s.reads+=visits+1; expected.s.delays+=visits;
            for (uint64_t j=1; j<=visits; ++j) expected.s.sum+=(j*37)^input.s.stop;
            expected.result=visits;
#else
        if (input.mode&1) {
            uint64_t visits=(input.n+999)/1000;
            ++expected.s.prefix; expected.s.reads+=visits; expected.s.delays+=visits;
            expected.s.sum+=input.n; expected.result=expected.s.sum;
        } else {
            uint64_t visits=input.s.stop<10000 ? input.s.stop : 10000;
            ++expected.s.prefix; expected.s.reads+=visits+1; expected.s.delays+=visits;
            for (uint64_t j=1; j<=visits; ++j) expected.s.sum+=(j*37)^input.s.stop;
            expected.result=visits==10000 ? ~0ULL : visits;
        }
#endif
        }
#ifdef NATIVE
        auto *s=input.mode&2 ? nullptr : &input.s;
#ifdef NESTED
        input.result=input.mode&1 ? nested_large(s) : nested_wide(s, input.n);
#else
        input.result=input.mode&1 ? bounded_chunks(s, input.n) : bounded_poll(s);
#endif
#else
        memcpy(image.data()+offset, &input, sizeof(input));
        if (bpf_map_update_elem(mapfd, &key, image.data(), BPF_ANY)) return 5;
        unsigned char context[64]={}; bpf_test_run_opts test={}; test.sz=sizeof(test);
        test.ctx_in=context; test.ctx_size_in=sizeof(context);
        if (bpf_prog_test_run_opts(fd, &test) || test.retval || bpf_map_lookup_elem(mapfd, &key, image.data())) return 6;
        memcpy(&input, image.data()+offset, sizeof(input));
#endif
        if (memcmp(&input, &expected, sizeof(input))) { printf("MISMATCH,%u\n", i); return 7; }
        printf("RESULT,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n", i,
            (unsigned long long)input.mode, (unsigned long long)input.n,
            (unsigned long long)input.s.stop, (unsigned long long)input.result,
            (unsigned long long)input.s.reads, (unsigned long long)input.s.delays,
            (unsigned long long)input.s.prefix, (unsigned long long)input.s.sum);
    }
    printf("COMPLETED,%u,errors,0\n", cases);
#ifndef NATIVE
    bpf_object__close(object);
#endif
    return 0;
}
