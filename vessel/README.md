# Vessel

Docker, rewritten in Blood. A container runtime, image store and CLI with no daemon chain, where the compiler enforces which code can touch the kernel.

See the [workspace plan](../README.md) for the shared architecture and phases.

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
