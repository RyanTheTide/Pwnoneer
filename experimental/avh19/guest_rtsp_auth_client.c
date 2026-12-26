/* Isolated ARM guest only: send one ordinary 33-byte /auth-setup request. */
#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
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

int main(void) {
    static const char headers[] =
        "POST /auth-setup RTSP/1.0\r\n"
        "CSeq: 2\r\n"
        "Content-Type: application/octet-stream\r\n"
        "Content-Length: 33\r\n"
        "\r\n";
    uint8_t body[33] = {1, 9};
    struct sockaddr_in destination = {0};
    struct timeval timeout = {.tv_sec = 3};
    char response[512];
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) {
        puts("AUTH_CLIENT_SOCKET_FAILED");
        return 1;
    }
    destination.sin_family = AF_INET;
    destination.sin_port = htons(7000);
    destination.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof(timeout));
    if (connect(fd, (struct sockaddr *)&destination, sizeof(destination)) != 0) {
        puts("AUTH_CLIENT_CONNECT_FAILED");
        close(fd);
        return 1;
    }
    if (send_all(fd, headers, sizeof(headers) - 1) ||
            send_all(fd, body, sizeof(body))) {
        puts("AUTH_CLIENT_SEND_FAILED");
        close(fd);
        return 1;
    }
    puts("AUTH_CLIENT_SENT_BODY_33");
    ssize_t count = recv(fd, response, sizeof(response), 0);
    if (count <= 0) {
        puts("AUTH_CLIENT_NO_RESPONSE");
        close(fd);
        return 1;
    }
    char *line_end = memchr(response, '\n', (size_t)count);
    size_t line_length = line_end ? (size_t)(line_end - response) : (size_t)count;
    while (line_length && response[line_length - 1] == '\r')
        --line_length;
    if (line_length > 120)
        line_length = 120;
    fwrite(response, 1, line_length, stdout);
    putchar('\n');
    close(fd);
    return 0;
}
