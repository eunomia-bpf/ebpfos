/* Open a TCP socket and ask it how much is readable, repeatedly.
 *
 * `tcp_ioctl` serves SIOCINQ (== FIONREAD) on a TCP socket, and nothing in
 * the unmodified BusyBox workload issues it, so a version published for that
 * function was bound and never executed. This client makes the call the
 * function exists for: connect to the loopback server, write a little, ask for
 * the readable count, read it out.
 *
 *   tcp-inq SERVER-ADDRESS PORT REQUESTS
 */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <linux/sockios.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

int main(int argc, char **argv) {
	if (argc != 4) {
		fprintf(stderr, "usage: tcp-inq ADDRESS PORT REQUESTS\n");
		return 2;
	}
	struct sockaddr_in address = {.sin_family = AF_INET,
				      .sin_port = htons(atoi(argv[2]))};
	if (inet_pton(AF_INET, argv[1], &address.sin_addr) != 1) {
		fprintf(stderr, "bad address %s\n", argv[1]);
		return 2;
	}
	int sock = socket(AF_INET, SOCK_STREAM, 0);
	if (sock < 0) { perror("socket"); return 1; }
	/* The server may not be listening yet. */
	for (int attempt = 0; attempt < 50; ++attempt) {
		if (!connect(sock, (struct sockaddr *)&address, sizeof address)) break;
		if (attempt == 49) { perror("connect"); return 1; }
		usleep(100000);
	}
	int requests = atoi(argv[3]);
	char buffer[64] = {0};
	for (int n = 0; n < requests; ++n) {
		/* Ask before reading: this is the ioctl under test. */
		int readable = 0;
		if (ioctl(sock, FIONREAD, &readable) < 0) { perror("FIONREAD"); return 1; }
		(void)readable;
		if (write(sock, buffer, sizeof buffer) != sizeof buffer) {
			perror("write");
			return 1;
		}
		if (ioctl(sock, FIONREAD, &readable) < 0) { perror("FIONREAD"); return 1; }
		(void)read(sock, buffer, sizeof buffer);
		/* SIOCOUTQ and SIOCOUTQNSD, the other two commands the function serves. */
		int queued = 0;
		(void)ioctl(sock, SIOCOUTQ, &queued);
		(void)ioctl(sock, SIOCOUTQNSD, &queued);
	}
	close(sock);
	printf("tcp-inq,%d\n", requests);
	return 0;
}