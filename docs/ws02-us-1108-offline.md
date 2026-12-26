# Current US WS02 1.1.08: W3000NEX and W3050NEX

Pioneer's [W3000NEX](https://support.usa.pioneer/portal/en/kb/articles/dmh-w3000nex)
and [W3050NEX](https://support.usa.pioneer/portal/en/kb/articles/dmh-w3050nex)
support pages list separate `PIO_WS02_1.1.08` downloads. The exact ZIP
SHA-256 values measured here are
`1997a3b821d2934d95d986fce913bd5f56787ca8a2b4ab627c2434d5be87ee0e`
and
`4b232ab09238e48cc80f923fa95f57f7e524913e6bddcb2c33d3e4ce978cfb73`.
Both ZIPs pass CRC checks. Their five non-directory member files are
byte-identical, including the 157,204,480-byte `CUST_PIO.BIN` with
SHA-256 `3a44761785bb3638480e8f47a0726d844968298c252988b1c080c2f3f86cc202`.
That complete Gemini image is also byte-identical to the independently
tested [DA77DAB 1.1.08 image](da77-1108-offline.md). This establishes
exact stock program identity across these three packages, without
authorizing cross-flashing or proving their installed hardware state.

Each US ZIP passed the [read-only stock verifier](../experimental/verify_gemini_update.py):
companion and body digests, 17 partition MD5s and 85 update-script
chunk literals. The [component checker](../experimental/check_ws02_components.py)
also found the same stock CarPlay server and plugin hashes as DA77DAB.
The earlier DA77 ARM guest accepted normal auth and 16-byte SETUP with
`200`, rejected a 17-byte encrypted key with `466`, and kept OPTIONS
responsive. That measured key-length gate belongs to the identical
stock code in these US packages; it is not a wireless root result on
either US model.

Separate hash-gated update-derived boot probes were run from each US
ZIP. Each private rebuilt image passed the modeled checks, then its
recarved rootfs printed a model-specific UID-0 marker in generic
ARM/QEMU. Its stock-rootfs control did not. The modified ZIP was deleted
after each run. [Exact package, component and guest hashes](../evidence/ws02-us-1108-exact.json).

The offline checks can be repeated with each model's own ZIP; keep
vendor files and guest logs outside this repository:

```sh
python3 experimental/verify_gemini_update.py W3000-1.1.08.zip W3050-1.1.08.zip
python3 experimental/check_ws02_components.py W3000-1.1.08.zip
python3 experimental/check_ws02_components.py W3050-1.1.08.zip
python3 experimental/gemini_update_boot_probe.py \
  --profile w3000-ws02-1.1.08 --official-zip W3000-1.1.08.zip \
  --kernel /path/to/armhf-vmlinuz \
  --stock-log /path/to/private/w3000-stock.log \
  --modified-log /path/to/private/w3000-modified.log \
  --result /path/to/private/w3000-result.json
python3 experimental/gemini_update_boot_probe.py \
  --profile w3050-ws02-1.1.08 --official-zip W3050-1.1.08.zip \
  --kernel /path/to/armhf-vmlinuz \
  --stock-log /path/to/private/w3050-stock.log \
  --modified-log /path/to/private/w3050-modified.log \
  --result /path/to/private/w3050-result.json
```

Physical update acceptance, persistence, service behavior and recovery
remain independent gates for both US models. No W3000NEX or W3050NEX
installer profile is enabled.
