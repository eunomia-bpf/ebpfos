// SPDX-License-Identifier: GPL-2.0-only
// The native oracle is linked from selected, unchanged image C bodies.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern int oracle_compare(const void *,const void *,unsigned long);
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  char *log=calloc(1,8*1024*1024);
  LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log,
    .kernel_log_size=8*1024*1024,.kernel_log_level=2);
  struct bpf_object *object=bpf_object__open_file(argv[1],&opts);
  if(libbpf_get_error(object))return 3;
  int rc=bpf_object__load(object);
  FILE *f=fopen(argv[2],"w");if(!f)return 4;fputs(log,f);fclose(f);
  if(rc){fprintf(stderr,"load_rc=%d\n",rc);return 5;}
  struct bpf_program *program=bpf_object__find_program_by_name(object,"compare");
  if(!program)return 6;
  const unsigned counts[]={0,1,2,3,4,7,8,13,16,24};unsigned failures=0;
  puts("case,count,offset_a,offset_b,native_result,bpf_result,whole_packet_equal,return_equal");
  for(unsigned n=0;n<4096;n++) {
    unsigned count=counts[n%10];uint8_t input[96],expected[96],output[96];
    for(unsigned j=0;j<96;j++)input[j]=(n*17+j*73)^(n>>(j%13));
    input[0]=count;input[1]=1;input[2]=3;
    uint8_t *a=input+8+(input[1]&3),*b=input+40+(input[2]&3);
    unsigned pattern=n/10;
    if(pattern&1)memcpy(b,a,count);
    else if(count && (pattern&2)){memcpy(b,a,count);b[(pattern/4)%count]^=1u<<((pattern/4)%8);}
    memcpy(expected,input,96);int result=oracle_compare(a,b,count);
    for(unsigned j=0;j<4;j++)expected[80+j]=(uint32_t)result>>(j*8);
    expected[84]=result==0;
    LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=input,.ctx_size_in=96);
    rc=bpf_prog_test_run_opts(bpf_program__fd(program),&run);
    if(rc){fprintf(stderr,"case=%u run_rc=%d\n",n,rc);return 7;}
    memcpy(output,input,96);
    uint32_t observed=0;memcpy(&observed,output+80,4);
    unsigned equal=!memcmp(expected,output,96),returns=run.retval==2;
    failures+=!equal||!returns;
    printf("%u,%u,%u,%u,%d,%d,%u,%u\n",n,count,input[1],input[2],result,(int32_t)observed,equal,returns);
  }
  fprintf(stderr,"pairs=4096 differences=%u\n",failures);
  bpf_object__close(object);free(log);return !!failures;
}
