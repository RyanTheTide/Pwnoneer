/* Guest-only AVH19 DIO trace and synthetic Bluetooth address. */
extern int open(const char *, int, ...);
extern long write(int, const void *, unsigned long);
extern int close(int);
extern void *dlopen(const char *, int);
extern void *dlsym(void *, const char *);

static void marker(const char *text, unsigned long length) {
    int fd = open("/data/dio-instantiate.log", 1 | 64 | 1024, 0600);
    if (fd >= 0) {
        write(fd, text, length);
        close(fd);
    }
}

void *trace_instantiate(void *out)
    __asm__("_ZN7android10DIOService11instantiateEv");
void *trace_instantiate(void *out) {
    typedef void *(*original_type)(void *);
    marker("instantiate-enter\n", 18);
    void *library = dlopen("/system/lib/libdioserver.so", 2);
    original_type original = library ? (original_type)dlsym(library,
        "_ZN7android10DIOService11instantiateEv") : 0;
    if (!original || (void *)original == (void *)trace_instantiate) {
        marker("instantiate-unresolved\n", 23);
        return out;
    }
    marker("instantiate-resolved\n", 21);
    void *result = original(out);
    marker("instantiate-returned\n", 21);
    typedef void *(*manager_type)(void *);
    manager_type get_manager = (manager_type)dlsym(library,
        "_ZN7android10DIOManager11GetInstanceERKNS_2spINS_10DIOServiceEEE");
    void *manager = get_manager ? get_manager(out) : 0;
    if (manager) {
        const char address[] = "02:00:00:00:00:01";
        char *target = (char *)manager + 0x34;
        for (unsigned int i = 0; i < sizeof(address); ++i)
            target[i] = address[i];
        int fd = open("/data/guest-bt-seed.log", 1 | 64 | 1024, 0600);
        if (fd >= 0) {
            write(fd, "guest-bt-seeded\n", 16);
            close(fd);
        }
    }
    return result;
}
