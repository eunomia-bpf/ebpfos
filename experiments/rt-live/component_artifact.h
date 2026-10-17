// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <string>
#include <unistd.h>

// Control-plane framing only. The received ELF must still use the ordinary
// loader/verifier. Binary input requires an unmultiplexed, raw serial channel.
static int rt_receive_artifact(int input,int output,bool binary,unsigned long&size){
 auto byte=[&](){unsigned char c;ssize_t n;do{n=read(input,&c,1);}while(n<0&&errno==EINTR);return n==1?int(c):-1;};
 std::string header;for(int c;(c=byte())!='\n';){if(c<0)return -ENODATA;header+=char(c);}
 if(sscanf(header.c_str(),"WK_OBJECT %lu",&size)!=1||!size)return -EINVAL;
 auto write_all=[&](const unsigned char*data,size_t count){while(count){ssize_t n=write(output,data,count);if(n<0&&errno==EINTR)continue;if(n<=0)return false;data+=n;count-=n;}return true;};
 if(binary){
  unsigned char buffer[4096];unsigned long left=size;
  while(left){ssize_t n=read(input,buffer,std::min<unsigned long>(left,sizeof(buffer)));if(n<0&&errno==EINTR)continue;if(n<=0)return -ENODATA;if(!write_all(buffer,n))return -EIO;left-=n;}
 }else{
  auto nibble=[](int c){if(c>='0'&&c<='9')return c-'0';if(c>='a'&&c<='f')return c-'a'+10;return -1;};
  for(unsigned long i=0;i<size;++i){int a=nibble(byte()),b=nibble(byte());if(a<0||b<0)return -EINVAL;unsigned char c=(a<<4)|b;if(!write_all(&c,1))return -EIO;}
 }
 return byte()=='\n'?0:-EINVAL;
}
