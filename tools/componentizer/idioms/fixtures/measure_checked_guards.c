// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct payload { unsigned long value, elapsed, sum, low, high; };
static char log_data[4<<20];
static struct bpf_object *load(const char *path, const char *label, unsigned copy)
{
    struct bpf_object_open_opts opts={.sz=sizeof(opts), .kernel_log_buf=log_data,
        .kernel_log_size=sizeof(log_data), .kernel_log_level=2};
    struct bpf_object *object=bpf_object__open_file(path,&opts);
    if (libbpf_get_error(object)) return NULL;
    struct bpf_program *program;
    bpf_object__for_each_program(program,object) bpf_program__set_flags(program,BPF_F_SLEEPABLE);
    memset(log_data,0,sizeof(log_data));
    int rc=bpf_object__load(object);
    fprintf(stderr,"LOAD %s copy=%u rc=%d\n%s\n",label,copy,rc,log_data);
    if (rc) { bpf_object__close(object); return NULL; }
    return object;
}
static int run(struct bpf_object *object, const char *program_name,
    struct payload *value, unsigned *result)
{
    int key=0, map=bpf_object__find_map_fd_by_name(object,"values");
    struct bpf_program *program=bpf_object__find_program_by_name(object,program_name);
    if (!program || bpf_map_update_elem(map,&key,value,BPF_ANY)) return -2;
    struct bpf_test_run_opts opts={.sz=sizeof(opts)};
    errno=0;
    int rc=bpf_prog_test_run_opts(bpf_program__fd(program),&opts), saved=errno;
    *result=opts.retval;
    if (bpf_map_lookup_elem(map,&key,value)) return -2;
    return rc ? -saved : 0;
}
int main(int argc,char **argv)
{
    if (argc==4 && !strcmp(argv[1],"--array-control")) {
        struct bpf_object *object=load(argv[2],"unsafe_array",0);
        if (object || (!strstr(log_data,"unbounded") && !strstr(log_data,"outside of the allowed memory range"))) return 13;
        object=load(argv[3],"checked_array",0);
        if (!object) return 14;
        puts("kind,index,result");
        const unsigned long indices[]={0,1,2,3,4,5,6,7,8,9,~0UL,1UL<<61};
        for (unsigned i=0;i<sizeof(indices)/sizeof(indices[0]);++i) {
            struct payload value={indices[i],0,0}; unsigned result=0;
            unsigned expected=indices[i]<8 ? 37+indices[i] : (unsigned)-34;
            if (run(object,"index_control",&value,&result) || result!=expected || value.value!=indices[i]) return 15;
            printf("array,%lu,%u\n",indices[i],result);
        }
        bpf_object__close(object);
        return 0;
    }
    if (argc!=8) return 2;
    puts("kind,copy,arm,sample,calls,elapsed_ns,result");
    for (unsigned copy=0;copy<5;++copy) {
        struct bpf_object *objects[2]={0};
        for (unsigned order=0;order<2;++order) {
            unsigned arm=order^(copy&1);
            objects[arm]=load(argv[1+arm],arm?"checked":"bounded",copy);
            if (!objects[arm]) return 3;
        }
        for (unsigned i=0;i<100;++i) for (unsigned order=0;order<2;++order) {
            unsigned arm=order^((copy+i)&1), result=0;
            struct payload value={37,0,0};
            if (run(objects[arm],"sample",&value,&result) || result ||
                value.high<value.low || value.sum<value.low*512UL || value.sum>value.high*512UL) return 4;
            printf("timing,%u,%s,%u,512,%lu,%u\n",copy,arm?"checked":"bounded",i,value.elapsed,result);
        }
        unsigned result=0;
        struct payload value={37,0,0};
        if (run(objects[1],"fault_probe",&value,&result) || result!=(unsigned)-34 || value.value!=37) return 5;
        printf("index_fault,%u,checked,0,1,0,%u\n",copy,result);
        for (unsigned arm=0;arm<2;++arm) bpf_object__close(objects[arm]);
    }
    for (unsigned arm=0;arm<2;++arm) {
        struct bpf_object *object=load(argv[3+arm],arm?"loop_exception":"loop_terminal",0);
        if (!object) return 6;
        for (unsigned active=0;active<2;++active) {
            struct payload value={active,0,0}; unsigned result=0;
            int rc=run(object,"loop_control",&value,&result);
            printf("loop,%u,%s,%u,1,%d,%u\n",0,arm?"exception":"terminal",active,rc,result);
            if ((!arm && rc!=-EPERM) || (arm && (rc || result!=(active?(unsigned)-40:0)))) return 7;
        }
        bpf_object__close(object);
    }
    struct bpf_object *object=load(argv[5],"null_checked",0);
    if (!object) return 8;
    struct bpf_program *program=bpf_object__find_program_by_name(object,"null_control");
    struct bpf_test_run_opts opts={.sz=sizeof(opts)};
    if (!program || bpf_prog_test_run_opts(bpf_program__fd(program),&opts) || opts.retval!=(unsigned)-14) return 9;
    printf("null_fault,0,checked,0,1,0,%u\n",opts.retval);
    struct payload value={37,0,0}; unsigned result=0;
    if (run(object,"null_control",&value,&result) || result!=37) return 10;
    puts("null_valid,0,checked,0,1,0,37");
    bpf_object__close(object);
    object=load(argv[6],"unsafe_index",0);
    if (object || (!strstr(log_data,"unbounded") && !strstr(log_data,"outside of the allowed memory range"))) return 11;
    object=load(argv[7],"unsafe_null",0);
    if (object || !strstr(log_data,"invalid mem access") || !strstr(log_data,"map_value_or_null")) return 12;
    puts("refused,0,index,0,0,0,1");
    puts("refused,0,null,0,0,0,1");
    return 0;
}
