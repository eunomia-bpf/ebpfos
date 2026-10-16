/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <unistd.h>
#ifndef PP_PIPE_CHANNELS
#include <sys/socket.h>
#endif
struct pp_channel {int read,write;};
static int pp_channel_pair(struct pp_channel endpoints[2])
{
#ifdef PP_PIPE_CHANNELS
 int a[2],b[2];if(pipe(a))return -1;
 if(pipe(b)){close(a[0]);close(a[1]);return -1;}
 endpoints[0]=(struct pp_channel){b[0],a[1]};endpoints[1]=(struct pp_channel){a[0],b[1]};return 0;
#else
 int pair[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,pair))return -1;
 endpoints[0]=(struct pp_channel){pair[0],pair[0]};endpoints[1]=(struct pp_channel){pair[1],pair[1]};return 0;
#endif
}
static void pp_channel_close(struct pp_channel endpoint)
{close(endpoint.read);if(endpoint.write!=endpoint.read)close(endpoint.write);}
