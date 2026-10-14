// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic only: submit the unchanged candidate in its actual entry context.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <vector>
int main(){
 auto *object=bpf_object__open_file("/zone.o",nullptr);if(libbpf_get_error(object))return 3;
 auto *program=bpf_object__find_program_by_name(object,"rt_zone");if(!program)return 3;
 bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT);bpf_program__set_expected_attach_type(program,BPF_TRACE_REPLACE);
 if(bpf_program__set_attach_target(program,0,"__zone_watermark_ok"))return 3;
 std::vector<char> log(32<<20);bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);
 int r=bpf_object__load(object);std::ofstream("/output/zone-verifier.log")<<log.data();
 std::ofstream("/output/zone-load.csv")<<"entry,result,executed\n__zone_watermark_ok,"<<r<<",0\n";
 bpf_object__close(object);return 0;
}
