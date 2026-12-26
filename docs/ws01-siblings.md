# WS01 sibling leads: W2700NEX, W2770NEX and DA360DAB

These are **lineage leads**, not installer profiles or ARM proofs for the
named receivers. Their installed CarPlay binaries have not been obtained.

## What is independently documented

- [Pioneer's FCC product-equality declaration](https://fcc.report/FCC-ID/AJDK118/5491417.pdf)
  says the DMH-W2700NEX and DMH-W2770NEX have the same hardware/software;
  the W2770NEX includes a remote control.
- The [AJDK118 Wi-Fi test report](https://device.report/m/0e515599f7f97287e86f80fabf4b5efa2e06f68d0f78bc614c2fe92891bf93ba)
  records `PIO_WS01_0.1.10` for the tested W2700NEX/W2770NEX sample.
  That is a 2021 test build, **not** a readback of a retail unit's current
  firmware. It connects the pair to the WS01 naming line.
- [Pioneer USA](https://usa.pioneer/products/dmh-w2770nex) lists wireless
  CarPlay for W2770NEX. Its [support index](https://support.usa.pioneer/portal/en/kb/receivers/multimedia-digital-media-receiver)
  lists manuals for W2700NEX/W2770NEX but no update ZIP for the pair.
- A [community platform inventory](https://4pda.to/forum/index.php?showtopic=908197&st=200)
  names DMH-A5450BT regional variants, W2700NEX, W2770NEX and
  SPH-DA360DAB together. This is useful corroboration, not a binary hash.
  [Pioneer Europe](https://pioneer-car.eu/sph-da360dab/sph-da360dab)
  lists wireless CarPlay for DA360DAB but no firmware download on its
  current product page.

The A5450BT `PIO_WS01_3.0.04` ARM/physical result cannot be transferred
from a WS01 name or shared hardware alone. To advance either NEX model or
DA360DAB, obtain an authorized exact firmware image or read-only installed
binary readback, hash the CarPlay server/plugin and boot loader, then run
normal and faulting controls in a fresh ARM guest. Physical storage and
recovery checks remain separate before an installer profile.
