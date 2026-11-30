/* Kernel zeroing paths seen from user space: fresh anonymous pages (clear_page), reads of
 * /dev/zero at every length and alignment (clear_user), and reads of a fresh tmpfs file hole.
 * Each result line is printed so the Native and the compiled guest can be compared byte for byte. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

static unsigned long sum(const unsigned char *p, size_t n) {
  unsigned long s = 0;
  for (size_t i = 0; i < n; ++i) s += p[i];
  return s;
}

int main(void) {
  static const unsigned pages[] = {1, 2, 3, 7, 8, 64, 513, 4096};
  for (unsigned i = 0; i < sizeof(pages) / sizeof(*pages); ++i) {
    size_t n = (size_t)pages[i] * 4096;
    unsigned char *p = mmap(NULL, n, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | (i & 1 ? MAP_POPULATE : 0), -1, 0);
    if (p == MAP_FAILED) return 1;
    printf("anon pages=%u nonzero=%lu\n", pages[i], sum(p, n));
    memset(p, 0xa5, n);
    munmap(p, n);
  }
  int zero = open("/dev/zero", O_RDONLY);
  unsigned char *buffer = malloc(20000);
  unsigned long total = 0;
  for (size_t length = 0; length <= 9000; length += (length < 80 ? 1 : 37))
    for (size_t offset = 0; offset < 9; ++offset) {
      memset(buffer, 0xa5, 20000);
      if (read(zero, buffer + offset, length) != (ssize_t)length) return 2;
      unsigned long bad = sum(buffer + offset, length), before = sum(buffer, offset);
      unsigned char *after = buffer + offset + length;
      for (size_t j = 0; j < 8 && offset + length + j < 20000; ++j) bad += after[j] != 0xa5;
      total += bad + (before != offset * 0xa5UL);
    }
  printf("devzero bad=%lu\n", total);
  int file = open("/tmp/hole", O_RDWR | O_CREAT | O_TRUNC, 0600);
  if (ftruncate(file, 3 * 4096 + 17)) return 3;
  unsigned char *map = mmap(NULL, 4 * 4096, PROT_READ, MAP_SHARED, file, 0);
  if (map == MAP_FAILED) return 4;
  printf("hole nonzero=%lu\n", sum(map, 3 * 4096 + 17));
  puts("ZERO_PAGES_DONE");
  return 0;
}
