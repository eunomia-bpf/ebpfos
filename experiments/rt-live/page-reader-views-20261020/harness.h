// SPDX-License-Identifier: GPL-2.0-only
/* Expected page words come from pread before any timed sample. */
static uint64_t *page_words,page_hash;
static size_t page_count;
static int cli_script(unsigned group,unsigned units,char *path,size_t length)
{
 if(!page_words){
  int fd=open("/shared.db",O_RDONLY|O_CLOEXEC);struct stat st;
  if(fd<0||fstat(fd,&st)||st.st_size<=0||st.st_size%4096)return 1;
  page_count=(size_t)st.st_size/4096;page_words=calloc(page_count,sizeof(*page_words));
  if(!page_words){close(fd);return 1;}
  page_hash=UINT64_C(14695981039346656037);
  for(size_t p=0;p<page_count;p++){
   if(pread(fd,&page_words[p],sizeof(*page_words),(off_t)p*4096)!=sizeof(*page_words)){close(fd);return 1;}
   page_hash=(page_hash^page_words[p])*UINT64_C(1099511628211);
  }
  if(close(fd))return 1;
 }
 snprintf(path,length,"/tmp/pages-%u-%u",group,units);
 FILE *stream=fopen(path,"w");if(!stream)return 1;
 fprintf(stream,"%u %u\n",group,units);return fclose(stream)!=0;
}
static int cli_batch(unsigned group,unsigned units,struct sample *result)
{
 char path[128];snprintf(path,sizeof(path),"/tmp/pages-%u-%u",group,units);
 int input=open(path,O_RDONLY|O_CLOEXEC),output[2];if(input<0||pipe2(output,O_CLOEXEC))return 1;
 if(setenv("RT_PAGE_READER","1",1))return 1;
 pid_t child=cli_start(input,output);int env_error=unsetenv("RT_PAGE_READER");
 if(child<0){close(input);close(output[0]);close(output[1]);return 1;}
 close(input);close(output[1]);FILE *stream=fdopen(output[0],"r");int errors=!stream||env_error;
 if(stream){
  char *line=NULL;size_t capacity=0;
  for(unsigned i=0;i<units;i++){
   uint64_t wanted=group?page_words[(i*7919U+37U)%page_count]:page_hash;
   char expected[128];snprintf(expected,sizeof(expected),"%u,%llu\n",i,(unsigned long long)wanted);
   if(getline(&line,&capacity,stream)<0||strcmp(line,expected)){errors++;break;}
   result->checksum+=wanted;result->queries++;
  }
  int extra=0;while(getline(&line,&capacity,stream)>=0)extra=1;
  errors+=extra||ferror(stream);free(line);errors+=fclose(stream)!=0;
 }else close(output[0]);
 int status=0;errors+=waitpid(child,&status,0)!=child||status!=0;return errors;
}
