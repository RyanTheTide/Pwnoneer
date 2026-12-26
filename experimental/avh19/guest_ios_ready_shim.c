/* Guest-only AVH19 authenticated-state simulation. Never use on a receiver. */
extern int pthread_create(unsigned long *, const void *, void *(*)(void *), void *);
extern unsigned int sleep(unsigned int);
extern int open(const char *, int, ...);
extern long write(int, const void *, unsigned long);
extern int close(int);

extern void **ios_self(void) __asm__("_ZN7android6IOSMgr4selfEv");
extern void ios_set_status(void *, int, int, void *)
    __asm__("_ZN7android6IOSMgr15setDeviceStatusENS_8DEV_MODEENS_10DEV_STATUSEP16_iap_device_info");
extern int ios_get_status(void *, int)
    __asm__("_ZNK7android6IOSMgr15getDeviceStatusENS_8DEV_MODEE");

#ifndef GUEST_DELAY_SECONDS
#define GUEST_DELAY_SECONDS 14
#endif

static void marker(const char *message, unsigned long count) {
    int fd = open("/data/iap2-gate.log", 1 | 64 | 1024, 0600);
    if (fd >= 0) {
        write(fd, message, count);
        close(fd);
    }
}

static void *send_event(void *unused) {
    (void)unused;
    sleep(GUEST_DELAY_SECONDS);
    marker("shim-start\n", 11);
    void **slot = ios_self();
    if (slot && *slot) {
        unsigned char info[6] = {0, 2, 0, 2, 0, 0};
        unsigned char *manager = (unsigned char *)*slot;
        void *client = *(void **)(manager + 0x794);
        marker("manager-found\n", 14);
        marker(client ? "client-present\n" : "client-missing\n", 15);
        marker(manager[0xd6b] ? "client-valid\n" : "client-invalid\n",
               manager[0xd6b] ? 13 : 15);
        int before = ios_get_status(*slot, 2);
        marker(before == 1 ? "status-already-1\n" : "status-not-1\n",
               before == 1 ? 17 : 13);
        unsigned int *flags = (unsigned int *)(manager + 0x163c);
        marker((*flags & 0x200000) ? "dio-notify-included\n" :
               "dio-notify-excluded\n", sizeof("dio-notify-excluded\n") - 1);
        *flags |= 0x200000;
        marker("ready-bit-set\n", sizeof("ready-bit-set\n") - 1);
        ios_set_status(*slot, 2, 1, info);
        marker("status-returned\n", 16);
        int after = ios_get_status(*slot, 2);
        marker(after == 1 ? "status-now-1\n" : "status-still-not-1\n",
               after == 1 ? 13 : 19);
    } else {
        marker("manager-missing\n", 16);
    }
    return 0;
}

__attribute__((constructor)) static void setup(void) {
    unsigned long thread = 0;
    marker("shim-loaded\n", 12);
    pthread_create(&thread, 0, send_event, 0);
}
