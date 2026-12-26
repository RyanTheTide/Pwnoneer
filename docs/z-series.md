# Z-series firmware reconnaissance

This is an offline format comparison, not an installer profile. The released
WS01 path has not been shown to run on any Z-series receiver.

## Official packages inspected

| Model | Pioneer AU package | Firmware | Container | Local package SHA-256 |
| --- | --- | --- | --- | --- |
| DMH-Z6350BT | [download](https://www.pioneer.com.au/wp-content/uploads/2020/01/DMH-Z6350BT-Ver-3.09.zip) | 3.09 | `DMH-Z6350BT_CS.avh`, `20MD` | `2de1999b9e0b8d8b6b338c5970aa41d7297761dfb4385a5cb09ccd380445867a` |
| DMH-ZF9350BT | [download](https://www.pioneer.com.au/wp-content/uploads/2020/01/DMH-ZF9350BT-Ver.-3.09.zip) | 3.09 | `DMH-ZF9350BT.avh`, `20MD` | `583af36fa3d5c3cc911336276837b43b19f3a63ee5f8c17fcee91e314dbeb647` |
| DMH-ZF7650BT | [download](https://www.pioneer.com.au/wp-content/uploads/2024/07/DMH-ZF7650BT_ES-3.02.zip) | 3.02 | `.avh` ZIP containing `PROGRAM.DAT` and `SYSTEM.DAT`, both `24MD` | `61103defc45939f13a12098f45cf1ee5717571d1f5d4b099a1fb83efe54ecf50` |

All three outer ZIPs passed a CRC check. The `20MD` headers identify the
Z6350 as `KM837/XNCS` and the ZF9350 as `KM951/XNGS`. Their `.avh` files are
both 283,795,504 bytes. Only 268 bytes differ, all at offsets 25–511. The
entire byte sequence from offset 512 through end of file is **identical**:

`SHA-256(AVH[512:]) = d02d247b8347010d04d2d08626b7d5104aea4deaeddf92b544d740d73ed3fd17`

This makes the Z6350BT and ZF9350BT a strong shared-payload pair at version
3.09. It does not establish that either installed receiver has the same
version, that the payload is executable as-is, or that its CarPlay entry is
vulnerable. The differing first 512 bytes include model and region data; their
remaining role is not yet established. Do not interchange the model updates.

The ZF7650BT `.avh` is a ZIP containing a 225,039,152-byte `PROGRAM.DAT` and
a 297,280-byte `SYSTEM.DAT`. Its `24MD` program header identifies
`DMH-ZF7650BT/XNES` and `KB083/XNES`. The system header identifies
`DMH-SF900` in the same family. This is a separate container lineage from the
Z6350BT/ZF9350BT pair.

The large payload areas have near-8-bit-per-byte entropy. Bounded scans found
no raw ELF, SquashFS, or plaintext CarPlay/AirPlay strings. That is consistent
with a wrapped compressed or encrypted image, but does not identify the
algorithm. The Gemini `CUST_PIO.BIN` extraction and QEMU work cannot simply
be applied to these files.

## Port gates

1. Identify the `20MD`/`24MD` updater format and obtain executable filesystem
   bytes from a lawful, reproducible source. Keep vendor firmware out of this
   repository.
2. Pin the exact installed version, CarPlay implementation and transport for
   each model. Wireless CarPlay availability alone is not evidence of the
   Gemini RTSP listener or entry bug.
3. Reproduce a model-specific entry in an isolated guest, then identify a
   writable boot path and a reversible physical recovery method.
4. Only after physical validation, add an exact-build installer profile.

The shared 3.09 payload means the first two models can share *analysis* once
the container is decoded; the ZF7650BT needs its own extraction work.

## Related public work

[Independent DMH-WT8600NEX format research](https://github.com/mrmees/openauto-pro-community/blob/master/docs/pioneer-dmh-firmware-analysis.md)
describes the same `20MD` header, 256-byte model-specific block at offset
`0x100`, and shared opaque payload starting at `0x200` for a different trio
of Pioneer receivers. This supports the layout interpretation. Its
encryption, signing, SoC and OS conclusions have not been verified for these
Z packages. [Older AVH/AVIC firmware tools](https://github.com/LennartF22/pioneer-firmware)
target a different package and hardware generation, so they are reference
material rather than a Z-series unpacker.
