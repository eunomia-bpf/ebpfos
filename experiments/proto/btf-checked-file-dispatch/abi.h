// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#define PROTO_RUN 0xc0405a65U
struct Request { unsigned long long site,offset,whence,mode,result,position,cursor,elapsed; };
