/* SPDX-License-Identifier: GPL-2.0-only */
/* Host diagnostic: compare the existing C authority binder on actual ELF
 * func_info, before and after removing common rows that cannot bind. */
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "../../componentizer/idioms/field_authority.h"

static uint32_t word(const void *p) { uint32_t n; memcpy(&n,p,4); return n; }

int main(int argc,char **argv)
{
	if(argc!=4)return 2;
	struct btf_ext *ext=NULL;
	struct btf *types=btf__parse_elf(argv[1],&ext);
	if(libbpf_get_error(types)||!ext)return 3;
	struct ebpfos_field_authority *before=NULL,*after=NULL;
	if(ebpfos_field_authority_open(argv[2],&before)||ebpfos_field_authority_open(argv[3],&after))return 4;
	uint32_t bytes=0;
	const unsigned char *data=btf_ext__raw_data(ext,&bytes);
	if(bytes<16)return 5;
	uint64_t start=(uint64_t)word(data+4)+word(data+8),length=word(data+12);
	if(length<4||start+length>bytes)return 6;
	const unsigned char *p=data+start,*end=p+length;
	uint32_t stride=word(p),sections=0,total=0;
	p+=4;
	while(p<end){
		if(end-p<8||stride<8)return 7;
		uint32_t count=word(p+4);p+=8;
		if((uint64_t)count*stride>(uint64_t)(end-p))return 8;
		if(count){
			LIBBPF_OPTS(bpf_prog_load_opts,a,.func_info=p,.func_info_cnt=count,.func_info_rec_size=stride);
			LIBBPF_OPTS(bpf_prog_load_opts,b,.func_info=p,.func_info_cnt=count,.func_info_rec_size=stride);
			int x=ebpfos_field_authority_prepare(types,&a,before),y=ebpfos_field_authority_prepare(types,&b,after);
			if(x||y||a.prog_flags!=b.prog_flags||a.ebpfos_field_access_cnt!=b.ebpfos_field_access_cnt||
			   (a.ebpfos_field_access_cnt&&memcmp(a.ebpfos_field_accesses,b.ebpfos_field_accesses,
			    (size_t)a.ebpfos_field_access_cnt*sizeof(struct bpf_ebpfos_field_access))))return 9;
			sections++;total+=a.ebpfos_field_access_cnt;
		}
		p+=(size_t)count*stride;
	}
	printf("{\"sections\":%u,\"bound_rows\":%u,\"equal\":true}\n",sections,total);
	ebpfos_field_authority_close(before);ebpfos_field_authority_close(after);
	btf_ext__free(ext);btf__free(types);
	return sections?0:10;
}
