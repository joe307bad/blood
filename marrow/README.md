# Marrow

BurmillaOS, rethought in Blood with a focus on performance: a minimal Linux distribution where every service is a container, booted by a Blood PID 1.

See the [workspace plan](../README.md) for the shared architecture and phases.

## What it replaces

BurmillaOS (a community fork of RancherOS) boots a Linux kernel, then hands off to **System Docker**, a full Docker daemon that runs the OS's own services as containers. A second Docker instance runs user workloads. Its tools (`ros`, cloud-init) are written in Go.

| BurmillaOS piece | Marrow equivalent |
|---|---|
| Linux kernel | Kept: a stock, recent Linux kernel |
| init + System Docker (Go, full Docker daemon) | `marrow-init`: one static Blood PID 1 that embeds Vessel's `runtime` as a library |
| User Docker | Vessel (and optionally Docker itself, as a container) |
| `ros` config tool | `marrow` CLI, reading the same `cloud-config` YAML with typed `@derive` structs |
| cloud-init | Built into `marrow-init`, run as part of the boot graph |
| Console containers (default, Ubuntu, Debian, Alpine) | Kept, as Vessel containers |

## Where the performance comes from

These are targets to measure against BurmillaOS on the same VM, not claims.

- **No Docker daemon in the boot path.** System services start straight from `marrow-init` through Vessel's runtime library, instead of waiting for a full Docker daemon to start and answer API calls.
- **A parallel boot graph.** Services declare dependencies; `marrow-init` starts everything it can at once with structured concurrency and model-checks the graph (no cycles, no unreachable services) with `pkg/verify`.
- **Pre-unpacked system images.** OS service images ship already unpacked on a read-only partition and are mounted with overlayfs, so boot does no tar or decompression work.
- **Static binaries, no runtime.** Blood has no garbage collector and builds static musl binaries, so the userland is a handful of small executables in an initramfs.
- **io_uring where the kernel allows it**, probed at startup with `std.sys.Caps`.

## Reliability for PID 1

A crash in PID 1 takes the machine down, so `marrow-init` is held to a stricter standard than the rest of the workspace:

- Restart policies, shutdown ordering and the boot graph are model-checked.
- The supervisor runs under deterministic simulation in tests, with failure injection (services crashing mid-start, slow shutdowns, missing devices).
- Allocation budgets (`@budget`) on the hot supervision loop.
- Kernel access only through the `sys` package; every other package has a narrow `caps` list.

## Milestones

1. `marrow-init` boots in QEMU with a stock kernel and starts one container.
2. System services (udev, networking, NTP, SSH) as containers from a boot graph, plus a console container.
3. BurmillaOS-compatible `cloud-config` support for the common keys.
4. Garden's runner, Vessel and Bank run as Marrow system containers.
5. Benchmarks against BurmillaOS on the same VM: kernel-to-console time, idle memory, image size.
6. Atomic A/B upgrades.

## Experiments for later

- Bank (the registry) as a local pull-through cache inside Marrow.
- Live upgrades of `marrow-init` using Blood's hot-reload builds (`--emit dylib` with `--state-type`), if it can be made safe enough for PID 1.
