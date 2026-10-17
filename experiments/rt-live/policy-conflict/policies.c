// SPDX-License-Identifier: GPL-2.0-only
// Payload for the generic bounded-bit call-argument composer. The original
// flags are retained; only the ordinary Linux MAP_POPULATE bit can be added.
typedef unsigned long word;
word readonly_shared_prefault(word address,word length,word protection,word flags)
{
 return protection==1 && flags==1 ? 0x8000UL : 0;
}
