# blood

Rethinking containers and container operating systems from the ground up in [Blood](https://github.com/anomalyco/blood), a new systems language with compile-time capabilities, ownership checking and testable services.

| Code name | What it replaces | Folder | Status |
|---|---|---|---|
| **Vessel** | Docker (runtime, image store, CLI) | [`vessel/`](vessel/README.md) | Planning |
| **Marrow** | BurmillaOS (container-only Linux distribution), with a focus on performance | [`marrow/`](marrow/README.md) | Planning |
| **Bank** | A container registry (Docker Distribution, Harbor, zot) | [`bank/`](bank/README.md) | Optional, phase 4 |
| **Plasma** | Native iOS and macOS apps with Liquid Glass that follow Apple's Human Interface Guidelines | [`plasma/`](plasma/README.md) | Planning, independent track |

Why the names: a **vessel** carries blood, the way a container carries a process. **Marrow** is where blood is made: the base of the system that everything else grows from. A blood **bank** stores blood until it's needed, the way a registry stores images. **Plasma** is the clear, translucent part of blood, like Liquid Glass.

Vessel, Marrow and Bank share the container architecture below. Plasma is a separate track that shares only the workspace; see [`plasma/README.md`](plasma/README.md) for its plan.

> [!WARNING]
> Blood is pre-alpha (this plan was written against v0.0.23, December 2026). It has no backward compatibility before 1.0, its ownership checker has known gaps, and its TLS and cryptography are unaudited. Everything here is an experiment until Blood stabilizes.

---

## The thesis

Docker and BurmillaOS were designed around what Go and C made easy in 2013–2018. Blood makes different things easy, and some of them change the architecture, not just the language:

| Blood feature | What it unlocks for containers |
|---|---|
| **Per-package capabilities** (`caps`, `needs`, FFI gating) | The compiler proves which code can touch the kernel, the network or the file system. Privilege separation becomes a build-time fact, not a code-review hope. |
| **Services and `provide`** | The whole kernel boundary is one service with a live layer and a simulated layer. Most of the runtime is developed and tested on a Mac, without root or a VM. |
| **Linear types** (`std.os.Fd` is already linear) | Mounts, namespaces, cgroups and containers become values that must be released exactly once. Leaked mounts and orphaned cgroups turn into compile errors. |
| **Structured concurrency** (`scope`, `race`, `with_timeout`, cancellation) | Container supervision maps directly onto the language: "SIGTERM, wait 10 seconds, then SIGKILL" is a `with_timeout`, and stopping a pod is cancelling a scope. |
| **Model checking** (`pkg/verify`) and property tests | Lifecycle state machines, restart policies, garbage collection and upload sessions get proofs over every reachable state, not just example tests. |
| **Deterministic simulation** (`Tasks.Deterministic`, `SimClock`, `std/sim`) | Races and timeouts in the supervisor are reproducible with a seed and a replay token. |
| **io_uring, kTLS, sendfile/splice, probed with `std.sys.Caps`** | Fast paths for image pulls, layer unpacking and blob serving, with clean fallbacks when a kernel or seccomp policy refuses them. |
| **Static musl builds, no garbage collector, no runtime** | Small, fast-starting binaries suitable for PID 1 and an initramfs-only userland. |
| **Batteries** (`tar`, gzip/zstd, SHA-256 with CPU acceleration, `kv` LSM store, `http`, `grpc`, `yaml`, `otel`) | Most of what a container stack needs already exists in pure Blood. |

### What Blood doesn't have (yet)

- **No Linux container primitives in `std`.** There are no bindings for `clone3`, `unshare`, `setns`, `mount`, `pivot_root`, cgroup v2, seccomp, Landlock or capabilities. We write these ourselves, in one small package (see `sys` below), using the same raw-syscall pattern `std/sys/uring.blood` already uses.
- **No WebAssembly runtime.** Blood compiles *to* WebAssembly but can't run it, so Wasm workloads are out of scope for now.
- **Linux is required to run containers.** Development works on macOS through the simulated kernel layer, but real containers need a Linux VM (Lima, OrbStack or UTM) or a Linux machine.

---

## Shared architecture

Vessel, Marrow and Bank live in one Blood workspace and share packages. Each package's `caps` is the whole point: it shows, and the compiler enforces, exactly what that code may do.

```
                     ┌──────────────────────────────────────────────┐
                     │  sys   — the ONLY package with FFI            │
                     │  raw syscalls: clone3, mount, pivot_root,     │
                     │  cgroup v2, seccomp, landlock, pidfd          │
                     │  exposes: service Kernel { ... }              │
                     │  layers:  Kernel.Live  /  Kernel.Sim          │
                     └──────────────────────────────────────────────┘
                                        ▲ needs { Kernel }
  ┌──────────────┐   ┌──────────────┐   │   ┌──────────────┐   ┌──────────────┐
  │ oci          │   │ layer        │   │   │ runtime      │   │ distribution │
  │ caps: []     │   │ caps: []     │   │   │ caps: [...]  │   │ caps: [.Net] │
  │ image/runtime│   │ untrusted    │   │   │ create, run, │   │ registry     │
  │ spec types,  │   │ tar + gzip/  │   │   │ supervise,   │   │ client and   │
  │ digests      │   │ zstd → a     │   │   │ stop         │   │ server API   │
  └──────────────┘   │ plan of file │   │   └──────────────┘   │ (one @derive)│
                     │ operations   │   │                      └──────────────┘
                     └──────────────┘   │
          ┌─────────────────────────────┼──────────────────────────────┐
          ▼                             ▼                              ▼
   ┌─────────────┐              ┌──────────────┐                ┌────────────┐
   │   Vessel    │              │   Marrow     │                │    Bank    │
   │ CLI + store │              │ PID 1 + OS   │                │  registry  │
   └─────────────┘              └──────────────┘                └────────────┘
```

| Package | `caps` | Job |
|---|---|---|
| `sys` | FFI (`syscall` and a short symbol list) | The only code that talks to the kernel. Thin, audited, with linear handle types. Everything above it is safe Blood. |
| `oci` | `[]` | OCI image and runtime spec types, digests, manifest and config parsing. Pure: it can't do I/O at all. |
| `layer` | `[]` | Reads untrusted layer tarballs and returns a *plan* of file operations. It can't write a file, so a path-traversal bug in the parser can't escape the rootfs. A separate small applier with `.Fs` carries out the plan after checking it. |
| `runtime` | `.Process`, `.Clock`, `.Fs` + `needs { Kernel }` | Container lifecycle and supervision, as an OCI runtime (`create`, `start`, `kill`, `delete`, `state`). |
| `store` | `.Fs` | Content-addressed blob store plus metadata in `kv`. Shared by Vessel, Marrow and Bank. |
| `distribution` | `.Net` | OCI Distribution API, defined once with `@derive(http.Api)` to get both the client (Vessel, Marrow) and the router (Bank). |

### Three ideas that come out of this

1. **"Functional core, privileged shell", enforced by the compiler.** Parsing untrusted input (tarballs, manifests, configs, registry responses) happens in `caps: []` packages. The code that has real power is small and separately reviewable. In Docker that boundary exists only by convention.
2. **The kernel is a service, so the whole stack runs in simulation.** With `provide { Kernel.Sim, std.sys.MemFs, std.tasks.Tasks.Deterministic }`, a test can pull an image, create a container, kill it mid-start and check that every mount and cgroup was released, on a Mac, in milliseconds, with a replayable seed. Only a thin layer of integration tests needs real Linux.
3. **No daemon chain.** Docker runs `dockerd → containerd → containerd-shim → runc`: four processes talking gRPC. Blood's structured concurrency and capability boundaries let one process supervise containers safely, with an optional small per-container monitor only where it's needed for crash isolation. Fewer processes means faster starts and less to break.

---

## Plan

Each phase ends with something that works on its own and can be measured.

### Phase 0: Ground work (in progress)

- [x] Pick code names and write this plan
- [ ] Install Blood v0.0.23 and pin it in `workspace.blood`
- [ ] Set up a Lima VM (Linux arm64, cgroup v2, recent kernel) for integration tests
- [ ] Workspace skeleton: `workspace.blood`, empty `sys`, `oci`, `layer`, `runtime`, `store`, `distribution` packages with their `caps` set
- [ ] CI: `blood check`, `blood lint` and `blood test` on macOS (simulated) and Linux (real kernel)

### Phase 1: Vessel runtime, the `runc` replacement

- [ ] `sys`: namespaces, mounts, `pivot_root`, cgroup v2, `pidfd`, with linear handle types and a `Kernel.Sim` layer
- [ ] `runtime`: OCI runtime commands against an unpacked bundle
- [ ] Model-check the container lifecycle state machine with `pkg/verify`
- [ ] **Milestone:** `vessel-runc run` boots an unpacked Alpine bundle inside Lima
- [ ] **Measure:** pass rate on [opencontainers/runtime-tools](https://github.com/opencontainers/runtime-tools) validation; start latency against `runc`, `crun` and `youki`

### Phase 2: Vessel images and CLI

- [ ] `oci`, `layer`, `store`, `distribution` client: pull from Docker Hub and GHCR
- [ ] Overlay filesystem snapshots; io_uring-backed parallel layer unpacking
- [ ] `vessel pull`, `vessel run`, `vessel ps`, `vessel stop`, `vessel rm`, `vessel images`
- [ ] **Milestone:** `vessel run alpine echo hi` from a cold start
- [ ] **Measure:** pull and unpack time, and cold `run` time, against Docker and Podman

### Phase 3: Marrow, the performance-focused OS

- [ ] PID 1 written in Blood, embedding Vessel's runtime as a library (no System Docker)
- [ ] Boot in QEMU with a stock kernel and an initramfs of static Blood binaries
- [ ] System services as containers, started in parallel from a dependency graph
- [ ] BurmillaOS-compatible `cloud-config` and a `ros`-style config tool
- [ ] **Milestone:** boot to a console container in QEMU
- [ ] **Measure:** kernel-to-console time and idle memory, against BurmillaOS on the same VM

### Phase 4: Bank, the registry (optional)

- [ ] OCI Distribution server using the shared `distribution` and `store` packages
- [ ] **Milestone:** `vessel push` and `vessel pull` against a local Bank
- [ ] **Measure:** [OCI distribution-spec conformance](https://github.com/opencontainers/distribution-spec/tree/main/conformance) and blob throughput against `distribution` and `zot`

### Plasma track (runs in parallel)

- [ ] macOS window with a native toolbar, sidebar and Liquid Glass, driven by Blood state
- [ ] Same app on the iOS simulator through UIKit and an Xcode host project
- [ ] HIG rules as `blood test` checks
- [ ] A sample app that passes a manual HIG review on iPhone, iPad and Mac

### Later

- Atomic A/B upgrades for Marrow
- Running Bank inside Marrow as a local pull-through cache
- Rootless containers
- Kubernetes CRI support for Vessel

---

## Ground rules

- **Measure, don't claim.** Every performance or conformance number in a README links to the command that produced it. No "100% passing" without a reproducible run.
- **The kernel boundary stays small.** New FFI goes in `sys` only, and every syscall gets a simulated equivalent in `Kernel.Sim`.
- **Untrusted input goes through `caps: []` code first.**
- **Pin the Blood version** and upgrade on purpose, with `blood rewrite` where possible.

## Development

```sh
# Blood (macOS 15+ arm64 or Linux x86-64-v3/arm64); read install.sh before running it
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh && sh install.sh
export PATH="$HOME/.blood/bin:$PATH"

# Linux VM for real-kernel tests (macOS)
brew install lima && limactl start --name=blood template://default
```
