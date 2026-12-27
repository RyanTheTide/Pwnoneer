# Z-series firmware reconnaissance

This is an offline format comparison, not an installer profile. The released
WS01 path has not been shown to run on any Z-series receiver.
The similarly named [AVIC-Z930DAB 1.06](avic20-offline.md) belongs to
the separate, extractable `AVIC20` generation; its ARM RTSP response result
and byte-identical [European Zx30 update package](avic20-offline.md)
do not decode the encrypted `20MD`/`23MD`/`24MD` packages below.

## Vendor updates and archived package inspected

| Model | Package source | Firmware | Container | SHA-256 (ZIP unless program stated) |
| --- | --- | --- | --- | --- |
| DMH-Z6350BT | [download](https://www.pioneer.com.au/wp-content/uploads/2020/01/DMH-Z6350BT-Ver-3.09.zip) | 3.09 | `DMH-Z6350BT_CS.avh`, `20MD` | `2de1999b9e0b8d8b6b338c5970aa41d7297761dfb4385a5cb09ccd380445867a` |
| DMH-WT7600NEX | [Pioneer OTA index](https://firmware.pofmobilethings.com/version/SummaryInfo.json) | 3.09 | Reconstructed `DMH-WT7600NEX.avh`, `20MD` | Program SHA-256 `d14a802d8923446df46d2b6968a27246f030c0230c26d12364a66bc7533887e7` |
| DMH-WT7600NEX | [archived 3.05 mirror](https://www.touslesdrivers.com/index.php?v_code=77807&v_langue=en&v_page=23) and [Pioneer update instructions](https://www.pioneerelectronics.ca/StaticFiles/PUSA/Car_Electronics/Firmware%20Update%20Files/2024%20DMH/AV%20Receiver_Update_Instruction_OTA3.05.03-04-24.pdf) | 3.05 | `DMH-WT7600NEX.avh`, `20MD`/`KM950/XNUC` | `1428fd36ee425c14b6dfe3ade406088e421860b111d80442da00d13b38424cfb` |
| DMH-Z6350BT | [Pioneer India 3.05 download](https://pioneer-india.in/download-center/349/dmh-z6350bt-firmware-update-ver-305/) | 3.05 | direct `DMH-Z6350BT.avh`, `20MD`/`KM837/XNGS` | `19a228bb1ab38a8527313e63a03386d645d43e7867749b7ae455343638b229c5` |
| DMH-Z6350BT | [Pioneer OTA `CS` 3.05 manifest](https://firmware.pofmobilethings.com/20avh2019/KM837/CS/03050100/a/DMH-Z6350BT.avh.CNF.json) | 3.05 | complete split `DMH-Z6350BT.avh`, `20MD`/`KM837/XNCS` | Program SHA-256 `6cf397ffec793850a3300cfa80f047b42d66fdc554e300d1c062f3ca8b075848` |
| DMH-Z6350BT | [Pioneer Europe download](https://pioneer03.s3.amazonaws.com/firmware/DMH-Z6350BT_FW_Ver300.ZIP) | 3.00 | `DMH-Z6350BT.avh`, `20MD` | `a571379abd82901c1a7ed678a7c35a8979e02d2fbbbf922e8f54c14b317b7037` |
| DMH-Z6350BT | [Pioneer India 2.01 download page](https://pioneer-india.in/download-center/324/dmh-z6350bt-firmware-update-ver-201/) | 2.01 | Drive-hosted `DMH-Z6350BT.avh`, `20MD` | `9c43eff0580ba06fb52f0bf60241a8d3ff95ce6cda7656ed7b9193eac61844b8` |
| DMH-WT7600NEX | [archived 2.01 mirror](https://www.touslesdrivers.com/index.php?v_code=70922&v_page=23) | 2.01 | ZIP containing `DMH-WT7600NEX.avh`, `20MD` | `ba8b3ffaef6bca72be345aeeca4cd9c4d172b17457ce36715177c73a5c1bc45f` |
| DMH-WT7600NEX | [archived 1.31 mirror](https://www.touslesdrivers.com/index.php?v_code=67552&v_page=23) | 1.31 | first 64 KiB only: ZIP member starts `20MD` | Prefix SHA-256 `e2dcd4a3366cde5196c08dbd05f7f31473e73b70b6961c938d2fec5b2e04c2a3` |
| DMH-Z6350BT | [Pioneer India 1.13 download page](https://pioneer-india.in/download-center/297/dmh-z6350bt-firmware-update-ver-113/) | 1.13 | Drive-hosted `DMH-Z6350BT.avh`, `20MD` | `fd23c549454e293de7037fa2ae0929a0a3142c1223d69e24358b4be99576d333` |
| DMH-ZF9350BT | [download](https://www.pioneer.com.au/wp-content/uploads/2020/01/DMH-ZF9350BT-Ver.-3.09.zip) | 3.09 | `DMH-ZF9350BT.avh`, `20MD` | `583af36fa3d5c3cc911336276837b43b19f3a63ee5f8c17fcee91e314dbeb647` |
| SPH-EVO64DAB | [Pioneer Europe download](https://pioneer03.s3.amazonaws.com/firmware/SPH-EVO64DAB_FW_Ver309.ZIP) | 3.09 | `SPH-EVO64DAB.avh`, `20MD` | `464413ce7eef046cb8ceb3e7a3c9e373e35b166e8a4ab8d787b7ce07744cd88b` |
| SPH-EVO93DAB | [Pioneer Europe 3.09 download](https://pioneer03.s3.amazonaws.com/firmware/SPH-EVO93DAB_FW_Ver309.ZIP) | 3.09 | `SPH-EVO93DAB.avh`, `20MD` | `a49004e98654c126bf6b9f8d035bc2affa7c2e2976baec56daa9f99651e935b3` |
| SPH-EVO93DAB | [Pioneer Europe 3.08 download](https://pioneer03.s3.amazonaws.com/firmware/SPH-EVO93DAB_FW_Ver308.ZIP) | 3.08 | `SPH-EVO93DAB.avh`, `20MD` | `e2df6a580b47d2e5987f6cb73b302603559d772aca5d28fc5c4c8737813d4dfe` |
| DMH-ZF7650BT | [download](https://www.pioneer.com.au/wp-content/uploads/2024/07/DMH-ZF7650BT_ES-3.02.zip) | 3.02 | `.avh` ZIP containing `PROGRAM.DAT` and `SYSTEM.DAT`, both `24MD` | `61103defc45939f13a12098f45cf1ee5717571d1f5d4b099a1fb83efe54ecf50` |
| DMH-WT6000NEX | [Pioneer US support](https://support.usa.pioneer/portal/en/kb/articles/dmh-wt6000nex) | 3.02 | `.avh` ZIP containing `24MD` program and system | `4fe9a41bf259040d23b137abb0f834c222231d272b4e64bedb6365742e5aafa8` |
| DMH-WT5000NEX | [Pioneer US support](https://support.usa.pioneer/portal/en/kb/articles/dmh-wt5000nex) | 3.02 | `.avh` ZIP containing `24MD` program and system | `b0cbf56fe58f80cc1c4af3ded72322d940ef3c9e9432e3e59948ac8e94c5e13e` |
| DMH-ZF7650BT / DMH-ZF9650BT XNES | [Pioneer India 1.03 download](https://pioneer-india.in/download-center/354/dmh-zf7650bt-firmware-update/) | 1.03 | direct `DMH-SF900_Firm241000.PRG`, no plaintext `24MD` header | `08f33539c5d561cf7ba0114cad961f7fa2a2eca21ef50113ca8f5eb794ad96d0` |
| DMH-ZF7650BT XNES | [Pioneer India 1.0403 download](https://pioneer-india.in/download-center/360/dmh-zf7650bt-firmware-update/) | 1.0403 | direct `.avh` ZIP containing one `24MD` `PROGRAM.DAT` | `65d67846b2f48cfded5289df6bd7a0f5deeaa9d813ecf4d27cf63464d4a80fa8` |
| DMH-ZF8550BT | [Pioneer AU download](https://www.pioneer.com.au/wp-content/uploads/2022/12/DMH-ZF8550BT_GS-Ver.-2.00.zip) | 2.00 | `DMH-ZF8550BT_GS.avh`, `23MD` | `2fb439e65b84aa0290918877ae28f82a4271fd127d9379c9a15d477908a6bdd8` |
| DMH-WT3800NEX | [Pioneer OTA index](https://firmware.pofmobilethings.com/23midda/version/SummaryInfo.json) | 2.00 | Reconstructed `DMH-WT3800NEX.avh`, `23MD` | Program SHA-256 `85794c586c103ef6bae4b50e18fff75ac8c73f8dff3a9a9f20310d43b8f2c976` |
| SPH-EVO98DAB | [download](https://www.pioneer.com.au/wp-content/uploads/2025/01/SPH-EVO98DAB_EU-3.02.zip) | 3.02 | `.avh` ZIP containing `PROGRAM.DAT` and `SYSTEM.DAT`, both `24MD` | `33819f6e0e039d4c0638a05a282d679c5b1910b75780d775d3945c3e0df9572a` |
| SPH-EVO107DAB | [download](https://www.pioneer.com.au/wp-content/uploads/2024/07/SPH-EVO107DAB_EU-3.02.zip) | 3.02 | `.avh` ZIP containing `PROGRAM.DAT` and `SYSTEM.DAT`, both `24MD` | `a1cea951b08ade85e1c48427d62bb931ebf984affb7afbeee1f3cd3baa90dd96` |
| SPH-EVO98DAB | [Pioneer Europe download](https://pioneer03.s3.amazonaws.com/firmware/SPH-EVO98DAB_EU_Ver1.70.zip) | 1.70 | `.avh` ZIP containing `24MD` `PROGRAM.DAT` only | `70a40e6ff3e425fadd5409eebf0fd6cbcdc44ce4a302f725e35a3989cca6c40d` |
| SPH-EVO107DAB | [Pioneer Europe download](https://pioneer03.s3.amazonaws.com/firmware/SPH-EVO107DAB_EU_Ver1.70.zip) | 1.70 | `.avh` ZIP containing `24MD` `PROGRAM.DAT` only | `7dd2b880195407430d170b0d347fde68ece5f0433b64cbd87cb54e52137c7e1a` |
| DMH-ZF7650BT | [Pioneer Latin America download](https://pioneer-latin.com/wp-content/uploads/2026/07/DMH-ZF7650BT_ES_03000800.zip) | 3.00 | nested `.avh` ZIP with `24MD` `PROGRAM.DAT` | `0bdd247e0a8a2afb63f2302c7ff625087ee39a3fce19d2cf8d402ffb15b4b759` |
| DMH-ZF8750BT | [Pioneer Latin America download](https://pioneer-latin.com/wp-content/uploads/2026/07/DMH-ZF8750BT_ES_03000800.zip) | 3.00 | nested `.avh` ZIP with `24MD` `PROGRAM.DAT` | `6d015b752aeade0bd9fe4ffe31f9ccb2fccb584e8d9e0c90d1b7a40fb1af0d68` |
| DMH-ZF9650BT | [Pioneer Latin America download](https://pioneer-latin.com/wp-content/uploads/2026/07/DMH-ZF9650BT_ES_03000800.zip) | 3.00 | nested `.avh` ZIP with `24MD` `PROGRAM.DAT` | `8b174bdad836af55a86b49c122b031755691a44d815a64f92dadfb4c63f8093c` |
| SPH-DA97DAB | [Pioneer Europe download](https://pioneer03.s3.amazonaws.com/firmware/SPH-DA97DAB_EU_Ver3.00.zip) | 3.00 | `.avh` ZIP with `24MD` `PROGRAM.DAT` | `cb4c1ec49b6cee5693609d7f8d7c7a94081a7b5da517f1bc9bab223a80048c55` |
| SPH-EVO107DAB | [Pioneer Europe download](https://pioneer03.s3.amazonaws.com/firmware/SPH-EVO107DAB_EU_Ver3.00.zip) | 3.00 | `.avh` ZIP with `24MD` `PROGRAM.DAT` | `f1cbf6363512c99cec0e6129acb274103c961bf3ae136c26ef209740ea2267e1` |
| SPH-EVO98DAB | [Pioneer Europe download](https://pioneer03.s3.amazonaws.com/firmware/SPH-EVO98DAB_EU_Ver3.00.zip) | 3.00 | `.avh` ZIP with `24MD` `PROGRAM.DAT` | `7550e9bdc8bc2ebeb1d2f558e2aa0895be357f449695a28dcf75efab39e20412` |
| SPH-EVO98DAB | [Pioneer Europe download](https://pioneer03.s3.amazonaws.com/firmware/SPH-EVO98DAB_EU_Ver2.00.zip) | 2.00 | `.avh` ZIP with `24MD` `PROGRAM.DAT` | `62f64ac89c0043dda583aa316905d2ceced6b3b0bb021195245aa83dd1add7e5` |
| SPH-EVO107DAB | [Pioneer Europe download](https://pioneer03.s3.amazonaws.com/firmware/SPH-EVO107DAB_EU_Ver2.00.zip) | 2.00 | `.avh` ZIP with `24MD` `PROGRAM.DAT` | `0eaa54b54b53e29171ad807b5ae9e7504567317685254c0fb62ca5c64b0e212c` |
| SPH-DA97DAB | [Pioneer Europe download](https://pioneer03.s3.amazonaws.com/firmware/SPH-DA97DAB_EU_Ver2.00.zip) | 2.00 | `.avh` ZIP with `24MD` `PROGRAM.DAT` | `d1b95ea9c34fe6326009f817b40165edd1fbc1c85a57694a4fa7276f958bf5fd` |
| SPH-EVO109DAB | [Pioneer Europe download](https://pioneer03.s3.amazonaws.com/firmware/SPH-EVO109DAB_EU_Ver1.03.zip) | 1.03 | `.avh` ZIP containing `24MD` `PROGRAM.DAT` and `SYSTEM.DAT` | `498e740642b1f4b8dc0e065d71f982449ab531a81a4ca55e3b5589f7ec2a0ea9` |
| DMH-WT8000NEX | [Pioneer US support](https://support.usa.pioneer/portal/en/kb/articles/dmh-wt8000nex) | 1.03 | `.avh` ZIP containing `24MD` `PROGRAM.DAT` only | `326ef32e4695db3c8ab51b345050ec5ab11d110ac2e824a560eaad3031c6b04b` |

The downloaded ZIPs passed CRC checks. The separate direct 1.03 PRG
has no ZIP CRC. The `20MD` 3.09 headers identify the
Z6350 as `KM837/XNCS` and the ZF9350 as `KM951/XNGS`. Their `.avh` files are
both 283,795,504 bytes. Only 268 bytes differ, all at offsets 25–511. The
entire byte sequence from offset 512 through end of file is **identical**:

Here and below, “payload from offset 512” means the wrapper tail used for
hash comparison; it may include a second RSA block. It does not assert that
encrypted filesystem data starts at offset 512.

`SHA-256(AVH[512:]) = d02d247b8347010d04d2d08626b7d5104aea4deaeddf92b544d740d73ed3fd17`

The [Z6350/ZF9350 block fingerprints](../evidence/z20md-header.json)
show different `0x100–0x1ff` blocks and the same `0x200–0x2ff` block.

The official European SPH-EVO64DAB 3.09 (`KM975/XNEW`) and SPH-EVO93DAB
3.09 (`KM830/XNEW5`) `.avh` files are the same 283,795,504-byte size and
have **that identical offset-512 payload hash**. This extends the 3.09
program-analysis group to four models. Their model-specific headers must
remain distinct; do not cross-flash.

The separate SPH-EVO93DAB 3.08 update has a 283,800,672-byte `.avh` and
payload SHA-256 `9df0df25025e31e921d730ff7b07163763d201e0af42b0a938223a830f5e164e`.
It does not match the four-model 3.09 payload. A [public analysis of
North American DMH-WT8600NEX/WT7600NEX/WC6600NEX images](https://github.com/mrmees/openauto-pro-community/blob/master/docs/pioneer-dmh-firmware-analysis.md)
reports the same payload size and first 32 hexadecimal SHA-256 digits for
another release; that is a useful cross-check, not full-image verification
of those North American packages here.

These four models share the 3.09 payload. It does not establish that any
installed receiver has that version, that the payload is executable as-is,
or that its CarPlay entry is vulnerable. The first 512 bytes carry
model-specific data whose full role is not yet established. Do not
interchange the model updates.

The earlier Z6350BT 3.00 European update is also `20MD` (`KM837/XNGS`).
Its 280,744,272-byte `.avh` has a different payload from 3.09. The first
payload MiB has 7.999812 bits/byte of entropy, and a full payload scan found
no raw ELF, SquashFS, CPIO or plaintext `CarPlay` markers. Thus this older
release does not supply a directly extractable ARM filesystem either.

Pioneer India's still-available 2.01 update predates that release and has
the same `20MD`/`KM837/XNGS` structure. Its header size field matches the
259,170,224-byte file. The first payload MiB has 7.999785 bits/byte of
entropy, and a full payload scan found no raw ELF, SquashFS, CPIO, Linux
version or `CarPlay` markers. Its payload SHA-256 from offset 512 is
`c96e1c2fe55af14aabc6662eb947edb8987828415ce4e5f97e1bf1c6ae8d1c4a`.
This places the opaque container at least as far back as the official 2.01
release; it does not identify the cipher or exclude an extraction route.

A complete, CRC-valid [archived WT7600NEX 2.01 ZIP](../evidence/wt7600-z6350-201-cross-region.json)
contains a 259,170,224-byte `20MD` program. The
[streaming comparison](../experimental/compare_md_zip_file.py) against the
independent Pioneer India Z6350BT 2.01 file found **exactly the same bytes
from `0x200` to EOF** (SHA-256
`c96e1c2fe55af14aabc6662eb947edb8987828415ce4e5f97e1bf1c6ae8d1c4a`).
Only 15 bytes in the first `0x100` and all 256 bytes in `0x100–0x1ff`
differ. The possible wrapped-key block at `0x200–0x2ff` is identical.
Thus the older North American and Indian releases share one opaque
program target across models; this does not identify its decryptor.
For that pair, 216 exponent-3 header-signature hypotheses produced no
modulus-sized factor (largest GCD nine bits). A
[12-case exponent-65537 check](../experimental/scan_md_rsa_endian.py)
also tested MD5, SHA-1 and SHA-256 PKCS#1 v1.5 digest encodings with both
signature and encoded-message integer byte orders over the full `0x100`
header; its largest GCD was nine bits. The scanner's synthetic
shared-key and independent-key controls pass.
No key or plaintext was recovered.

```sh
python3 experimental/compare_md_zip_file.py \
  DMH-WT7600NEX.zip DMH-WT7600NEX/DMH-WT7600NEX.avh \
  DMH-Z6350BT.avh
python3 experimental/extract_direct_md_prefix.py DMH-WT7600NEX.zip wt-prefix-512.bin
python3 experimental/extract_direct_md_prefix.py DMH-Z6350BT.avh z-prefix-512.bin
python3 experimental/scan_md_rsa_endian.py wt-prefix-512.bin z-prefix-512.bin
```

The official Indian 1.13 package from 2020 is also `20MD`/`KM837/XNGS`.
Its 236,572,480-byte header size is correct; the first payload MiB has
7.999842 bits/byte of entropy. A full payload scan found no SquashFS,
CPIO, Linux version or `CarPlay` marker. Two four-byte ELF-magic coincidences
had invalid ELF class, endianness and machine fields, so neither is an ELF
header. The payload SHA-256 from offset 512 is
`ebc32b27ca86c96388f36398b16e1376f3839b29ae1ce55513be43c954f76477`.
The oldest fully inspected Z6350BT release here is therefore opaque too.

An earlier [WT7600NEX 1.31 prefix](../evidence/wt7600-131-prefix.json)
also begins with `20MD`. Only its first 64 KiB were read; no full ZIP
CRC or program comparison is claimed. This sampled early release did
not reveal a plaintext wrapper.

ZF8550BT 2.00 uses a distinct `23MD`/`KB045/XNGS` container. The official
ZIP contains a 262,416,832-byte `.avh`, SHA-256
`a1dd53d3857a11bc1aeffe19b0b97b391ad44cc1569719f3771d728577e85741`.
Its header size is consistent, and its payload from offset 512 has SHA-256
`12e9707f09a440829d91257e58702c05ff4722915099c879230071574cdf8e40`.
The first payload MiB has 7.999828 bits/byte of entropy; a full payload
scan found no raw ELF, SquashFS, CPIO, Linux version or `CarPlay` markers.
It therefore needs its own executable extraction gate and cannot be grouped
with the measured `20MD` or `24MD` payloads. It does share every program
byte from `0x200` onward with the complete North American WT3800NEX 2.00
OTA update measured below.

The ZF7650BT `.avh` is a ZIP containing a 225,039,152-byte `PROGRAM.DAT` and
a 297,280-byte `SYSTEM.DAT`. Its `24MD` program header identifies
`DMH-ZF7650BT/XNES` and `KB083/XNES`. The system header identifies
`DMH-SF900` in the same family. This is a separate container lineage from the
Z6350BT/ZF9350BT pair.

Pioneer India's [1.03 page](https://pioneer-india.in/download-center/354/dmh-zf7650bt-firmware-update/)
links a Drive folder whose [manufacturer procedure](https://drive.google.com/file/d/10EPhKQRseVEzaVokhyk3Az5SIlEv7Nn8/view)
names **DMH-ZF7650BT/XNES and DMH-ZF9650BT/XNES** and places
`DMH-SF900_Firm241000.PRG` directly at the USB root. The
[230,350,080-byte official file](https://drive.google.com/file/d/1KcmluyUZSHInseLlKYg2Jwl60FsWWYXn/view)
has SHA-256 `08f33539c5d561cf7ba0114cad961f7fa2a2eca21ef50113ca8f5eb794ad96d0`.
It starts with high-entropy data rather than `24MD`; first, middle and
last MiB samples are all near 8 bits/byte. A full-file scan found no raw
ELF, SquashFS, CPIO, `20MD`, `24MD` or `CarPlay` markers. Twenty-three
three-byte gzip signatures yielded no decodable 64 KiB prefix. [Exact
checks](../evidence/zf7650-9650-103-prg.json) can be rerun with the
[read-only inspector](../experimental/inspect_opaque_prg.py). This older direct PRG
still does not expose an ARM executable, and its relationship to the
Australian 3.02 program remains unverified.

The later [Pioneer India 1.0403 package](../evidence/zf7650-10403-direct-avh.json)
is linked from the manufacturer's download page through a public Drive
folder. Its 224,976,524-byte direct `.avh` ZIP contains a single
224,976,368-byte `24MD` program for `DMH-ZF7650BT/XNES` (`KB083/XNES`).
ZIP CRC and the MD length field pass. The payload hash differs from the
measured 2.00, 3.00 and 3.02 groups. A full read-only marker scan found
no raw ELF, SquashFS, CPIO or CarPlay string. The
[direct-package inspector](../experimental/inspect_direct_md_package.py)
reproduces the result without extracting vendor bytes into this repository.
This establishes another exact encrypted update, not a runnable image.

Pioneer Japan separately lists [DMH-SF900 and DMH-SF600 3.02 `.avh`
updates](https://jpn.pioneer/ja/car/dl/dmh-sf900_sf600/). The `DMH-SF900`
name also appears in the Australian ZF7650BT 3.02 `SYSTEM.DAT` header
and the Indian 1.03 PRG filename. This is a cross-market **lineage lead**;
the Japanese update bytes have not been acquired or compared, so no
program identity or ARM result transfers to those models.

The SPH-EVO98DAB and SPH-EVO107DAB 3.02 `.avh` files have the same nested
layout. Their `PROGRAM.DAT` headers identify `KB082/XNEU` and `KB081/XNEU`
respectively. **All three 3.02 program payloads from offset 512 onward are
byte-identical**, despite their different model headers:

`SHA-256(PROGRAM.DAT[512:]) = 13a24fc3d3bb4e470b574a490e4bc9a9c717849c56b7717a1563f29aaf83811a`

Their `SYSTEM.DAT` payload hashes differ, so only program-level analysis is
shared at this point. The inner ZIP CRC checks passed.
The [header/block fingerprints](../evidence/z24md-header.json) are
reproducible from the three official ZIPs with
`python3 experimental/fingerprint_update.py <ZIP>...`: the `0x100–0x1ff`
blocks differ for every model, while the `0x200–0x2ff` block and all
following program bytes match. The shared `0x200–0x2ff` block could be
an encrypted key block rather than the start of the encrypted filesystem.

Pioneer's [European 1.70 instructions](https://pioneer-car.eu/pl/pl/asset/software_and_firmware/FIRMWARE_ID_27401/207f476a18dd3614a0cc6393b5131c09e0cae3b9/update_instructions)
name both EVO98DAB and EVO107DAB. Their official 1.70 nested ZIPs contain
only `PROGRAM.DAT`. Each is 224,926,784 bytes and uses `24MD`, with model
headers `KB082/XNEU` and `KB081/XNEU`. Their `0x100–0x1ff` blocks differ,
while the `0x200–0x2ff` blocks and every program byte from offset `0x200`
onward match exactly:

`SHA-256(PROGRAM.DAT[0x200:]) = b1e6ed4602204ef83145194c51e1808c16572e2a0d056f28a49f1f412a835324`

The [1.70 evidence](../evidence/z24md-evo-170.json) pins both ZIPs and
inner members. This older update is still opaque: the first MiB after
`0x300` has 7.999811 bits/byte of entropy, and plaintext gzip does not
begin at that offset. It does not supply an ARM executable or a key for
the 3.02 update. The 1.70 and 3.02 program tails differ.

The Latin American ZF7650BT/ZF8750BT/ZF9650BT 3.00 packages have the same
224,975,456-byte `PROGRAM.DAT` size and identical program bytes after their
512-byte `24MD` headers. Their family IDs are `KB083/XNES`, `KB082/XNES`,
and `KB081/XNES` respectively:

`SHA-256(PROGRAM.DAT[512:]) = ffb1aba0b5a316874436277faea4ce4584ce6b399c0680f8215d7b71c46d3f97`

That 3.00 payload differs from the 3.02 payload above, as expected for a
separate program release. These three packages have an extra outer ZIP layer
with documentation and checksum utilities. We did not run those utilities.

Pioneer Europe's SPH-DA97DAB 3.00 `PROGRAM.DAT` is also 224,975,456 bytes
with exactly that payload hash. Its header identifies `KB083/XNEU`. This
extends the shared 3.00 *program-analysis* group to four models. The
[official EVO107DAB 3.00 package](../evidence/evo107-300-24md.json) has a
`KB081/XNEU` program of the same size with that exact payload hash, extending
the group to five models. The EVO107DAB package contains no `SYSTEM.DAT`;
shared program bytes do not establish identical system data or a common
installer target.

The [EVO98DAB 3.00 package](../evidence/evo-24md-200-300-packages.json)
also has that exact 224,975,456-byte payload after its model header,
bringing the measured 3.00 group to six models. Three official European
2.00 updates (EVO98DAB, EVO107DAB and DA97DAB) each contain a
224,974,368-byte `24MD` program with identical bytes from `0x200` onward:

`SHA-256(PROGRAM.DAT[0x200:]) = 482528293b717df7fca42566921abaae373513b130693a60a39f05d7360a1b4c`

This 2.00 payload differs from both the 3.00 and 3.02 groups. All four
newly measured packages passed outer and nested ZIP CRC checks; no raw
ELF, SquashFS, CPIO or CarPlay marker was found in their programs.
The [same-region 2.00/3.00 header checks](../evidence/md-evo-200-300-rsa-hypotheses.json)
then tested 216 exponent-3 digest/signature conventions for each EVO107DAB/
EVO98DAB pair. The largest common GCD was eight bits; full-header
SHA-256/PKCS#1 v1.5 exponent-65537 checks also yielded only one- to
five-bit factors. A synthetic shared-key control initially revealed that
the scan could miss a true key when the GCD was a small multiple of the
modulus; the candidate rule was corrected and ten randomized positive/
negative control runs passed. These vendor results reject only the tested
conventions, not the broader `24MD` signature or encryption design.

SPH-EVO109DAB 1.03 is `KB122/XNEU`. Its `PROGRAM.DAT` is 289,642,992
bytes, and its `SYSTEM.DAT` identifies `DMH-SF1000`. That differs from the
225 MB `KB081`–`KB084` program and `DMH-SF900` system group. No shared
payload has been established for EVO109DAB.

The current US WT6000NEX and WT5000NEX 3.02 ZIPs add `KB081/XNUC`
and `KB084/XNUC` to the 225,039,152-byte `24MD` program group. Both
have the same complete program bytes from offset `0x200` as ZF7650BT,
EVO98DAB and EVO107DAB 3.02:

`SHA-256(PROGRAM.DAT[0x200:]) = 13a24fc3d3bb4e470b574a490e4bc9a9c717849c56b7717a1563f29aaf83811a`

Their `SYSTEM.DAT` members differ in size and hash. The current US
WT8000NEX 1.03 is a separate `KB122/XNUC` update: its 289,640,704-byte
program has payload SHA-256
`a72500dd37d4394dd461b033d628159ed4cd00b4847c32388f15bcb88c129abe`.
It differs from EVO109DAB's `KB122/XNEU` 1.03 program in size and
payload hash, and the WT8000NEX ZIP lacks `SYSTEM.DAT`. A shared KB122
platform label does not establish firmware identity. [All five nested
package fingerprints](../evidence/us-maestro-24md-packages.json) were
produced by the read-only [inspector](../experimental/inspect_nested_md_package.py):

```sh
python3 experimental/inspect_nested_md_package.py WT6000NEX.zip
python3 experimental/inspect_nested_md_package.py WT5000NEX.zip
python3 experimental/inspect_nested_md_package.py WT8000NEX.zip
```

[Pioneer describes](https://usa.pioneer/blogs/tech-tips/behind-the-scenes-of-wireless-sound-quality)
the WT6000NEX and WT5000NEX hardware as a 64-bit quad-core ARM Cortex
main processor, a 32-bit dual-core coprocessor and a dedicated 48-bit
audio DSP. Those are the two US models whose encrypted 3.02 program
payload matches ZF7650BT/EVO98DAB/EVO107DAB. This is a hardware
lineage lead, not an extracted executable or proof that the Australian
models use the same board or processor. The exact SoC, storage layout
and executable architecture remain unverified for those models.

The [WT6000NEX operation manual](https://images.salsify.com/images/cj3nytk4ughhr5mxy7wg/OPM_DMHWT6000NEXUC_EN_A.pdf)
and [EVO107DAB operation manual](https://device.report/m/d9b71e3020e2786b32252246e9f80a49d6fc31af90504b66ebf89b7f8b3a3b9b)
both acknowledge use of T-Kernel 2.0 source code. This is an OS-component
lead, not proof that the main 64-bit processor boots T-Kernel: the manuals
do not map that code to a processor, partition or process. An ARM guest
for this family still needs a real executable image and its runtime context.

A [Pioneer service-parts excerpt](https://www.pacparts.com/images/reference/950/DMHWT6000NEX.pdf)
names WT6000NEX/XNUC, EVO107DAB/XNEU and ZF7650BT/XNES in one
exploded-view set (printed pages 30–36). It lists model-specific media
service units: `CXY8751` for WT6000NEX, `CXY8753` for EVO107DAB and
`CXY8760` for ZF7650BT. The shared service document supports physical
family lineage, while the distinct media-unit numbers make board identity
an open question. It does not include EVO98DAB, EVO109DAB or WT5000NEX
in that set. The service-parts evidence cannot establish where CarPlay
runs, how the `24MD` payload is decrypted, or what Maestro sends.

The [WT6000NEX FCC internal photos](../evidence/wt6000-public-board.json)
show PCB sides A/B and the RF module. They do not expose legible SoC or
storage markings at the filed resolution. A parts distributor separately
lists two WT6000NEX media-unit part numbers across a serial-number
boundary. This makes board revision an explicit hardware gate even for
that single US model; it cannot be used as a pinout or flash map for
EVO107DAB or ZF7650BT.

The same-region WT6000NEX/WT5000NEX pair also gives two different
model-specific `0x100–0x1ff` blocks over one common encrypted program.
An [offline RSA hypothesis check](../evidence/us-maestro-24md-rsa-hypotheses.json)
tested 216 exponent-3 combinations across six possible signed-header
lengths, three digest families, six deterministic encodings and both
signature byte orders. Its largest common factor was nine bits, far
short of an RSA-2048 modulus. Six exponent-65537 PKCS#1 v1.5 DER cases
likewise produced only one- to three-bit factors. This narrows those
specific signing conventions; it does not identify the true updater
key or rule out RSA-PSS, another signed range or model-specific keys.

```sh
python3 experimental/extract_md_program_prefix.py WT6000NEX.zip wt6000-prefix.bin
python3 experimental/extract_md_program_prefix.py WT5000NEX.zip wt5000-prefix.bin
python3 experimental/scan_md_header_ranges.py \
  wt6000-prefix.bin wt5000-prefix.bin > wt6000-wt5000-rsa-ranges.json
```

The large payload areas have near-8-bit-per-byte entropy. Bounded scans found
no raw ELF, SquashFS, or plaintext CarPlay/AirPlay strings. That is consistent
with a wrapped compressed or encrypted image, but does not identify the
algorithm. The Gemini `CUST_PIO.BIN` extraction and QEMU work cannot simply
be applied to these files.

## Port gates

1. Identify the `20MD`/`23MD`/`24MD` updater format and obtain executable filesystem
   bytes from a lawful, reproducible source. Keep vendor firmware out of this
   repository.
2. Pin the exact installed version, CarPlay implementation and transport for
   each model. Wireless CarPlay availability alone is not evidence of the
   Gemini RTSP listener or entry bug.
3. Reproduce a model-specific entry in an isolated guest, then identify a
   writable boot path and a reversible physical recovery method.
4. Only after physical validation, add an exact-build installer profile.

The shared 3.09 `20MD` payload gives Z6350BT/ZF9350BT/EVO64DAB/EVO93DAB
one analysis path. A [complete current WT7600NEX 3.09 OTA reconstruction](../evidence/ota-20md-23md-families.json)
matches the Australian Z6350BT program at every byte from `0x200` to
EOF. The model header and `0x100` block differ. This extends that exact
payload group to one North American model. The complete WT3800NEX 2.00
OTA reconstruction likewise matches Australian ZF8550BT from `0x200`
to EOF, extending the `23MD` group across regions.

The [CarAVAssist 2.0.2](../evidence/ota-20md-23md-families.json) model
asset maps nine platform codes to receiver names. Its firmware-check path
uses Pioneer’s `20AVH` and `23MID-DA` SummaryInfo indexes, downloads
split files, and sends those files to the receiver as HTTP upload data.
No decryption was found in those inspected app methods; this does not
exclude other app or receiver code. The live indexes list 20 current
`20MD` delivery variants and seven `23MD` variants. A read-only
[checker](../experimental/check_ota_family.py) compared the first 8 MiB
of each variant against the appropriate Australian program: all matched
after `0x200`, and each family had one common list of later chunk CRCs.
Those CRC lists do not prove complete byte identity for the other 25
variants, so their status remains a measured prefix match.
The 27 live model manifests were [rechecked](../evidence/ota-20md-23md-families.json)
by hash: each still advertises exactly one `.avh` program and no
separate bootloader, updater or key file. This leaves receiver-side
verification as the relevant missing code path.

The newer [PxLink 1.0.15 app sample](../evidence/pxlink-firmware-lead.json)
lists EVO109DAB/EVO107DAB/EVO98DAB/ZF7650BT among its supported
receivers and contains a distinct firmware-distribution API path.
A [Dart 3.11 AOT analysis](../evidence/pxlink-fw-aot-1015.json) located
the firmware repository and JSON parsers in the exact Android library.
The distribution parser reads a download URL, file hash, size, release
time and note. The request and authentication context remain incomplete;
bounded unauthenticated reads returned no manifest. No PxLink update or
decrypted bytes were obtained.

A [bounded DER key scan](../evidence/companion-md-key-scan.json) checked
CarAVAssist 2.0.2 and PxLink 1.0.15 Android artifacts. Its only RSA
public key was 4096-bit APK signing material in `META-INF/BNDLTOOL.RSA`,
not a 2048-bit candidate for an MD header block. A synthetic 2048-bit
positive control passed. The scan does not exclude raw or obfuscated
moduli in those apps, other app versions, or a verifier held only on the
receiver.

The public `firmware.pofmobilethings.com/24midda/version/SummaryInfo.json`
path returned S3 `AccessDenied` on 2026-12-26 when checked alongside the
working `20AVH` and `23MID-DA` indexes. That path is not a verified `24MD` index; PxLink's
own distribution API remains the relevant delivery lead.

These read-only commands repeat the two family checks from a local
Australian update. The first pair downloads only the first 8 MiB of each
indexed model. The second pair streams every split chunk of one matching
North American model and compares it with the local program without
saving the downloaded vendor image:

```sh
python3 experimental/check_ota_family.py \
  https://firmware.pofmobilethings.com/version/SummaryInfo.json \
  DMH-Z6350BT_CS.avh > 20md-family-check.json
python3 experimental/check_ota_family.py \
  https://firmware.pofmobilethings.com/23midda/version/SummaryInfo.json \
  DMH-ZF8550BT_GS-Ver.-2.00.zip \
  --reference-zip-member DMH-ZF8550BT_GS.avh > 23md-family-check.json
python3 experimental/compare_ota_program.py \
  https://firmware.pofmobilethings.com/20avh2019/KM950/UC/03090300/a/DMH-WT7600NEX.avh.CNF.json \
  DMH-Z6350BT_CS.avh > wt7600-full-compare.json
python3 experimental/compare_ota_program.py \
  https://firmware.pofmobilethings.com/23midda/KB045/UC/02000000/a/DMH-WT3800NEX.avh.CNF.json \
  DMH-ZF8550BT_GS-Ver.-2.00.zip \
  --reference-zip-member DMH-ZF8550BT_GS.avh > wt3800-full-compare.json
```
An [archived, CRC-valid WT7600NEX 3.05 ZIP](../evidence/wt7600-305-20md-archive.json)
adds an exact older North American `20MD` input. Its 279,793,584-byte
program is `KM950/XNUC`; the full ZIP and member are SHA-256 pinned.
The first 4096 uncompressed bytes of archived WT8600NEX and WC6600NEX
3.05 packages have different model headers and `0x100` blocks but match
the WT7600NEX block at `0x200–0x2ff` and the sample at `0x300–0xfff`.
Only the WT7600NEX ZIP was fully downloaded and CRC checked, so this
does not establish complete sibling payload identity. The 3.05 update
blocks differ from our Australian 3.09 samples. An exponent-3 matrix
and a conventional exponent-65537 check on the three 3.05 model blocks
did not recover a modulus-sized common factor. The exact 3.05 program
still yields no plaintext ARM executable or QEMU entry proof.

The [exact Z6350BT 3.05 cross-region comparison](../evidence/z6350-305-cross-region.json)
now adds the manufacturer-linked Indian `KM837/XNGS` program and the
complete Australian `KM837/XNCS` OTA stream. Both are 279,793,584 bytes,
and **every byte from `0x200` to EOF matches** the archived WT7600NEX
`KM950/XNUC` 3.05 program (SHA-256
`e8739a59c6c885b679875356497d7acb65c948a078813c0282e971b468b28cdc`).
The three files have different model/signature-like header bytes. A
216-case exponent-3 signature scan and full-header SHA-256/PKCS#1 v1.5
exponent-65537 checks did not recover a verifier key. This is a strong
shared-program lead for a reported Z6350BT 3.05 unit. The
[WT7600NEX 3.05 update-verification advisory](https://www.zerodayinitiative.com/advisories/ZDI-25-352/)
does not establish that the Z6350BT's installed updater accepts the same
invalid data or that it can be exploited. No Z6350BT runtime, plaintext
filesystem or installer proof exists.

The 3.00 and 3.02 `24MD` groups each have shared program payloads.
ZF8550BT/WT3800NEX `23MD` and EVO109DAB `24MD`/`KB122` are separate
families. None
has yet yielded ARM executables,
so there is no Z/EVO QEMU entry proof.

## Related public work

[Independent DMH-WT8600NEX format research](https://github.com/mrmees/openauto-pro-community/blob/master/docs/pioneer-dmh-firmware-analysis.md)
describes the same `20MD` header, 256-byte model-specific block at offset
`0x100`, and shared opaque payload starting at `0x200` for a different trio
of Pioneer receivers. This supports the layout interpretation. Its
encryption, signing, SoC and OS conclusions have not been verified for these
Z packages. [Older AVH/AVIC firmware tools](https://github.com/LennartF22/pioneer-firmware)
target a different package and hardware generation, so they are reference
material rather than a Z-series unpacker. The extractable AVH19 branch is
tracked [separately](avh19-offline.md).

[ZDI's DMH-WT7600NEX hardware analysis](https://www.thezdi.com/blog/2025/1/16/looking-at-the-attack-surfaces-of-the-pioneer-dmh-wt7600nex-ivi)
found an encrypted update with a `0x100` header, two `0x100` RSA blocks,
then AES-256-CBC data beginning at `0x300`. Our measured `20MD` and
3.02 `24MD` packages have a `0x000–0x0ff` model header, a per-model
`0x100–0x1ff` block, and a shared `0x200–0x2ff` block. The file lengths
remain divisible by 16 after `0x300`. These observations are **consistent
with** the ZDI layout. They do not verify RSA operations, AES mode, key
material or decryption on these exact firmware families. Earlier treating
all bytes from `0x200` as ciphertext was unjustified: that range may hold
the second RSA block. Clean extraction still needs this family's updater
implementation, a matched device image, or a verified decryption path.

The [release-by-release block check](../evidence/md-block-versions.json)
shows that `0x200–0x2ff` is shared by models with identical program tails,
but changes between EVO93 3.08/3.09 and ZF7650BT 3.00/3.02. The distinct
ZF8550BT `23MD` and EVO109DAB `24MD` releases have distinct blocks too.
That is compatible with a per-update wrapped AES key, but byte comparison
alone cannot prove its contents or the cipher. It narrows the next test to
recovering a matching updater verifier/public key, then checking the first
decrypted bytes against the gzip header described by ZDI.

The [read-only cryptographic probe](../experimental/probe_md_crypto.py)
implements that check for a **separately obtained matching RSA public key**:
it verifies a SHA-256/PKCS#1 v1.5 signature over `0x000–0x0ff`, applies the
public RSA operation to `0x200–0x2ff`, and only reports a match if the
resulting 32-byte AES key decrypts `0x300` to a decodable gzip prefix.
Synthetic positive and wrong-key negative controls pass. No matching
public key has been recovered from these Z/EVO builds, so the probe has
**no positive result on vendor firmware**; other signature encodings remain
possible. It is an experiment gate, not an unpacker or installer.

We also tested whether the [A5450BT update's AES-128 key](../evidence/a5450-key-vs-md-prefixes.json)
transfers directly. Its original uboot2 segment passed a positive AES-CBC
control, but the same key and two bounded 256-bit derivations produced no
recognizable gzip, ZIP or filesystem prefix at `0x200` or `0x300` in six
`20MD`/`24MD` update samples. The key bytes are not published. This
rejects only those direct reuse/layout combinations; it does not establish
the correct cipher or key for the MD family.

A separate [cross-manufacturer TCC897x recovery-image check](../evidence/tcc897x-recovery-key-check.json)
found three 2048-bit Android recovery keys in a public Hyundai/Kia image.
None produced joint PKCS#1 padding or a PSS trailer from both Pioneer
WT7600NEX/Z6350BT 2.01 headers under the tested exponents and byte
orders. The recovery binary also had no `20MD` marker. The TCC897x
string observed in a WT7600NEX component does not make another OEM's
recovery keys Pioneer verifier keys.
An additional bounded scan of a public TCC897x `lk.rom` tested 61,607
four-byte-aligned raw modulus candidates; none gave joint PKCS#1
type-1 or PSS-trailer evidence on the two Pioneer 2.01 headers. That
does not exclude an unaligned or differently encoded key.

The extra [Windows checksum files](../evidence/zf7650-300-outer-tools.json)
in the Latin American ZF7650BT 3.00 ZIP were inspected without running
them. The supplied batch file calls `md5sum.exe --check Navi.md5`, and
the MD5 list targets the inner update ZIP. That is an archive integrity
check, not an observed `24MD` signature or decrypt operation.

We also tested whether the differing `0x100–0x1ff` blocks themselves reveal
a common public modulus. The [reproducible GMP check](../experimental/recover_md_public_modulus.py)
computes the gcd of `signature^e − encoded_hash(header)` for model pairs.
Its synthetic positive control recovers the generated modulus. On the
measured `20MD` 3.09 and `24MD` 3.02 pairs, SHA-256 and SHA-1 PKCS#1 v1.5
encodings with the tested exponents and byte orders yielded only 1–6-bit
common factors, not a 2048-bit modulus. [Exact hypotheses and results](../evidence/md-rsa-hypotheses.json).
This rules out those **specific** signature conventions on these packages;
it does not rule out RSA-PSS, a different signed range, another exponent,
per-model keys, or a different purpose for the block.
An [expanded exponent-3 check](../evidence/md-rsa-expanded.json) also covers
MD5/SHA-1/SHA-256 with DER, raw digest, reversed raw digest, zero padding,
and both signature byte orders on the `20MD` 3.09 and `24MD` 3.02 model
pairs. All 72 cases produced GCDs of at most 6 bits, far below a 2048-bit
modulus. The [tool](../experimental/recover_md_public_modulus.py) now exposes
these encodings, with synthetic positive and wrong-encoding controls.

The older EVO98DAB/EVO107DAB 1.70 pair provides an independent `24MD`
version check. The [prefix extractor](../experimental/extract_md_program_prefix.py)
reads only the first 512 bytes of each nested `PROGRAM.DAT` from the two
official ZIPs; the [bounded matrix runner](../experimental/scan_md_modulus_hypotheses.py)
then tests all 36 exponent-3 combinations of MD5/SHA-1/SHA-256, six
digest encodings and both signature byte orders. No modulus-sized GCD
appeared; the largest was **7 bits**. Standard SHA-256/PKCS#1 v1.5 DER
with exponent 65537 gave 1 and 2 bits for big and little byte order.
[Exact input hashes and limits](../evidence/md-evo170-rsa-hypotheses.json).
This rules out only those tested common-key header-signature forms on
the 1.70 pair, not other signing schemes or an encrypted payload.

```sh
python3 experimental/extract_md_program_prefix.py EVO98_1.70.zip evo98-prefix.bin
python3 experimental/extract_md_program_prefix.py EVO107_1.70.zip evo107-prefix.bin
python3 experimental/scan_md_modulus_hypotheses.py \
  evo98-prefix.bin evo107-prefix.bin > evo170-hypotheses.json
```

For the direct North American `20MD` ZIP, the bounded extractor reads
only its 512-byte program prefix. It reports the package hash and model
without saving the vendor program into the repository:

```sh
python3 experimental/extract_direct_md_prefix.py \
  DMH-WT7600NEX.zip wt7600-prefix.bin
```

Pioneer's [multimedia OSS page](https://www.oss-pioneer.com/car/multimedia/files/index.html)
currently directs requests for corresponding GPL/LGPL source to customer
support for delivery on physical media; it does not list a downloadable
Z-series updater or decryption tool. Such source may omit proprietary update
and CarPlay components. The official `20MD`/`23MD`/`24MD` packages remain the
reproducible firmware input for this analysis.

## Published update-verification vulnerability

[ZDI-25-352 / CVE-2025-5832](https://www.zerodayinitiative.com/advisories/ZDI-25-352/)
reports arbitrary code execution through insufficient verification of data
in a **DMH-WT7600NEX software update**. The CVE record identifies firmware
`3.05` as affected, and ZDI reports a fix in `3.07`. ZDI's earlier
[format analysis](https://www.thezdi.com/blog/2025/1/16/looking-at-the-attack-surfaces-of-the-pioneer-dmh-wt7600nex-ivi)
describes a signed 0x100-byte header, a second RSA block carrying an AES-256
key, and AES-CBC encrypted update data on that model. The advisory does not
publish a working file, a full validation trace, or a finding for the
Australian Z/EVO models measured here.

The [exact 3.05 WT7600NEX update](../evidence/wt7600-305-20md-archive.json)
is now hash-pinned. The next offline gate is its matching updater binary
and a `3.07` comparison. The advisory cannot
be transferred to `3.09` or to `24MD` models from a shared format marker.
It also does not extract their ARM executables. Pwnoneer has no WT7600NEX
entry or installer profile.
