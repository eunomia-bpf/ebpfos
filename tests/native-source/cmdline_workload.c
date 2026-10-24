// SPDX-License-Identifier: GPL-2.0-only
/* Independent token oracle; neither copies nor calls the Linux parsers. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static const char *const lines[]={
 "quiet colour=blue", "other quiet colour=blue tail", "other|quiet|colour=blue|tail",
 "other:quiet:colour=blue:tail", "other;quiet;colour=blue;tail",
 "other@quiet@colour=blue@tail", "other#quiet#colour=blue#tail",
 "quietly colour=", "x colour=first colour=last", "x colour=longvalue tail", ""
};
static void expected(unsigned index,unsigned generation,int *boolean,int *length,char *buffer)
{
 char text[128],delimiters[35]="";unsigned n=0;
 for(unsigned c=1;c<=32;++c)delimiters[n++]=c;
 if(generation)delimiters[n++]="|:;@#"[generation-1];delimiters[n]=0;
 strcpy(text,lines[index]);*boolean=0;*length=-1;buffer[0]=0;
 char *state=NULL;
 for(char *word=strtok_r(text,delimiters,&state);word;word=strtok_r(NULL,delimiters,&state)){
  unsigned offset=word-text;
  if(!strcmp(word,"quiet")&&!*boolean)*boolean=offset+1;
  if(!strncmp(word,"colour=",7)){*length=strlen(word+7);snprintf(buffer,8,"%s",word+7);}
 }
}
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10),cases=0,batches=0;
 if(generation>5)return 1;
 FILE *input=fopen("/proc/rt_native_unit","r");if(!input)return 2;
 char line[256];
 while(fgets(line,sizeof(line),input)){
  unsigned index;int boolean,length;char buffer[8]="";
  if(sscanf(line,"case,%u,%d,%d,%7[^\n]",&index,&boolean,&length,buffer)>=3){
   int want_bool,want_length;char want_buffer[8];
   if(index>=sizeof(lines)/sizeof(lines[0]))return 3;
   expected(index,generation,&want_bool,&want_length,want_buffer);
   if(boolean!=want_bool||length!=want_length||strcmp(buffer,want_buffer))return 4;
   ++cases;
  }else{
   char function[40];unsigned sample,calls;unsigned long long elapsed;unsigned long sum;
   if(sscanf(line,"cost,%39[^,],%u,%u,%llu,%lu",function,&sample,&calls,&elapsed,&sum)!=5)return 5;
   int want_bool,want_length;char want_buffer[8];expected(2,generation,&want_bool,&want_length,want_buffer);
   int boolean_call=!strcmp(function,"cmdline_find_option_bool"),option_call=!strcmp(function,"cmdline_find_option");
   long result=boolean_call?want_bool:want_length;
   if((!boolean_call&&!option_call)||calls!=65536||!elapsed||sum!=(unsigned long)(result*calls))return 6;
   ++batches;
  }
  fputs(line,stdout);
 }
 if(ferror(input)||fclose(input)||cases!=11||batches!=32)return 7;
 return 0;
}
