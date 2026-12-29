# Vessel

Docker, rewritten in Blood. A container runtime, image store and CLI with no daemon chain, where the compiler enforces which code can touch the kernel.

See the [workspace plan](../README.md) for the shared architecture and phases.

![Vessel running containers, on Marrow](../docs/shots/vessel.png)

## What exists

`vessel pull|run|ps|stop|rm|images…` and `vessel-runc`, an OCI runtime. No daemon. Its use cases, [Robot tests and benchmarks](../.garden/vessel) run in an isolated container: `robot .garden/vessel/tests` and `sh .garden/bench.sh vessel`. Medians on an i7-6700 ([record](../docs/records/vessel.json)):

| | Vessel | Rivals |
|---|---|---|
| OCI runtime, `run` of `/bin/true` | 7.8 ms | crun 14.4 ms, runc 45.3 ms |
| `run --rm` | 13.6 ms | Docker 288.9 ms, Podman 180.0 ms |
| Pull and unpack `python:3-slim` | 792 ms | Docker 1491 ms, Podman 1367 ms |
| Memory for 10 idle containers | 3.1 MB | Docker 255 MB, Podman 186 MB |

Every tool used host networking. Docker does more for its time: a daemon with an API, log collection and a stricter system call filter. youki was measured apart from this record: 27.0 ms against Vessel's 4.1 ms.

**Conformance.** Of 58 [OCI runtime tests](https://github.com/opencontainers/runtime-tools), Vessel passes 17, skips 20 and fails 21. In the same setup crun passes 16, youki 12 and runc 12, so many of the failures belong to the suite or the setup. It is not a clean pass.

**A simulated kernel.** `sys.Kernel.Sim` keeps files, descriptors, processes and cgroups in memory, so `blood test runtime` needs no Linux. Its tests fail every single kernel call of a launch in turn, and hold two promises: `launch` leaves nothing behind, and if any step of the sandbox fails the program never starts. They found a leaked descriptor that no test on a real kernel had.

### Limits

- The system call filter lists what is refused; Docker's lists what is allowed, which is safer.
- `--memory` allows no swap, where Docker allows as much again.
- Networking is host or none. No volumes beyond binds, no build, no zstd layers.
- Not tested: terminals, user namespaces, pause and resume, running under `dockerd`.
- Of the kernel handles, `Container` and `Cgroup` are linear. Mounts and namespaces are not.

The rest of this page is the original design.

## What it replaces

| Docker piece | Vessel equivalent |
|---|---|
| `runc` | `vessel-runc`: OCI runtime built on the `runtime` and `sys` packages |
| `containerd` + `containerd-shim` | The `runtime` package, supervising containers with structured concurrency in one process |
| `dockerd` | Not needed for the CLI. An optional API server can come later, generated with `@derive(http.Api)` |
| Image store, snapshotter (BoltDB + overlay) | `store` (content-addressed blobs + `kv` metadata) and overlay snapshots |
| `docker` CLI | `vessel` CLI |

## Design

- **One kernel package.** All syscalls (`clone3`, `unshare`, `setns`, `mount`, `pivot_root`, cgroup v2, seccomp, `pidfd`) live in `sys`. Everything else in Vessel is safe Blood with no FFI.
- **Linear kernel handles.** `Namespace`, `Mount`, `Cgroup` and `Container` are `linear`: the compiler refuses code that forgets to release one, which rules out leaked mounts and orphaned cgroups.
- **Supervision as structured concurrency.** Each container runs in its own `scope`. `vessel stop` is SIGTERM inside a `with_timeout`, followed by SIGKILL. Cancelling the scope cleans up everything the container created.
- **Untrusted layers can't write files.** The `layer` package (`caps: []`) parses tarballs into a plan of file operations. A small, separately tested applier checks every path stays inside the rootfs before doing anything.
- **Fast paths that degrade cleanly.** io_uring for parallel layer unpacking and `copy_file_range`/reflinks for snapshots, each probed with `std.sys.Caps` and falling back when refused.
- **Mostly testable on a Mac.** `provide { Kernel.Sim, std.sys.MemFs, std.tasks.Tasks.Deterministic }` runs the full lifecycle in simulation. Real-kernel tests run in a Lima VM.

## Milestones

1. `vessel-runc run` boots an unpacked Alpine bundle in Lima.
2. Pass the [OCI runtime-tools](https://github.com/opencontainers/runtime-tools) validation suite; publish the pass rate with the command that produced it.
3. `vessel pull alpine` from Docker Hub, then `vessel run alpine echo hi`.
4. Vessel builds and runs the workspace's own images (`vessel`, `garden`, `blood-toolchain`), replacing Docker in CI.
5. Benchmarks against `runc`, `crun`, `youki`, Docker and Podman: container start latency, pull and unpack time, memory.

## Not yet

Networking beyond host and none modes, volumes, Compose, BuildKit, rootless mode and Kubernetes CRI. Each one is a later, separate decision.
