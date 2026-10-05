// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic: exercise an LLVM-produced pointer entry with S's native oracle.
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "../../s-composed-perf/slot-bench.h"

static char verifier[4*1024*1024];
static void require(int ok,const char *what)
{
    if (!ok) {fprintf(stderr,"I_POINTER_FAIL %s errno=%d\n",what,errno);exit(1);}
}
static int load(int ctl,const char *path)
{
    struct bpf_object *object=bpf_object__open_file(path,NULL);
    require(!libbpf_get_error(object),"ELF open");
    struct bpf_program *program=bpf_object__next_program(object,NULL);
    require(program && !bpf_object__next_program(object,program),"one checked root");
    require(!bpf_program__set_log_buf(program,verifier,sizeof(verifier)) &&
            !bpf_program__set_log_level(program,1) && !bpf_program__set_flags(program,1U<<10),"load flags");
    int error=bpf_object__load(object);
    printf("I_POINTER_VERIFIER_BEGIN\n%s\nI_POINTER_VERIFIER_END\n",verifier);
    require(!error,"stock load");
    struct bpf_prog_info info={};uint32_t length=sizeof(info);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&length) && info.jited_prog_len,"stock JIT");
    printf("I_POINTER_ADMITTED id=%u jit_bytes=%u\n",info.id,info.jited_prog_len);
    struct ebpfos_ioc_admission_seal seal={.map_fd=-1,.admission_fd=-1,.prog_fd=bpf_program__fd(program)};
    memcpy(seal.descriptor.magic,EBPFOS_COMPONENT_DESC_V1_MAGIC,8);
    seal.descriptor.format_version=1;seal.descriptor.header_size=sizeof(seal.descriptor);
    seal.descriptor.total_size=sizeof(seal.descriptor);seal.descriptor.domain=EBPFOS_COMPONENT_DOMAIN_COMPONENT;
    seal.descriptor.use=12;seal.descriptor.abi_id=UINT64_C(0x454243414c4c0003);
    seal.descriptor.abi_version=1;seal.descriptor.context_size=96;seal.descriptor.prog_type=BPF_PROG_TYPE_TRACING;
    seal.map_count=info.nr_map_ids;
    uint32_t *ids=calloc(seal.map_count?seal.map_count:1,sizeof(*ids));require(ids!=NULL,"map IDs");
    struct bpf_prog_info maps={.nr_map_ids=seal.map_count,.map_ids=(uintptr_t)ids};length=sizeof(maps);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program),&maps,&length),"program maps");
    int *fds=calloc(seal.map_count?seal.map_count:1,sizeof(*fds));require(fds!=NULL,"map FDs");
    for (unsigned i=0;i<seal.map_count;i++) {fds[i]=bpf_map_get_fd_by_id(ids[i]);require(fds[i]>=0,"map FD");}
    seal.map_fds=(uintptr_t)fds;require(!ioctl(ctl,EBPFOS_IOC_ADMISSION_SEAL,&seal),"seal");
    for (unsigned i=0;i<seal.map_count;i++) close(fds[i]);
    free(fds);free(ids);
    return seal.admission_fd;
}
static struct ebpfos_ioc_admission_runtime_info info(int ctl,int admission)
{
    struct ebpfos_ioc_admission_runtime_info result={.admission_fd=admission};
    require(!ioctl(ctl,EBPFOS_IOC_ADMISSION_RUNTIME_INFO,&result),"invocation info");return result;
}
int main(int argc,char **argv)
{
    setbuf(stdout,NULL);require(argc==3,"usage POINTER_OBJECT FAULT_OBJECT");
    require(sysconf(_SC_NPROCESSORS_ONLN)==4,"four vCPUs");
    cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(1,&cpus);
    require(!sched_setaffinity(0,sizeof(cpus),&cpus),"CPU pin");
    int ctl=open("/dev/ebpfos",O_RDWR),device=open("/dev/s-direct-slot",O_RDWR);
    require(ctl>=0 && device>=0,"devices");
    int first=load(ctl,argv[1]);
    struct ebpfos_ioc_root_publish publish={.version=1,.object_id=S_SLOT_OBJECT+4,
        .expected_epoch=0,.target_epoch=1,.role_count=1,
        .roles={{.admission_fd=first,.role_type=S_SLOT_ROLE}}};
    // S's diagnostic oracle uses role 1; product bindings use the compiler's
    // source role. The actual native FUNC ID/prototype is still checked by L1.
    require(!ioctl(ctl,EBPFOS_IOC_ROOT_PUBLISH,&publish),"publish checked pointer root");
    require(!ioctl(device,S_SLOT_LEASE_POINTER_RETURN_CHECK),"native typed pointer and NULL differential");
    struct ebpfos_ioc_admission_runtime_info counted=info(ctl,first);
    require(counted.invocation_entries==1000 && !counted.active_invocations,"lease accounting");
    require(!ioctl(device,S_SLOT_POINTER_RETURN_PREPARE) &&
            !ioctl(device,S_SLOT_POINTER_RETURN_CHECK),"ordinary native pointer calls");
    counted=info(ctl,first);
    require(counted.invocation_entries==2000 && !counted.active_invocations,"ordinary call accounting");
    // Rebind a freshly loaded copy of the identical compiler object.
    int next=load(ctl,argv[1]);publish.expected_epoch=1;publish.target_epoch=2;
    publish.roles[0].admission_fd=next;
    require(!ioctl(ctl,EBPFOS_IOC_ROOT_PUBLISH,&publish),"rebind");
    require(!ioctl(device,S_SLOT_LEASE_POINTER_RETURN_CHECK),"native calls after rebind");
    counted=info(ctl,next);
    require(counted.invocation_entries==1000 && !counted.active_invocations,"rebind accounting");
    counted=info(ctl,first);
    require(counted.invocation_entries==2000 && !counted.active_invocations,"old epoch unchanged");
    int fault=load(ctl,argv[2]);publish.expected_epoch=2;publish.target_epoch=3;
    publish.roles[0].admission_fd=fault;
    require(!ioctl(ctl,EBPFOS_IOC_ROOT_PUBLISH,&publish),"publish synthetic pointer fault");
    require(ioctl(device,S_SLOT_LEASE_POINTER_RETURN_CHECK)==-1 && errno==EIO,"first separate fault survives typed pointer result");
    counted=info(ctl,fault);
    require(counted.invocation_entries==1 && !counted.active_invocations,"fault releases lease");
    int rollback=load(ctl,argv[1]);publish.expected_epoch=3;publish.target_epoch=4;
    publish.roles[0].admission_fd=rollback;
    require(!ioctl(ctl,EBPFOS_IOC_ROOT_PUBLISH,&publish),"rollback to identical fresh admission");
    require(!ioctl(device,S_SLOT_LEASE_POINTER_RETURN_CHECK),"pointer calls after fault rollback");
    counted=info(ctl,rollback);
    require(counted.invocation_entries==1000 && !counted.active_invocations,"rollback accounting");
    printf("I_POINTER_PASS fixture_compiled=1 fixture_admitted=1 fixture_composed=1 compared=4000 "
           "pointer_identity=1 null_result=1 rebind=1 fault=EIO rollback=1 active=0 fallbacks=0 cohort_running_gain=0\n");
    return 0;
}
