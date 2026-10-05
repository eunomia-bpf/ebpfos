// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "fixture.h"
static char verifier[4 * 1024 * 1024];
static int device;
static void require(int ok, const char *what)
{
    if (!ok) { fprintf(stderr,"I_SLOT_FAIL %s errno=%d\n",what,errno); exit(1); }
}
static struct i_slot_sample stats(void)
{
    struct i_slot_sample s = {};
    require(!ioctl(device,I_SLOT_STATS,&s),"stats");
    return s;
}
static void compare(unsigned count)
{
    uint64_t random = 0x123456789abcdefULL;
    for (unsigned i=0;i<count;i++) {
        random ^= random<<13; random ^= random>>7; random ^= random<<17;
        /* Inputs to PELT's untouched native oracle, not its implementation. */
        struct i_slot_sample s = {.words={random%4096, (uint32_t)random, (uint32_t)(random>>32)}};
        require(!ioctl(device,I_SLOT_SAMPLE,&s),"call");
        require(s.result==s.oracle,"native differential result");
    }
}
int main(int argc, char **argv)
{
    require(argc==4,"usage OBJECT ROLE CONTEXT_BYTES");
    unsigned long long role=strtoull(argv[2],NULL,0);
    unsigned bytes=strtoul(argv[3],NULL,0);
    int ctl=open("/dev/ebpfos",O_RDWR);
    device=open("/dev/i-slot",O_RDWR);
    require(ctl>=0 && device>=0,"devices");
    struct bpf_object *object=bpf_object__open_file(argv[1],NULL);
    require(!libbpf_get_error(object),"ELF open");
    struct bpf_program *program=bpf_object__next_program(object,NULL);
    require(program && !bpf_object__next_program(object,program),"one real entry");
    require(!bpf_program__set_log_buf(program,verifier,sizeof(verifier)),"verifier buffer");
    require(!bpf_program__set_log_level(program,1),"verifier level");
    require(!bpf_program__set_flags(program,1U<<10),"component flag");
    int error=bpf_object__load(object);
    printf("I_SLOT_VERIFIER_BEGIN\n%s\nI_SLOT_VERIFIER_END\n",verifier);
    require(!error,"stock verifier");
    struct bpf_prog_info info={};uint32_t length=sizeof(info);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&length) && info.jited_prog_len,"stock JIT");
    printf("I_SLOT_ADMITTED id=%u jit_bytes=%u\n",info.id,info.jited_prog_len);
    struct ebpfos_ioc_admission_seal seal={.map_fd=-1,.admission_fd=-1,.prog_fd=bpf_program__fd(program)};
    memcpy(seal.descriptor.magic,EBPFOS_COMPONENT_DESC_V1_MAGIC,8);
    seal.descriptor.format_version=1;seal.descriptor.header_size=sizeof(seal.descriptor);
    seal.descriptor.total_size=sizeof(seal.descriptor);
    seal.descriptor.domain=EBPFOS_COMPONENT_DOMAIN_COMPONENT;seal.descriptor.use=12;
    seal.descriptor.abi_id=UINT64_C(0x454243414c4c0002);seal.descriptor.abi_version=1;
    seal.descriptor.context_size=bytes;seal.descriptor.prog_type=BPF_PROG_TYPE_RAW_TRACEPOINT;
    /* Lease exactly the maps the kernel says this program references. LLVM
     * can retain debug-only constant data in ELF after folding every access;
     * libbpf creates that unused map, but it is not a program resource. */
    seal.map_count=info.nr_map_ids;
    uint32_t *ids=calloc(seal.map_count ? seal.map_count:1,sizeof(*ids));require(ids!=NULL,"map IDs");
    struct bpf_prog_info maps_only={.nr_map_ids=seal.map_count,.map_ids=(uintptr_t)ids};
    length=sizeof(maps_only);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program),&maps_only,&length) &&
            maps_only.nr_map_ids==seal.map_count,"program maps");
    int *fds=calloc(seal.map_count ? seal.map_count:1,sizeof(*fds));require(fds!=NULL,"map array");
    for(unsigned i=0;i<seal.map_count;i++) {
        fds[i]=bpf_map_get_fd_by_id(ids[i]);require(fds[i]>=0,"used map FD");
    }
    seal.map_fds=(uintptr_t)fds;
    require(!ioctl(ctl,EBPFOS_IOC_ADMISSION_SEAL,&seal),"seal");
    for(unsigned i=0;i<seal.map_count;i++)close(fds[i]);
    free(fds);free(ids);
    compare(1000);
    struct i_slot_sample unbound=stats();
    struct ebpfos_ioc_root_publish publish={.version=1,.object_id=I_SLOT_OBJECT,
        .expected_epoch=0,.target_epoch=1,.role_count=1,
        .roles={{.admission_fd=seal.admission_fd,.role_type=role}}};
    require(!ioctl(ctl,EBPFOS_IOC_ROOT_PUBLISH,&publish),"publish");
    require(!ioctl(device,I_SLOT_BIND),"bind compiler slot");
    compare(10000);
    struct i_slot_sample before=stats();
    require(before.compiled>=unbound.compiled+10000,"compiled differential calls");
    const char *workload = "/bin/busybox dd if=/dev/zero bs=4096 count=4096 2>/dev/null | /bin/busybox sha256sum";
    char command[256];
    snprintf(command,sizeof(command),"%s > /tmp/compiled.sha256",workload);
    require(!system(command),"BusyBox workload");
    usleep(20000);
    struct i_slot_sample exercised=stats();
    printf("I_SLOT_BUSYBOX compiled_delta=%llu fallback_delta=%llu\n",
        (unsigned long long)(exercised.compiled-before.compiled),
        (unsigned long long)(exercised.fallback-before.fallback));
    require(exercised.compiled>before.compiled,"ordinary BusyBox native callers reach provider");
    struct ebpfos_ioc_root_quiesce drain={.object_id=I_SLOT_OBJECT,.expected_epoch=1};
    require(!ioctl(ctl,EBPFOS_IOC_ROOT_QUIESCE,&drain),"drain");
    struct i_slot_sample closed=stats();compare(1000);
    struct i_slot_sample fallback=stats();
    require(fallback.compiled==closed.compiled && fallback.fallback>=closed.fallback+1000,"closed-gate native fallback");
    require(!ioctl(device,I_SLOT_CLEAR),"clear binding");
    snprintf(command,sizeof(command),"%s > /tmp/native.sha256",workload);
    require(!system(command),"native BusyBox workload");
    require(!system("/bin/busybox cmp /tmp/compiled.sha256 /tmp/native.sha256"),"identical BusyBox output");
    printf("I_SLOT_PASS composed=1 exercised=1 compared=12000 compiled=%llu fallback=%llu\n",
        (unsigned long long)fallback.compiled,(unsigned long long)fallback.fallback);
    return 0;
}
