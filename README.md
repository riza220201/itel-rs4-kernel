# Ujang-X-Hinojoburi — itel RS4 (S666LN / MT6789) on android16-6.12-lts

Custom GKI **6.12.123 LTS** kernels for the **itel RS4** (`S666LN`, MediaTek `MT6789` / Helio G99),
built on Google's `android16-6.12-lts` (`KMI_GENERATION=7`, `module_layout 0x81dc4d9e`) with a
three-layer KMI/symbol/signature gate against all 285 source-built RS4 gen-7 vendor modules.

Maintainer: **Riza** (`riza220201`) · device: `itel-S666LN` · base: Google ACK `android16-6.12-lts`
(`c3107f4a076a`, Linux `6.12.123`, `KMI_GENERATION=7`) · compiler: Neutron Clang 24 (`06092026`,
LLVM `f42c87ba`).

> **Branches:**
> - **`6.12-lts`** (this branch, default) — `6.12.123` LTS (`KMI_GENERATION=7`, releases `6.12-v1`+) for Android 17 / PixelOS 17 ROMs shipping the source-built RS4 gen-7 module set (6.12.119, 6.12.121 or 6.12.123).
> - **`6.12`** — earlier `6.12.38` (`KMI_GENERATION=5`) bring-up branch.
> - **`5.10`** — the **Riza Kernel** line (`v1`–`v11`, `5.10.272-Riza-<variant>`) for stock RS4 firmware and 5.10 custom ROMs (Android 12–16).

> ⚠ **Compatibility warning:** `6.12.123` (`KMI_GENERATION=7`) pairs **only** with ROMs carrying
> the RS4's gen-7 vendor modules (`6.12.119`, `6.12.121` or `6.12.123`, `vendor_boot` + `vendor_dlkm`, such as
> PixelOS 17 Build 11+ for the RS4). **Do not flash on stock 5.10 firmware, 5.10 custom ROMs, or 6.12.38
> gen-5 ROMs** — vendor modules from another KMI generation will be refused at first-stage init.
> The release `boot.img` carries PixelOS 17's Android 17 ramdisk; use the **AnyKernel3 `.zip`** to
> preserve your current 6.12 ROM's ramdisk.

> ⚠ **Virtual A/B OTA flash order:** After installing a Virtual A/B ROM OTA zip in recovery,
> **boot the new ROM once first** (so `update_engine` finishes the Virtual A/B snapshot merge and
> updates the active slot) before rebooting to recovery to flash the AnyKernel3 `.zip`. Flashing
> AnyKernel3 in the same recovery session right after a ROM OTA patches the **old** slot
> (`ro.boot.slot_suffix`), whose `super` extents were reused by the VAB install, causing a
> `dm-verity corruption` loop if that slot boots. Likewise, **never wipe or Format Data after
> installing** a Virtual A/B ROM: the new system lives in a snapshot until its first boot, and
> formatting destroys it (`dm-verity` loop). Format first, then install.

## Variants

| variant | what | `uname -r` |
|---|---|---|
| **vanilla** | BORE 7.0.6 + Reflex 0.4.0 + mainline `ntsync` + ADIOS 4.0.0-rc1 + Kcompressd 0.5 + le9uo 1.15 + `s666ln_balance` + BBRv3 / `fq` / CAKE, no root | `6.12.123-Ujang-X-Hinojoburi` |
| **ksunext** | `vanilla` + KernelSU-Next **33777** (`63da0cb8`, upstream `dev` `5f62366c`, `uapi 7`) + SusFS **v2.4.0** (`14492f40` + 3 picks) | `6.12.123-ZUjang-X-HinojoburiZ` |

### Root manager (`ksunext`, `uapi 7`)

`ksunext` reports version **`33777`** with **UAPI 7**. Stable KernelSU-Next `v3.4.2` releases
still use UAPI 5, so pair `ksunext` with the **KernelSU-Next UAPI 7 CI manager** build
(`versionCode 33777`, `dev` `5f62366c`; `33764` speaks the same UAPI 7). Install it together with the kernel: with an older
UAPI 6 manager (`33760`), `ksud` stops on the UAPI mismatch and every module stays disabled.

`ksunext` embeds `vanilla`'s public X.509 module-signing certificates (`certs/`, the 6.12.119 and
6.12.121 builds and the two 6.12.123 ones) into `CONFIG_SYSTEM_TRUSTED_KEYS`, so the ROM's vanilla-signed `zram.ko` and
`zsmalloc.ko` pass `MODULE_SIG_PROTECT` natively when flashing `ksunext` over PixelOS 17 Build 11,
Builds 12–14, Build 15 and later, or Synkaeon for the RS4.

### Features included in both variants

- **`s666ln_balance`** — the RS4's balanced CPU policy (`freq_qos` requests): boot boost,
  modest little-cluster touch floor, and screen-off cap (little 1.2 GHz, big 1.0 GHz, armed only
  after `lcd-backlight` has been seen lit and lifted immediately on touch/key). Tunables:
  `/sys/module/s666ln_balance/parameters/`.
