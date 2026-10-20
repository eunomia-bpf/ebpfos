// SPDX-License-Identifier: GPL-2.0-only
#ifndef RT_STRING_BATCHES_H
#define RT_STRING_BATCHES_H
struct sample { unsigned char input[64]; long long result[12]; };
static const char references[3][65] = {
 "", "Linux", "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+/"
};
#endif
