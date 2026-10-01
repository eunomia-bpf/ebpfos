// SPDX-License-Identifier: MIT
/* Select the plain receive path for the bounded veth component oracle. */
#include <linux/ethtool.h>
#include <linux/sockios.h>
#include <net/if.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

int main(int argc, char **argv)
{
	struct ethtool_value setting = { .cmd = ETHTOOL_SGRO, .data = 0 };
	struct ifreq request = { .ifr_data = (char *)&setting };
	int sock, result;

	if (argc != 2 || strlen(argv[1]) >= IFNAMSIZ)
		return 2;
	strcpy(request.ifr_name, argv[1]);
	sock = socket(AF_INET, SOCK_DGRAM, 0);
	if (sock < 0)
		return 1;
	result = ioctl(sock, SIOCETHTOOL, &request);
	if (result)
		perror("ETHTOOL_SGRO");
	close(sock);
	return result ? 1 : 0;
}
