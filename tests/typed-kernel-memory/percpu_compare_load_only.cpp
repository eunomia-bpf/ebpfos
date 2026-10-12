// SPDX-License-Identifier: GPL-2.0-only
// Fixture-free descriptor admissions only. These counter writes never execute.
#define main private_matrix_main
#include "percpu_arithmetic.cpp"
#undef main
int main() {
    auto *image=btf__load_vmlinux_btf();
    if(!image||libbpf_get_error(image))return 2;
    int area=btf__find_by_name_kind(image,"__percpu_area",BTF_KIND_VAR);
    if(area<1||btf__find_by_name_kind(image,"ebpfos_percpu_store_sample",BTF_KIND_VAR)>0)return 3;
    unsigned type=btf__resolve_type(image,btf__type_by_id(image,area)->type);
    unsigned offset=member(image,type,"kernel_cpustat");
    if(offset==~0u)return 4;
    auto *types=btf__new_empty();
    unsigned integer=btf__add_int(types,"int",4,BTF_INT_SIGNED),ptr=btf__add_ptr(types,0);
    unsigned proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",ptr);
    unsigned function=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
    if(btf__load_into_kernel(types)<0)return 5;
    unsigned failures=0;
    for(unsigned width:{8u,16u,32u,64u}) {
        std::string name="product_cmpxchg"+std::to_string(width);
        std::string descriptorName="bpf_ebpfos_kop_percpu_area_cmpxchg"+std::to_string(width);
        int descriptor=btf__find_by_name_kind(image,descriptorName.c_str(),BTF_KIND_FUNC);
        if(descriptor<1)return 6;
        auto code=symbol(area);code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,2,0,0,-1));
        code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,3,0,0,0));
        kop(code,descriptor,offset);
        failures+=!load(name,code,types,function,{{type,offset,width/8,0}});
    }
    printf("PRODUCT_COMPLETE cases=4 failures=%u private_carrier=0 executed=0\n",failures);
    btf__free(types);btf__free(image);return failures?7:0;
}
