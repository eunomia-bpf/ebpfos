// SPDX-License-Identifier: GPL-2.0-only
// Ordinary termios client. Drivers may normalize speeds; compare readbacks.
#include <fcntl.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <termios.h>
#include <unistd.h>

int main(void)
{
    const speed_t rates[] = {B9600, B19200, B38400, B57600, B115200,
                             B38400, B19200, B115200};
    struct {unsigned requested, input, output;} results[32];
    struct termios saved, setting, actual;
    int saved_carrier, restored_carrier, carrier_results[32];
    int fd = open("/dev/ttyS0", O_RDWR | O_NOCTTY | O_CLOEXEC), rc = 0;
    if (fd < 0 || tcgetattr(fd, &saved) ||
        ioctl(fd, TIOCGSOFTCAR, &saved_carrier)) return 1;
    for (unsigned i = 0; i < 32; ++i) {
        setting = saved;
        if (cfsetispeed(&setting, rates[i % 8]) || cfsetospeed(&setting, rates[i % 8]) ||
            tcsetattr(fd, TCSANOW, &setting) || tcgetattr(fd, &actual)) {rc = 2; break;}
        results[i].requested = rates[i % 8];
        results[i].input = cfgetispeed(&actual);
        results[i].output = cfgetospeed(&actual);
    }
    if (tcsetattr(fd, TCSANOW, &saved) || tcgetattr(fd, &actual) ||
        cfgetospeed(&actual) != cfgetospeed(&saved)) rc = 3;
    for (unsigned i = 0; !rc && i < 32; ++i) {
        int carrier = i & 1;
        if (ioctl(fd, TIOCSSOFTCAR, &carrier) ||
            ioctl(fd, TIOCGSOFTCAR, &carrier_results[i]) ||
            carrier_results[i] != carrier) rc = 5;
    }
    if (ioctl(fd, TIOCSSOFTCAR, &saved_carrier) ||
        ioctl(fd, TIOCGSOFTCAR, &restored_carrier) ||
        restored_carrier != saved_carrier) rc = 6;
    if (close(fd)) rc = 4;
    if (rc) return rc;
    for (unsigned i = 0; i < 32; ++i)
        printf("%u,%u,%u:%u,1\n", i, results[i].requested, results[i].input, results[i].output);
    for (unsigned i = 0; i < 32; ++i)
        printf("carrier,%u,%d\n", i, carrier_results[i]);
    printf("carrier-restored,%d\n", saved_carrier);
    return 0;
}
