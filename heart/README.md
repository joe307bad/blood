# Heart

Our software factory: a native macOS and iOS app, built with [Plasma](../plasma/README.md), that manages the remaining work across this workspace and is in charge of quality assurance, including orchestrating end-to-end tests.

Heart is **step 2** of the [workspace plan](../README.md). It's the product we use to build our products: Vessel, Marrow and Bank are developed through it.

Why the name: the heart pumps blood to everything else and keeps it moving.

## What it does

### 1. Remaining work

- The roadmap from the [workspace plan](../README.md), as phases, milestones and tasks
- **GitHub Issues and milestones are the source of truth**, so work stays visible on GitHub, in CI and in pull requests. Heart is a faster, richer client on top
- Every milestone has **quality gates**: the test suites, conformance runs and benchmarks that must pass before it counts as done. Heart shows what's left as "tasks open + gates failing", not a checklist someone ticked

### 2. Quality assurance

Heart runs every kind of test the workspace needs, from one place:

| Job | Where it runs |
|---|---|
| `blood check`, `blood lint`, `blood test` | `blood-toolchain` container |
| `plasma.hig.audit` (headless HIG checks) | Container |
| Plasma and Heart app builds; UI tests on Mac and in iOS simulators (`xcodebuild`, `simctl`) | The Mac directly: Apple apps can't build or run in containers |
| Vessel integration and OCI runtime conformance | Linux VM (Lima), in containers |
| Marrow boot tests | QEMU in a container, checking the serial console |
| Bank and OCI distribution conformance | Containers |
| Benchmarks with regression gates (`blood profile --compare`) | Pinned machine, so results are comparable |

What Blood adds:

- **One-click replay of failures.** Blood's property tests and deterministic simulations print a replay token for each failure. Heart stores them, so a flaky or random failure from last week reproduces exactly, on demand.
- **Flaky-test detection.** Failures that don't reproduce on replay are flagged, not silently retried.
- **Numbers with receipts.** Every benchmark or conformance figure a README quotes links to the Heart run that produced it.

### 3. Later: agents

Heart can hand a task to a coding agent in its own git worktree, then run the task's gates before anything is proposed as a pull request. A person still reviews and merges. This comes after the QA runner is trustworthy, not before.

## Architecture

```
  Heart for macOS (Plasma)        Heart for iOS (Plasma)
  the control room                companion: status, failure
  work, runs, gates, replays      notifications, approvals
          │                                │
          └──────────┬─────────────────────┘
                     ▼ API defined once with @derive(http.Api)
          heart.server + heart.runner     container image `heart`
          job scheduler, history (bsqlite), GitHub sync via `gh`
                     │
    ┌────────────────┼──────────────────┬──────────────────┐
    ▼                ▼                  ▼                  ▼
 containers     Lima VMs (Linux)    QEMU (Marrow)    Xcode + simulators
                                                     (on the Mac host)
```

| Package | `caps` | Job |
|---|---|---|
| `heart.core` | `[]` | Plans, milestones, gates, job definitions, results. Pure, so all the logic is testable |
| `heart.runner` | `.Process`, `.Fs`, `.Clock` | Runs jobs: containers, VMs, QEMU, `xcodebuild`. Its scheduler is model-checked with `pkg/verify` (no job runs twice, cancelled runs clean up, gates never pass on partial results) |
| `heart.server` | `.Net`, `.Db` | The API and run history. The same `@derive(http.Api)` definition generates the client the apps use |
| `heart.app` | via Plasma | The macOS and iOS apps, written only in Blood with Plasma |

**Credentials stay out of Blood's TLS.** Blood's TLS is unaudited, so Heart talks to GitHub through the `gh` command-line tool rather than with a token over Blood's HTTP client. The iOS app reaches the server over the local network or a private VPN such as Tailscale, not the open internet.

## Bootstrapping

Heart needs Plasma for its interface, and Plasma needs Heart's QA. So Heart starts as a **command-line tool** in Phase 0: `heart check` runs the workspace's checks in containers and records the results. It gains the Mac app once Plasma can render one, and the iOS app after Plasma's iOS renderer lands.

## Milestones

1. `heart` command-line tool: runs `blood check`, `blood lint` and `blood test` in `blood-toolchain` and records history.
2. Heart for macOS: the roadmap synced with GitHub, live QA runs and gates.
3. Replay of stored failures and flaky-test detection.
4. Heart for iOS: status, notifications on failure, approvals.
5. Heart tracks and tests its own development and Plasma's, and passes `plasma.hig.audit` on Mac, iPhone and iPad.
6. Lima, QEMU and conformance jobs added as Vessel, Marrow and Bank start.
