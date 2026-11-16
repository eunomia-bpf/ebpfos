/* Drain one tracefs CPU pipe without depending on a global waiter wakeup. */
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    if (argc != 4) return 2;
    int input = open(argv[1], O_RDONLY | O_NONBLOCK);
    int enabled = open(argv[2], O_RDONLY);
    int rc = input < 0 || enabled < 0 ? 1 : 0;
    char buffer[65536];
    while (!rc) {
        ssize_t size = read(input, buffer, sizeof(buffer));
        if (size > 0) {
            ssize_t offset = 0;
            while (offset < size) {
                ssize_t written = write(STDOUT_FILENO, buffer + offset, size - offset);
                if (written < 0 && errno == EINTR) continue;
                if (written <= 0) {rc = 1; break;}
                offset += written;
            }
            continue;
        }
        if (size == 0) break;
        if (errno == EINTR) continue;
        if (errno != EAGAIN) {rc = 1; break;}
        char state;
        if (pread(enabled, &state, 1, 0) != 1) {rc = 1; break;}
        if (state == '0') break;
        struct pollfd wait = {.fd = input, .events = POLLIN};
        if (poll(&wait, 1, 20) < 0 && errno != EINTR) {rc = 1; break;}
    }
    if (input >= 0) close(input);
    if (enabled >= 0) close(enabled);
    FILE *status = fopen(argv[3], "w");
    if (!status) return 1;
    if (fprintf(status, "%d\n", rc) < 0 || fclose(status)) return 1;
    return rc;
}
