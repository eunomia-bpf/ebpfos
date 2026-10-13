// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_BYTES 65536
#define TRACE_EVENTS 4096
#define ROOT_PATH 16
#define OUTPUT_PATH 32
#define OUTPUT_SEQ 48
#define CANDIDATE_DENTRY 64
#define DENTRY_SEQ 4
#define MOUNTS 1024
#define MOUNT_STRIDE 320
#define MOUNT_PARENT 16
#define MOUNT_POINT 24
#define MOUNT_VFS 32
#define ROOT_DENTRIES 50000
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store { U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[16],trace[TRACE_EVENTS][3]; };
static inline void put32(struct Store *s,unsigned offset,U32 value) {__builtin_memcpy(s->input+offset,&value,4);}
static inline void put64(struct Store *s,unsigned offset,U64 value) {__builtin_memcpy(s->input+offset,&value,8);}
static inline void writer_before(struct Store *s,U64 offset,U64 width) {
 if(offset==CANDIDATE_DENTRY+DENTRY_SEQ && width==4) {
  s->control[2]++;
  if(s->control[0] && s->control[2]==s->control[0]+1)put32(s,CANDIDATE_DENTRY+DENTRY_SEQ,2);
 }
}
