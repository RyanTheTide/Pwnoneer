/* Isolated ARM guest only: check the exact AirPlay AES output-length boundary. */
extern int open(const char *, int, ...);
extern long write(int, const void *, unsigned long);
extern int close(int);
extern int AES_CTR_Init(void *, const void *, const void *);
extern int MFiSAP_Decrypt(void *, const void *, unsigned long, void *);

static void marker(const char *text, unsigned long length) {
    int fd = open("/data/aes-boundary.log", 1 | 64 | 1024, 0600);
    if (fd >= 0) {
        write(fd, text, length);
        close(fd);
    }
}

struct frame {
    unsigned char output[16];
    unsigned char guard[16];
};

static int guard_intact(const struct frame *frame) {
    for (unsigned int i = 0; i < sizeof(frame->guard); ++i) {
        if (frame->guard[i] != 0xa5)
            return 0;
    }
    return 1;
}

static int only_first_guard_byte_changed(const struct frame *frame) {
    if (frame->guard[0] == 0xa5)
        return 0;
    for (unsigned int i = 1; i < sizeof(frame->guard); ++i) {
        if (frame->guard[i] != 0xa5)
            return 0;
    }
    return 1;
}

__attribute__((constructor)) static void probe(void) {
    unsigned char context[0x2c + 0x118 + 16];
    unsigned char key[16] = {0};
    unsigned char iv[16] = {0};
    unsigned char input[32] = {0};
    struct frame frame;
    for (unsigned int i = 0; i < sizeof(context); ++i)
        context[i] = 0;
    for (unsigned int i = 0; i < sizeof(frame); ++i)
        ((unsigned char *)&frame)[i] = 0xa5;
    context[0] = 4;
    marker("aes-probe-loaded\n", sizeof("aes-probe-loaded\n") - 1);
    if (AES_CTR_Init(context + 0x2c, key, iv) != 0) {
        marker("aes-init-failed\n", sizeof("aes-init-failed\n") - 1);
        return;
    }
    if (MFiSAP_Decrypt(context, input, 16, frame.output) != 0) {
        marker("aes-control-failed\n", sizeof("aes-control-failed\n") - 1);
        return;
    }
    if (guard_intact(&frame))
        marker("aes-control-guard-intact\n", sizeof("aes-control-guard-intact\n") - 1);
    else
        marker("aes-control-guard-changed\n", sizeof("aes-control-guard-changed\n") - 1);
    if (MFiSAP_Decrypt(context, input, 17, frame.output) != 0) {
        marker("aes-17-failed\n", sizeof("aes-17-failed\n") - 1);
        return;
    }
    if (only_first_guard_byte_changed(&frame))
        marker("aes-17-first-guard-changed\n", sizeof("aes-17-first-guard-changed\n") - 1);
    else
        marker("aes-17-guard-result-other\n", sizeof("aes-17-guard-result-other\n") - 1);
    for (unsigned int i = 0; i < sizeof(frame.guard); ++i)
        frame.guard[i] = 0xa5;
    if (MFiSAP_Decrypt(context, input, 32, frame.output) != 0) {
        marker("aes-long-failed\n", sizeof("aes-long-failed\n") - 1);
        return;
    }
    if (guard_intact(&frame))
        marker("aes-long-guard-intact\n", sizeof("aes-long-guard-intact\n") - 1);
    else
        marker("aes-long-guard-changed\n", sizeof("aes-long-guard-changed\n") - 1);
}
