/* SPDX-License-Identifier: GPL-2.0-only */
/* Native guest only: run the unchanged original algorithm with its original
 * record. Do not use the transformed source as its own differential oracle. */
#include "pcpu_types.h"
extern void oracle_pcpu_block_update(struct pcpu_block_md *,int,int);
void v2_pcpu_block_update(struct pcpu_block_md_v2 *object,int start,int end)
{
 struct pcpu_block_md original={object->scan_hint,object->scan_hint_start,
  object->contig_hint,object->contig_hint_start,object->left_free,object->right_free,
  object->first_free,object->nr_bits};
 oracle_pcpu_block_update(&original,start,end);
 object->scan_hint=original.scan_hint;object->scan_hint_start=original.scan_hint_start;
 object->contig_hint=original.contig_hint;object->contig_hint_start=original.contig_hint_start;
 object->left_free=original.left_free;object->right_free=original.right_free;
 object->first_free=original.first_free;object->nr_bits=original.nr_bits;
}
