// SPDX-License-Identifier: GPL-2.0-only OR MIT
struct sample {
  unsigned long before;
  unsigned char byte, neighbor;
  unsigned short half;
  unsigned word;
  unsigned long full, after;
};
struct store_io { struct sample input, output; };
__attribute__((noinline)) unsigned store_test(struct store_io *io) {
  if (!io) return 0;
  io->output=io->input;
  __atomic_fetch_or(&io->output.byte,(unsigned char)io->input.before,__ATOMIC_SEQ_CST);
  __atomic_fetch_and(&io->output.byte,(unsigned char)io->input.full,__ATOMIC_SEQ_CST);
  __atomic_fetch_xor(&io->output.byte,(unsigned char)io->input.after,__ATOMIC_SEQ_CST);
  __atomic_fetch_or(&io->output.half,(unsigned short)io->input.before,__ATOMIC_SEQ_CST);
  __atomic_fetch_and(&io->output.half,(unsigned short)io->input.full,__ATOMIC_SEQ_CST);
  __atomic_fetch_xor(&io->output.half,(unsigned short)io->input.after,__ATOMIC_SEQ_CST);
  return io->output.byte+io->output.half+io->output.word;
}