- **Scheduler** — **BORE 7.0.6**, KMI-packed into `task_struct` `ANDROID_KABI_RESERVE`
  slots 4–8 (`sysctl kernel.sched_bore=0` disables it live). Built-in **sched_ext**.
- **CPUFreq** — **Reflex 0.4.0** (`latency_weight=300`), the built-in default governor; the others stay selectable per
  policy at runtime.
- **Compat** — complete mainline **`ntsync`** (`/dev/ntsync`) for Wine / Winlator.
- **Memory & Storage** — MGLRU, **Kcompressd 0.5** (`vm.kcompressd`), **le9uo 1.15** (compiled in
  dormant, `vm.workingset_protection=0`), **ADIOS 4.0.0-rc1** + BFQ + Kyber + `mq-deadline`
  (default).
- **USB** — mainline FunctionFS fix `2005aabe94ea` backported (patch 90): after a USB link reset,
  adb / MTP reopen cleanly instead of deadlocking the gadget (which also blocked suspend and
  orderly reboot).
- **Network** — **Google BBRv3** (default) + `fq` (default qdisc) + CAKE + Westwood / Vegas /
  H-TCP + netfilter TTL/HL targets.
- **Compiler** — Neutron Clang 24 (`gendwarfksyms` fixed for Clang 24 DWARF DIE ordering so
  Wi-Fi's `cfg80211.ko` matches cleanly).

## The three-layer gate

Nothing is packaged unless every module the RS4 loads passes all three layers:

```
layer 1  symbol CRCs & module_layout   285 RS4 gen-7 modules (188 vendor_boot + 97 vendor_dlkm)
         module_layout 0x81dc4d9e      14,679 vmlinux CRC matches · 0 mismatches · 285/285 OK
layer 2  protected exports             0 protected symbols in vmlinux (MODULE_SIG_PROTECT)
layer 3  import & ABI audit            3,839 distinct imports = 2,351 vmlinux + 1,488 siblings
                                       0 UNRESOLVED · 0 NOT permitted (10,705 ABI symbols)
```

The three layers' negative-control self-tests run without building a kernel:

```bash
./test/kmi-gate-selftest.sh
./test/protect-gate-selftest.sh
./test/import-gate-selftest.sh
```

## Build & package

```bash
./build.sh vanilla                # + patches/series + config/vanilla_defconfig + brand
./build.sh ksunext                # vanilla + KernelSU-Next 33777 + SusFS v2.4.0
./build.sh vanilla --gate-only    # re-gate without rebuilding
./package.sh vanilla              # AnyKernel3 zip + AVB-footered boot.img
./package.sh ksunext
```

`build.sh` refuses a kernel tree that drifted off `sources.lock`, asserts the release string in
`kernel.release` and the raw `Image` banner, and verifies every patch's config switch and probe
symbol in `System.map`. `package.sh` refuses to package unless all three gate logs report
`RESULT: CLEAN`, runs an automated simulated-recovery self-test of the AnyKernel3 installer, and
preserves the header-v4 parameters and AVB v1.0 hash footer when repacking `boot.img`.

## Layout

```
build.sh                  build + 3-layer gate (+ branding, feature check, per-variant staging)
apply-mods.sh             applies patches/series to the pinned tree — strict, no fuzz
apply-ksunext-susfs.sh    KernelSU-Next (pershoot dev-susfs) + SusFS, ksunext only
patches/                  one patch per modification, provenance in each header
certs/                    vanilla public X.509 module-signing certs trusted by ksunext
config/                   vanilla_defconfig (all variants) + ksunext_defconfig
package.sh                AnyKernel3 zip + AVB-preserving boot.img repack + ash self-test
sources.lock              pinned ACK ref, KSU/SusFS commits, toolchain versions, and rationale
device.conf               device facts, KMI target (0x81dc4d9e), and per-variant release tags
lib/                      the three gate layers
test/                     negative-control self-tests for all three gate layers
tools/                    toolchain fetch, reference-set harvest, LTS patch resolution helpers
```

## Credits & contributors

GKI and Kleaf are Google's; the MT6789 driver tree is MediaTek's. BORE, Reflex, ADIOS,
Kcompressd-Unofficial and le9uo are firelzrd's (Kcompressd after Qun-Wei Lin, MediaTek); `ntsync`
is Elizabeth Figura's (CodeWeavers); BBRv3 is Google / CachyOS. KernelSU-Next, pershoot's
`dev-susfs`, and simonpunk's SusFS. Neutron Clang is Neutron-Toolchains'. AnyKernel3 is osm0sis'.
The balance policy's ideas come from SuiKernel (LoggingNewMemory). The pipeline and gate are
derived from the Rival Abadi kernel project.

**Contributors:**
* **Riza** (`riza220201`) — maintainer & project lead
* **Claude Opus** (Anthropic) — co-author (GKI 6.12 pipeline, 3-layer gate, RS4 6.12 LTS bring-up)
* **Gemini** (Google DeepMind) — co-author (Neutron Clang 24 Kleaf integration & `gendwarfksyms` fix, upstream kernel/module ports, AnyKernel3 self-test & release automation)
