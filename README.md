# Arch Linux ISO for NVIDIA DGX Spark (GB10)

Bootable Arch Linux installer ISO with the custom `linux-dgx-spark` kernel for the NVIDIA DGX Spark (GB10 Grace-Blackwell).

## Prerequisites

- Docker with `linux/arm64` support (Apple Silicon or native aarch64)
- Built kernel packages from [linux-dgx-spark](https://github.com/rageltd/linux-dgx-spark) — the `.pkg.tar.xz` files should be in `../linux-dgx-spark/`

## Build

```bash
./build.sh          # full build (container + repo + ISO)
```

Or step-by-step:

```bash
./build.sh repo     # copy kernel packages and create local pacman repo
./build.sh iso      # build the ISO using mkarchiso
```

If your kernel packages are elsewhere, set `KERNEL_DIR`:

```bash
KERNEL_DIR=/path/to/linux-dgx-spark ./build.sh
```

Output ISO is written to `out/`.

Write the ISO directly to a USB drive:

```bash
sudo dd if=out/archlinux-dgx-spark-*.iso of=/dev/sdX bs=4M status=progress
```

Ventoy is also supported with a current Ventoy release: copy the ISO to the
Ventoy data partition and boot it normally. The image uses label-based
discovery, which works with both a directly written USB drive and Ventoy's
device-mapper target. Ventoy's ARM64 UEFI support is experimental and does not
support Secure Boot, so Secure Boot must be disabled on the DGX Spark.

## Boot

The ISO boots via UEFI (the DGX Spark uses UEFI, not device trees). Three boot options:

1. **Arch Linux DGX Spark** — standard graphical console boot
2. **Serial console** — boots with `console=ttyS0,921600` for headless/serial access
3. **Copy to RAM** — copies the squashfs to RAM before booting (frees the USB drive)

## Project Structure

```
profiledef.sh         # archiso profile configuration
packages.aarch64      # packages included in the live ISO
pacman.conf           # pacman config (includes custom kernel repo)
airootfs/             # root filesystem overlay for the live environment
grub/grub.cfg         # GRUB boot menu (UEFI)
efiboot/              # systemd-boot entries (UEFI fallback)
Dockerfile            # container image for building the ISO
build.sh              # build orchestration script
```

## Installing Arch on the DGX Spark

After booting the ISO:

### Guided (Archinstall)

Run this on the live ISO. Press Enter for 4K only or answer **yes** to add
64K alongside 4K. Both options retain the usual interactive disk, user
and installation confirmation screens. The live ISO itself still boots 4K.

```bash
dgx-install
```

To skip just the kernel prompt, use `dgx-install --4k` or `dgx-install --64k`.
The latter installs both kernels and both sets of headers. To check the
bundled packages and hook files without launching Archinstall, run
`dgx-install --64k --check`. If the 64K pair is absent, build it in the
kernel repo with `./build.sh -p 64k`, then run the **full** `./build.sh`
in this repo to refresh `pkgs/` and rebuild the ISO.

The launcher uses a temporary config and a local Archinstall 4.5 plugin to
copy the Limine helpers into the installed system before its chroot commands
run. Use the launcher even for 4K. Leave **Kernels** and **Additional packages**
at their presets because the stock menus can drop hidden DGX packages.
Review the final configuration before confirming. After boot, `getconf PAGESIZE`
reports `4096` or `65536`.

### Manual

1. Partition the disk (`fdisk` or `parted`)
2. Format and mount partitions
3. `pacstrap /mnt base linux-dgx-spark linux-dgx-spark-headers linux-firmware limine efibootmgr nvidia-open-dkms nvidia-utils`
   (add `linux-dgx-spark-64k` + `linux-dgx-spark-64k-headers` too if they're in
   the repo — the 64K page-size variant installs alongside the 4K kernel for
   A/B testing from the boot menu. DKMS builds the NVIDIA modules for every
   installed kernel that has headers. Add `nvidia-container-toolkit` for GPU
   access from Docker/Podman.)
4. `genfstab -U /mnt >> /mnt/etc/fstab`
5. `arch-chroot /mnt`
6. Configure locale, timezone, hostname
7. `limine-install`
8. `limine-scan`

## Related

- [linux-dgx-spark](https://github.com/rageltd/linux-dgx-spark) — kernel package build
