/* Isolated ARM guest only: normal MFi auth then one bounded SETUP control. */
#include <arpa/inet.h>
#include <netinet/in.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>

static int send_all(int fd, const void *data, size_t length) {
    const uint8_t *bytes = data;
    while (length) {
        ssize_t sent = send(fd, bytes, length, 0);
        if (sent <= 0)
            return -1;
        bytes += sent;
        length -= (size_t)sent;
    }
    return 0;
}

static int read_response(int fd, const char *label) {
    char header[2048];
    size_t used = 0;
    while (used < sizeof(header) - 1) {
        ssize_t received = recv(fd, header + used, 1, 0);
        if (received != 1)
            return -1;
        ++used;
        if (used >= 4 && !memcmp(header + used - 4, "\r\n\r\n", 4))
            break;
    }
    if (used >= sizeof(header) - 1)
        return -1;
    header[used] = 0;
    unsigned int status = 0;
    if (sscanf(header, "RTSP/1.0 %u", &status) != 1)
        return -1;
    printf("%s_STATUS_%u\n", label, status);
    size_t body_bytes = 0;
    char *line = strstr(header, "\r\n");
    while (line && line < header + used - 2) {
        line += 2;
        if (line[0] == '\r' && line[1] == '\n')
            break;
        if (!strncasecmp(line, "Content-Length:", 15))
            body_bytes = (size_t)strtoul(line + 15, 0, 10);
        line = strstr(line, "\r\n");
    }
    if (body_bytes > 8192)
        return -1;
    char discard[256];
    while (body_bytes) {
        size_t amount = body_bytes < sizeof(discard) ? body_bytes : sizeof(discard);
        ssize_t received = recv(fd, discard, amount, 0);
        if (received <= 0)
            return -1;
        body_bytes -= (size_t)received;
    }
    return (int)status;
}

int main(int argc, char **argv) {
    if (argc != 2)
        return 2;
    FILE *input = fopen(argv[1], "rb");
    if (!input)
        return 2;
    uint8_t plist[4096];
    size_t plist_bytes = fread(plist, 1, sizeof(plist), input);
    fclose(input);
    if (!plist_bytes || plist_bytes == sizeof(plist))
        return 2;
    static const char auth_header[] =
        "POST /auth-setup RTSP/1.0\r\nCSeq: 2\r\n"
        "Content-Type: application/octet-stream\r\nContent-Length: 33\r\n\r\n";
    uint8_t auth_body[33] = {1, 9};
    struct sockaddr_in destination = {0};
    struct timeval timeout = {.tv_sec = 3};
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0)
        return 2;
    destination.sin_family = AF_INET;
    destination.sin_port = htons(7000);
    destination.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof(timeout));
    if (connect(fd, (struct sockaddr *)&destination, sizeof(destination)) ||
            send_all(fd, auth_header, sizeof(auth_header) - 1) ||
            send_all(fd, auth_body, sizeof(auth_body))) {
        puts("AUTH_SEND_FAILED");
        close(fd);
        return 1;
    }
    puts("AUTH_CLIENT_SENT_BODY_33");
    int auth_status = read_response(fd, "AUTH");
    if (auth_status != 200) {
        puts("AUTH_NOT_READY_FOR_SETUP");
        close(fd);
        return 1;
    }
    char setup_header[256];
    int header_bytes = snprintf(setup_header, sizeof(setup_header),
        "SETUP rtsp://0.0.0.0 RTSP/1.0\r\nCSeq: 3\r\n"
        "Content-Type: application/x-apple-binary-plist\r\n"
        "Content-Length: %zu\r\n\r\n", plist_bytes);
    if (header_bytes <= 0 || (size_t)header_bytes >= sizeof(setup_header) ||
            send_all(fd, setup_header, (size_t)header_bytes) ||
            send_all(fd, plist, plist_bytes)) {
        puts("SETUP_SEND_FAILED");
        close(fd);
        return 1;
    }
    printf("SETUP_BODY_BYTES_%zu\n", plist_bytes);
    int setup_status = read_response(fd, "SETUP");
    if (setup_status < 0)
        puts("SETUP_NO_RESPONSE");
    close(fd);
    return 0;
}
