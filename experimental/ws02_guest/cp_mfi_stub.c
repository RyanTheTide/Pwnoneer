/* Guest-only model for the two stock AppleAuthClient methods that the
 * unmodified CarPlay server calls through its PLT while serving auth-setup.
 * Fixed bytes are test fixtures, not an MFi certificate or real signature.
 */
extern long write(int, const void *, unsigned);

static void log_line(const char *s, unsigned n) { write(2, s, n); }

__attribute__((constructor)) static void guest_model_loaded(void) {
    log_line("CP_MFI_SHIM_LOADED\n", 19);
}

int guest_cert(void *self, unsigned char *dst, unsigned int capacity)
    __asm__("_ZN9accessory15AppleAuthClient14getCertificateEPhj");
int guest_cert(void *self, unsigned char *dst, unsigned int capacity) {
    (void)self;
    log_line("CP_MFI_CERT_CALL\n", 17);
    if (!dst || capacity < 32) {
        log_line("CP_MFI_CERT_CAP_FAIL\n", 21);
        return -1;
    }
    for (unsigned i = 0; i < 32; i++) dst[i] = 0x11;
    log_line("CP_MFI_CERT_32\n", 15);
    return 32;
}

int guest_sign(void *self, unsigned char *challenge, unsigned int challenge_len,
               unsigned char *dst, unsigned int capacity)
    __asm__("_ZN9accessory15AppleAuthClient15createSignatureEPhjS1_j");
int guest_sign(void *self, unsigned char *challenge, unsigned int challenge_len,
               unsigned char *dst, unsigned int capacity) {
    (void)self; (void)challenge;
    log_line("CP_MFI_SIGN_CALL\n", 17);
    if (!dst || !challenge_len || capacity < 64) {
        log_line("CP_MFI_SIGN_CAP_FAIL\n", 21);
        return -1;
    }
    for (unsigned i = 0; i < 64; i++) dst[i] = 0x22;
    log_line("CP_MFI_SIGN_64\n", 15);
    return 64;
}
