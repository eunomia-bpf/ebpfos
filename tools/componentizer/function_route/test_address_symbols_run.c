// SPDX-License-Identifier: GPL-2.0-only
// A bound value executes; a raw memory access must still fail stock admission.
#include <bpf/bpf.h>
struct bpf_ebpfos_field_access;
#include <bpf/libbpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
int main(int argc,char **argv)
{
    if(argc!=4)return 2;
    uint64_t expected=strtoull(argv[3],NULL,16);
    for(int index=1;index<=2;index++) {
        struct bpf_object *object=bpf_object__open_file(argv[index],NULL);
        if(libbpf_get_error(object))return 3;
        struct bpf_program *program=bpf_object__find_program_by_name(object,"program");
        if(!program)return 4;
        bpf_program__set_flags(program,BPF_F_SLEEPABLE);
        int error=bpf_object__load(object);
        printf("ADDRESS_LOAD kind=%s status=%d\n",index==1?"value":"memory",error);
        if(index==2) {bpf_object__close(object);return error?0:5;}
        if(error)return 6;
        LIBBPF_OPTS(bpf_test_run_opts,test,.ctx_in=&expected,.ctx_size_in=sizeof(expected));
        error=bpf_prog_test_run_opts(bpf_program__fd(program),&test);
        printf("ADDRESS_EXECUTE status=%d retval=%u\n",error,test.retval);
        bpf_object__close(object);
        if(error || test.retval)return 7;
    }
    return 8;
}
