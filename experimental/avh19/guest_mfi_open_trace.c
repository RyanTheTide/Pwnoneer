/* Guest-only trace of attempts to open the absent MFi I2C device. */
#include <stdarg.h>

extern int __open(const char *, int, int);
extern long write(int, const void *, unsigned long);
extern int close(int);

static int is_mfi_path(const char *path) {
    static const char target[] = "/dev/i2c-1";
    unsigned int i = 0;
    if (!path)
        return 0;
    while (target[i] && path[i] == target[i])
        ++i;
    return target[i] == 0 && path[i] == 0;
}

int open(const char *path, int flags, ...) {
    int mode = 0;
    if (flags & 0100) {
        va_list arguments;
        va_start(arguments, flags);
        mode = va_arg(arguments, int);
        va_end(arguments);
    }
    int result = __open(path, flags, mode);
    if (is_mfi_path(path)) {
        int log = __open("/data/mfi-open-trace.log", 1 | 64 | 1024, 0600);
        if (log >= 0) {
            if (result < 0)
                write(log, "mfi-i2c-open-failed\n", sizeof("mfi-i2c-open-failed\n") - 1);
            else
                write(log, "mfi-i2c-opened\n", sizeof("mfi-i2c-opened\n") - 1);
            close(log);
        }
    }
    return result;
}
