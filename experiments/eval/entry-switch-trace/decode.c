/* Use libtraceevent for Linux's standard per-CPU ring-buffer records. */
#include <traceevent/event-parse.h>
#include <traceevent/kbuffer.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static char *file(const char *p,size_t *n){FILE *f=fopen(p,"rb");if(!f)exit(2);fseek(f,0,SEEK_END);long k=ftell(f);rewind(f);if(k<0)exit(2);char *v=malloc(k+1);if(!v||fread(v,1,k,f)!=(size_t)k)exit(2);v[k]=0;*n=k;fclose(f);return v;}
static unsigned long long field(struct tep_event *e,const char *name,void *data,int common){unsigned long long v;struct tep_format_field *f=common?tep_find_common_field(e,name):tep_find_field(e,name);if(!f||tep_read_number_field(f,data,&v))exit(3);return v;}
int main(int argc,char **argv){
 if(argc!=7)return 1;struct tep_handle *tep=tep_alloc();if(!tep)return 1;tep_set_long_size(tep,8);tep_set_file_bigendian(tep,0);tep_set_local_bigendian(tep,0);
 for(int i=1;i<=2;++i){size_t n;char *s=file(argv[i],&n);if(tep_parse_event(tep,s,n,"ftrace"))return 4;free(s);}
 struct tep_event *entry=tep_find_event_by_name(tep,"ftrace","funcgraph_entry"),*ret=tep_find_event_by_name(tep,"ftrace","funcgraph_exit");if(!entry||!ret)return 5;
 FILE *out=fopen(argv[6],"w");if(!out)return 6;fprintf(out,"cpu,event_ns,event,pid,function_ip,depth\n");
 int cpu=atoi(argv[4]);size_t n;char *input=file(argv[3],&n);size_t page=(size_t)strtoul(argv[5],0,10);if(page<512||n%page)return 7;
 struct kbuffer *k=kbuffer_alloc(KBUFFER_LSIZE_8,KBUFFER_ENDIAN_LITTLE);if(!k)return 8;
 for(size_t offset=0;offset<n;offset+=page){if(kbuffer_load_subbuffer(k,input+offset)<0||kbuffer_missed_events(k))return 9;unsigned long long ts;void *data=kbuffer_read_event(k,&ts);
  while(data){unsigned long long type=field(entry,"common_type",data,1);struct tep_event *e=tep_find_event(tep,type);if(e!=entry&&e!=ret)return 10;
   fprintf(out,"%d,%llu,%s,%llu,%llu,%llu\n",cpu,ts,e==entry?"entry":"return",field(e,"common_pid",data,1),field(e,"func",data,0),field(e,"depth",data,0));
   data=kbuffer_next_event(k,&ts);
  }
 }
 kbuffer_free(k);tep_free(tep);free(input);return fclose(out)?11:0;
}
