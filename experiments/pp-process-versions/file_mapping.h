/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <errno.h>
#include <unistd.h>
#include "abi.h"
static unsigned char *pp_file_mapping(int device,int shared)
{
 int descriptor=open(shared?"/file-store/shared-pages":"/file-store/policy-pages",O_RDWR);
 if(descriptor<0)return (unsigned char *)MAP_FAILED;
 unsigned char *pages=(unsigned char *)mmap(NULL,12288,PROT_READ|PROT_WRITE,
                                         shared?MAP_SHARED:MAP_PRIVATE,descriptor,0);
 close(descriptor);if(pages==MAP_FAILED)return pages;
 struct pp_file_bind request={.address=(unsigned long)pages,.length=12288};
 if(ioctl(device,PP_FILE_BIND,&request)){int saved=errno;munmap(pages,12288);errno=saved;return (unsigned char *)MAP_FAILED;}
 return pages;
}
