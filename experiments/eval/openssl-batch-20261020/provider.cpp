// SPDX-License-Identifier: GPL-2.0-only
// Public OpenSSL provider interface; component-owned state stays resident.
#include <openssl/core_dispatch.h>
#include <openssl/core_names.h>
#include <openssl/params.h>
#include <bpf/bpf.h>
#include <algorithm>
#include <cstdlib>
#include <cstring>
#include <cstdio>
#include <mutex>
#include <sys/mman.h>
#include <unistd.h>
#include "api.h"
namespace {
struct Context {unsigned slot=0,used=0;unsigned long long bytes=0;unsigned char tail[64]={};};
std::mutex gate;unsigned allocated=0,expected=1;int program=-1,map=-1;
bool compiled=false,configured=false;wk_sha_owner *owner=nullptr,native_owner={};
unsigned long long input_bytes=0,source_blocks=0,commands=0,initializations=0,failures=0;
bool configure() {
 if(configured)return owner;configured=true;
 const char *mode=getenv("WK_SHA_MODE");compiled=mode && !strcmp(mode,"compiled");
 const char *version=getenv("WK_SHA_VERSION");if(version)expected=atoi(version);
 if(compiled) {
  const char *p=getenv("WK_SHA_PROGRAM_FD"),*m=getenv("WK_SHA_MAP_FD"),*v=getenv("WK_SHA_VERSION");
  if(!p || !m || !v)return false;program=atoi(p);map=atoi(m);expected=atoi(v);
  size_t length=(sizeof(wk_sha_owner)+4095)&~size_t(4095);
  void *memory=mmap(nullptr,length,PROT_READ|PROT_WRITE,MAP_SHARED,map,0);
  if(memory==MAP_FAILED)return false;owner=static_cast<wk_sha_owner *>(memory);
 }else owner=&native_owner;
 return true;
}
bool command(unsigned value) {
 unsigned before=owner->calls;
 if(compiled) {
  wk_sha_request request={value,0};bpf_test_run_opts options={};options.sz=sizeof(options);
  options.ctx_in=&request;options.ctx_size_in=sizeof(request);
  if(bpf_prog_test_run_opts(program,&options) || options.retval || request.result!=expected){++failures;return false;}
 }else {
  unsigned blocks=value&255,slot=(value>>8)&15;
  if(value&4096)owner->contexts[(value>>13)&15]=owner->contexts[slot];
  else if(!blocks)sha256_init(&owner->contexts[slot]);
  else sha256_blocks_generic(&owner->contexts[slot].ctx.state,owner->input,blocks);
  ++owner->calls;owner->last=value;
 }
 if(owner->calls!=before+1 || owner->last!=value){++failures;return false;}
 ++commands;return true;
}
void *newctx(void *) {
 std::lock_guard<std::mutex> lock(gate);if(!configure())return nullptr;
 for(unsigned slot=0;slot<16;++slot)if(!(allocated&(1U<<slot))){allocated|=1U<<slot;auto *ctx=new Context;ctx->slot=slot;return ctx;}
 return nullptr;
}
void freectx(void *pointer) {
 if(!pointer)return;std::lock_guard<std::mutex> lock(gate);auto *ctx=static_cast<Context *>(pointer);allocated&=~(1U<<ctx->slot);delete ctx;
}
void *dupctx(void *pointer) {
 auto *original=static_cast<Context *>(pointer);auto *copy=static_cast<Context *>(newctx(nullptr));if(!copy)return nullptr;
 std::lock_guard<std::mutex> lock(gate);unsigned slot=copy->slot;*copy=*original;copy->slot=slot;
 if(!command(4096|(original->slot<<8)|(slot<<13))){allocated&=~(1U<<slot);delete copy;return nullptr;}return copy;
}
int init(void *pointer,const OSSL_PARAM *) {
 std::lock_guard<std::mutex> lock(gate);auto *ctx=static_cast<Context *>(pointer);ctx->used=0;ctx->bytes=0;
 if(!command(ctx->slot<<8))return 0;++initializations;return 1;
}
bool blocks(Context *ctx,const unsigned char *input,unsigned count) {
 memcpy(owner->input,input,count*64);
 if(!command((ctx->slot<<8)|count))return false;source_blocks+=count;return true;
}
int update(void *pointer,const unsigned char *input,size_t size) {
 std::lock_guard<std::mutex> lock(gate);auto *ctx=static_cast<Context *>(pointer);ctx->bytes+=size;input_bytes+=size;
 if(ctx->used){size_t take=std::min(size,size_t(64-ctx->used));memcpy(ctx->tail+ctx->used,input,take);ctx->used+=take;input+=take;size-=take;
  if(ctx->used==64){if(!blocks(ctx,ctx->tail,1))return 0;ctx->used=0;}}
 while(size>=64){unsigned count=std::min(size/64,size_t(expected==3?128:16));if(!blocks(ctx,input,count))return 0;input+=count*64;size-=count*64;}
 if(size){memcpy(ctx->tail,input,size);ctx->used=size;}return 1;
}
int final(void *pointer,unsigned char *output,size_t *length,size_t capacity) {
 if(capacity<32)return 0;std::lock_guard<std::mutex> lock(gate);auto *ctx=static_cast<Context *>(pointer);
 unsigned char padded[128]={};memcpy(padded,ctx->tail,ctx->used);padded[ctx->used]=0x80;
 unsigned count=ctx->used<56?1:2;unsigned long long bits=ctx->bytes*8;
 for(unsigned i=0;i<8;++i)padded[count*64-1-i]=(bits>>(i*8))&255;
 if(!blocks(ctx,padded,count))return 0;
 for(unsigned i=0;i<8;++i){unsigned word=owner->contexts[ctx->slot].ctx.state.h[i];for(unsigned j=0;j<4;++j)output[i*4+j]=(word>>(24-8*j))&255;}
 *length=32;return 1;
}
int get_params(OSSL_PARAM params[]) {
 OSSL_PARAM *p;
 if((p=OSSL_PARAM_locate(params,OSSL_DIGEST_PARAM_BLOCK_SIZE)) && !OSSL_PARAM_set_size_t(p,64))return 0;
 if((p=OSSL_PARAM_locate(params,OSSL_DIGEST_PARAM_SIZE)) && !OSSL_PARAM_set_size_t(p,32))return 0;
 if((p=OSSL_PARAM_locate(params,OSSL_DIGEST_PARAM_XOF)) && !OSSL_PARAM_set_int(p,0))return 0;
 if((p=OSSL_PARAM_locate(params,OSSL_DIGEST_PARAM_ALGID_ABSENT)) && !OSSL_PARAM_set_int(p,1))return 0;
 return 1;
}
const OSSL_PARAM *gettable(void *) {
 static const OSSL_PARAM params[]={OSSL_PARAM_size_t(OSSL_DIGEST_PARAM_BLOCK_SIZE,nullptr),OSSL_PARAM_size_t(OSSL_DIGEST_PARAM_SIZE,nullptr),OSSL_PARAM_int(OSSL_DIGEST_PARAM_XOF,nullptr),OSSL_PARAM_int(OSSL_DIGEST_PARAM_ALGID_ABSENT,nullptr),OSSL_PARAM_END};return params;
}
const OSSL_DISPATCH digest[]={
 {OSSL_FUNC_DIGEST_NEWCTX,(void(*)(void))newctx},{OSSL_FUNC_DIGEST_FREECTX,(void(*)(void))freectx},
 {OSSL_FUNC_DIGEST_DUPCTX,(void(*)(void))dupctx},{OSSL_FUNC_DIGEST_INIT,(void(*)(void))init},
 {OSSL_FUNC_DIGEST_UPDATE,(void(*)(void))update},{OSSL_FUNC_DIGEST_FINAL,(void(*)(void))final},
 {OSSL_FUNC_DIGEST_GET_PARAMS,(void(*)(void))get_params},{OSSL_FUNC_DIGEST_GETTABLE_PARAMS,(void(*)(void))gettable},{0,nullptr}};
const OSSL_ALGORITHM *query(void *,int operation,int *no_cache) {
 *no_cache=0;static const OSSL_ALGORITHM algorithms[]={{"SHA2-256:SHA-256:SHA256","provider=wksha",digest,"compiled Linux SHA component"},{nullptr,nullptr,nullptr,nullptr}};
 return operation==OSSL_OP_DIGEST?algorithms:nullptr;
}
void teardown(void *) {
 const char *path=getenv("WK_SHA_RECEIPT");if(path){FILE *f=fopen(path,"w");if(f){fprintf(f,"compiled,input_bytes,initializations,source_blocks,commands,failures\n%u,%llu,%llu,%llu,%llu,%llu\n",compiled,input_bytes,initializations,source_blocks,commands,failures);fclose(f);}}
 if(compiled && owner)munmap(owner,(sizeof(wk_sha_owner)+4095)&~size_t(4095));
}
const OSSL_DISPATCH provider[]={ {OSSL_FUNC_PROVIDER_QUERY_OPERATION,(void(*)(void))query},{OSSL_FUNC_PROVIDER_TEARDOWN,(void(*)(void))teardown},{0,nullptr}};
}
extern "C" int OSSL_provider_init(const OSSL_CORE_HANDLE *,const OSSL_DISPATCH *,const OSSL_DISPATCH **output,void **context) {
 *context=nullptr;*output=provider;return 1;
}
