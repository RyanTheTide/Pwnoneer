/* Synthetic MFi I2C responses inside the disposable ARM guest only. */
#include <stdarg.h>

extern int __open(const char *, int, int);
extern long syscall(long, ...);

static int mfi_fd = -1;
static unsigned char last_command;

static int is_mfi_path(const char *path) {
    static const char target[] = "/dev/i2c-1";
    unsigned int i = 0;
    if (!path)
        return 0;
    while (target[i] && path[i] == target[i])
        ++i;
    return target[i] == 0 && path[i] == 0;
}

static void trace(const char *message, unsigned long length) {
    int fd = __open("/data/mfi-model.log", 1 | 64 | 1024, 0600);
    if (fd >= 0) {
        syscall(4, fd, message, length);
        syscall(6, fd);
    }
}

int open(const char *path, int flags, ...) {
    int mode = 0;
    if (flags & 0100) {
        va_list arguments;
        va_start(arguments, flags);
        mode = va_arg(arguments, int);
        va_end(arguments);
    }
    if (is_mfi_path(path)) {
        mfi_fd = __open("/dev/null", 2, 0);
        trace("mfi-fake-open\n", sizeof("mfi-fake-open\n") - 1);
        return mfi_fd;
    }
    return __open(path, flags, mode);
}

int ioctl(int fd, unsigned long request, ...) {
    va_list arguments;
    va_start(arguments, request);
    void *argument = va_arg(arguments, void *);
    va_end(arguments);
    if (fd == mfi_fd && request == 0x703) {
        trace("mfi-slave-selected\n", sizeof("mfi-slave-selected\n") - 1);
        return 0;
    }
    return (int)syscall(54, fd, request, argument);
}

long write(int fd, const void *buffer, unsigned long length) {
    if (fd == mfi_fd) {
        if (length) {
            last_command = ((const unsigned char *)buffer)[0];
            char message[] = "mfi-command-00\n";
            static const char digits[] = "0123456789abcdef";
            message[12] = digits[last_command >> 4];
            message[13] = digits[last_command & 15];
            trace(message, sizeof(message) - 1);
        }
        return (long)length;
    }
    return syscall(4, fd, buffer, length);
}

long read(int fd, void *buffer, unsigned long length) {
    if (fd == mfi_fd) {
        unsigned char *bytes = buffer;
        for (unsigned long i = 0; i < length; ++i)
            bytes[i] = 0;
        if ((last_command == 0x11 || last_command == 0x30) && length >= 2)
            bytes[1] = 0x20;
        if (last_command == 0x12 || last_command == 0x31) {
            for (unsigned long i = 0; i < length; ++i)
                bytes[i] = last_command == 0x12 ? 0x24 : 0x42;
        }
        trace("mfi-fake-read\n", sizeof("mfi-fake-read\n") - 1);
        return (long)length;
    }
    return syscall(3, fd, buffer, length);
}

int close(int fd) {
    if (fd == mfi_fd) {
        trace("mfi-fake-close\n", sizeof("mfi-fake-close\n") - 1);
        mfi_fd = -1;
    }
    return (int)syscall(6, fd);
}
