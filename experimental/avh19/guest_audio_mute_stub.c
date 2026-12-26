/* Guest-only emulation aid for a missing audio device. Never use on a receiver. */
extern int open(const char *, int, ...);
extern long write(int, const void *, unsigned long);
extern int close(int);

static volatile int recorded;

int guest_audio_mute(void *audio_track, int muted)
    __asm__("_ZN7android10AudioTrack4muteEb");
int guest_audio_mute(void *audio_track, int muted) {
    (void)audio_track;
    (void)muted;
    if (!recorded) {
        recorded = 1;
        int fd = open("/data/audio-mute-stub.log", 1 | 64 | 1024, 0600);
        if (fd >= 0) {
            write(fd, "mute-stub-called\n", 17);
            close(fd);
        }
    }
    return 0;
}
