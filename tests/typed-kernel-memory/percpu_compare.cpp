// SPDX-License-Identifier: GPL-2.0-only
// Load-only controls; failed comparisons still need write permission.
#define main arithmetic_matrix_main
#include "percpu_arithmetic.cpp"
#undef main
int main() {
    auto *image=btf__load_vmlinux_btf();
    if(!image||libbpf_get_error(image))return 2;
    int area=btf__find_by_name_kind(image,"__percpu_area",BTF_KIND_VAR);
    int sample=btf__find_by_name_kind(image,"ebpfos_percpu_store_sample",BTF_KIND_VAR);
    int scalar=btf__find_by_name_kind(image,"cpu_number",BTF_KIND_VAR);
    int rcu=btf__find_by_name_kind(image,"rcu_data",BTF_KIND_VAR);
    if(area<1||sample<1||scalar<1||rcu<1)return 3;
    unsigned type=btf__resolve_type(image,btf__type_by_id(image,area)->type);
    unsigned stype=btf__resolve_type(image,btf__type_by_id(image,sample)->type);
    unsigned rtype=btf__resolve_type(image,btf__type_by_id(image,rcu)->type);
    unsigned base=member(image,type,"ebpfos_percpu_store_sample");
    unsigned pointer=member(image,type,"rcu_data")+member(image,rtype,"mynode");
    unsigned extent=btf__type_by_id(image,type)->size;
    auto *types=btf__new_empty();
    unsigned integer=btf__add_int(types,"int",4,BTF_INT_SIGNED),ptr=btf__add_ptr(types,0);
    unsigned proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",ptr);
    unsigned fn=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
    unsigned second=btf__add_func_proto(types,integer);
    if(btf__add_func(types,"other",BTF_FUNC_GLOBAL,second)!=int(fn+2)||btf__load_into_kernel(types)<0)return 4;
    unsigned cases=0,failures=0;
    for(unsigned width:{8u,16u,32u,64u}) {
        std::string prefix="cmpxchg"+std::to_string(width);
        std::string descriptorName="bpf_ebpfos_kop_percpu_area_"+prefix;
        int descriptor=btf__find_by_name_kind(image,descriptorName.c_str(),BTF_KIND_FUNC);
        if(descriptor<1)return 5;
        unsigned field=base+member(image,stype,width==8?"byte":width==16?"half":width==32?"word":"full");
        auto test=[&](const std::string &name,std::vector<bpf_insn> code,unsigned offset,
                      std::vector<bpf_ebpfos_field_access> fields,int desired,int expected,bool admit) {
            code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,2,0,0,desired));
            code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,3,0,0,expected));kop(code,descriptor,offset);
            ++cases;failures+=load(prefix+"_"+name,code,types,fn,fields)!=admit;
        };
        test("old_equal",symbol(area),field,{{type,field,width/8,0}},7,0,true);
        test("old_different",symbol(area),field,{{type,field,width/8,0}},-1,1,true);
        test("missing_authority",symbol(area),field,{},7,0,false);
        test("missing_authority_mismatch",symbol(area),field,{},7,1,false);
        test("another_function_authority",symbol(area),field,{{type,field,width/8,1}},7,1,false);
        test("null_template",{I(BPF_ALU64|BPF_MOV|BPF_K,1)},field,{{type,field,width/8,0}},7,1,false);
        test("readonly_scalar",symbol(scalar),0,{},7,1,false);
        test("pointer_slot",symbol(area),pointer,{{type,pointer,width/8,0}},7,1,false);
        test("outside_object",symbol(area),extent,{{type,extent,width/8,0}},7,1,false);
        test("outside_payload",symbol(area),0x1000000,{},7,1,false);
    }
    printf("COMPARE_COMPLETE cases=%u failures=%u executed=0\n",cases,failures);
    btf__free(types);btf__free(image);return failures?6:0;
}
