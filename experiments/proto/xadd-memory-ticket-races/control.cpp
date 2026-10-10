// SPDX-License-Identifier: GPL-2.0
// Export the completed native observations without interpreting their verdict.
#include <cerrno>
#include <cstdio>
#include <fcntl.h>
#include <unistd.h>
int main() {
 int source = open("/dev/px3-xadd-tickets", O_RDONLY);
 if (source < 0) { perror("open tickets"); return 1; }
 FILE *target = fopen("/tickets.log", "wb");
 if (!target) { perror("open output"); close(source); return 1; }
 char buffer[65536]; unsigned long long bytes = 0;
 for (;;) {
  ssize_t size = read(source, buffer, sizeof(buffer));
  if (size < 0 && errno == EINTR) continue;
  if (size < 0) { perror("read tickets"); fclose(target); close(source); return 1; }
  if (!size) break;
  if (fwrite(buffer, 1, size, target) != static_cast<size_t>(size)) {
   perror("write tickets"); fclose(target); close(source); return 1;
  }
  bytes += size;
 }
 close(source);
 if (fclose(target)) { perror("close output"); return 1; }
 printf("PX3_DUMP bytes=%llu\n", bytes); return 0;
}
