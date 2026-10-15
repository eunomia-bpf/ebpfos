/* SPDX-License-Identifier: GPL-2.0-only */
#include "owner_types.h"
#include "owner_data.h"
struct owner_observation owner __attribute__((section(".data.owner")))={0};
static long (*get_comm)(void *,unsigned)=(void *)16;
extern void set_tracefs_inode_owner(struct inode *);
__attribute__((section("fentry/set_tracefs_inode_owner"),used)) long rt_owner(unsigned long long *ctx)
{
 char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&owner.busybox,1);
 __sync_fetch_and_add(&owner.entered,1);
 set_tracefs_inode_owner((struct inode *)ctx[0]);
 __sync_fetch_and_add(&owner.zero,1);__sync_fetch_and_add(&owner.completed,1);return 0;
}
__attribute__((section("fexit/set_tracefs_inode_owner"),used)) long rt_owner_observe(unsigned long long *ctx)
{
 (void)ctx;char comm[16]={0};get_comm(comm,16);if(!__builtin_memcmp(comm,"busybox",8))__sync_fetch_and_add(&owner.busybox,1);
 __sync_fetch_and_add(&owner.entered,1);__sync_fetch_and_add(&owner.zero,1);__sync_fetch_and_add(&owner.completed,1);return 0;
}
char owner_license[] __attribute__((section("license"),used))="GPL";
