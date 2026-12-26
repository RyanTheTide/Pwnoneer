/* Guest-only AVH19 DIO instantiate call/return trace. Never use on a receiver. */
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
    return result;
}
