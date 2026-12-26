/* Guest-only model of the Sunplus product-check MMIO page. The stock
 * CarPlay ELF and its embedded DSO are unmodified. */
extern void *dlsym(void *, const char *);
extern long write(int, const void *, unsigned);
#define RTLD_NEXT ((void *)-1)
#define MAP_PRIVATE 2
#define MAP_ANONYMOUS 0x20

typedef void *(*mmap64_fn)(void *, unsigned, int, int, int, long long);

void *mmap64(void *addr, unsigned length, int prot, int flags, int fd,
             long long offset) {
    static mmap64_fn next;
    if (!next) next = (mmap64_fn)dlsym(RTLD_NEXT, "mmap64");
    if (!next) return (void *)-1;
    if (length == 0x15e000u && offset == 0x9c000000LL) {
        void *p = next(0, length, 3, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (p != (void *)-1) {
            *(volatile unsigned *)p = 0x631u;
            write(2, "CP_MMIO_MODELED_TEST_CHIP\n", 26);
        }
        return p;
    }
    return next(addr, length, prot, flags, fd, offset);
}
