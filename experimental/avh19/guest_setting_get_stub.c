/* Guest-only AVH19 wireless setup response. Never use on a receiver. */
extern int open(const char *, int, ...);
extern long write(int, const void *, unsigned long);
extern int close(int);

static volatile int recorded;

int guest_get_setup(void *client, int *enabled, int *type)
    __asm__("_ZN7android19SettingServerClient22getSmartphoneSetupTypeERiS1_");
int guest_get_setup(void *client, int *enabled, int *type) {
    (void)client;
    if (enabled) *enabled = 1;
    if (type) *type = 2;
    if (!recorded) {
        recorded = 1;
        int fd = open("/data/guest-setting-get.log", 1 | 64 | 1024, 0600);
        if (fd >= 0) {
            write(fd, "setup-get-stub-called\n", 22);
            close(fd);
        }
    }
    return 0;
}
