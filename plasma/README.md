# Plasma

A Blood package for native iOS, iPadOS and macOS apps that use Liquid Glass and follow Apple's [Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/) (HIG). The guidelines are enforced by the compiler wherever that's possible, and by tests everywhere else.

Plasma is **step 1** of the [workspace plan](../README.md). [Garden](../garden/README.md), our software factory, is its first app.

Why the name: plasma is the clear, translucent part of blood, as Liquid Glass is the translucent layer of Apple's interface.

![Garden for Mac, a Plasma app](../docs/shots/garden-mac-light.png)

## What exists

| Package | Job |
|---|---|
| `plasma` (`core/`), `caps: []` | The description of a screen, with the types that make guideline violations impossible to write |
| `plasma.mac` (`mac/`) | Draws it on macOS 26 with AppKit's own controls |
| `plasma.phone` (`phone/`) | Draws it on iOS 26 with UIKit's own controls |

Everything is Blood: there is no Swift, Objective-C or C. The plan was a renderer in SwiftUI. Blood turned out to call AppKit and UIKit directly, which leaves one language, no generated bindings and a smaller app. Apple's controls bring Liquid Glass, Dynamic Type, dark mode and VoiceOver with them. What this gives up is anything only SwiftUI has, and one renderer for both systems.

App packages hold no FFI, so they can't reach AppKit or UIKit around Plasma.

## Checking it

| Check | Command | Where |
|---|---|---|
| Every rule refuses a program that breaks it (11 of them), and a correct one compiles | `sh plasma/refusals/check.sh` | anywhere |
| Wording at run time: short, title-case button names and so on, on every Garden screen | `blood test` | anywhere |
| Layout: nothing clipped, controls at least 44 points, a VoiceOver name on each, on every screen of the app at the smallest, usual and largest text | `sh plasma/phone/photograph.sh APP ID OUT` | a Mac, on a simulated iPhone |
| Launch time and memory against Apple's apps | `checks plasma` (tools/checks) | a Mac |

Medians on GitHub's macOS 26 runner ([record](../docs/records/plasma.json)):

| | Garden | TextEdit | Calculator | Activity Monitor |
|---|---|---|---|---|
| Launch to window | 590 ms | 724 ms | 1012 ms | 888 ms |
| Memory | 24.8 MB | 33.8 MB | 39.6 MB | 37.3 MB |

These apps do more than Garden does. The comparison shows that Plasma adds little, not that Garden is the better editor.

## TestFlight

Every merge to `main` that changes the apps makes a [release](https://github.com/joe307bad/blood/releases), `v0.0.N` with the Mac app, and uploads build N of Garden for iPhone and Garden for Mac, for internal testers ([`main.yml`](../.github/workflows/main.yml)). The checks must pass first, and a small Linux job decides whether there is anything to upload, so no Mac time is spent finding out. It needs, once:

1. An app record in App Store Connect with **both the iOS and the macOS platform**. If its bundle ID isn't `com.joebad.garden`, set yours as the repository variable `GARDEN_BUNDLE_ID`.
2. An App Store Connect API key. Apple's cloud signing for distribution most likely needs the **Admin** role.
3. Four secrets: `APPLE_TEAM_ID`, `ASC_KEY_ID`, `ASC_ISSUER_ID`, and the key itself, from the machine that has it:

```sh
gh secret set ASC_KEY_P8 --repo joe307bad/blood < ~/Downloads/AuthKey_XXXXXXXXXX.p8
```

The Mac app is sandboxed, as TestFlight requires, with one exception: it may use `~/.garden`, where the command line keeps its database. Internal testing accepts that. App Store review may not, and a public release would need a shared app group instead.

## The design

The rest of this page is the full design. Of it, the 11 rules in [`refusals/`](refusals) and the layout audit above exist today; tabs, alerts, sheets, contrast checks and iPad layouts do not.

## What the compiler enforces

"Enforced by the compiler" covers four mechanisms, from strongest to weakest. Rules that depend on layout or real content can't be checked at compile time, so they run as tests, and [Garden](../garden/README.md) runs those on every change.

### 1. Types that can't express a violation

| HIG rule | How Plasma makes it a compile error |
|---|---|
| Use system colors so the app adapts to light, dark and high-contrast modes | There is no RGB color in the API, only a semantic `Color` enum: `.label`, `.secondaryLabel`, `.accent`, `.destructive`, and the rest of Apple's set |
| Support Dynamic Type | There are no point sizes, only text styles: `.largeTitle`, `.headline`, `.body`, `.caption` |
| Use consistent spacing | Spacing and padding take tokens, not numbers |
| Every meaningful image needs an accessibility label | Image and icon-button constructors require a label. A purely decorative image must say `.decorative` |
| Use SF Symbols correctly | Symbols are a generated enum (`Symbol.trash`), so a misspelled name doesn't compile |
| Alerts have clear roles | Alert buttons are typed by role (`.cancel`, `.destructive`, `.default`), and the constructors allow at most one cancel button |
| Destructive actions need confirmation | A destructive button can't be built without a `Confirmation` value |
| Tab bars are for navigation, not actions | A tab holds a destination view, never a message |

### 2. Linear types

| HIG rule | How |
|---|---|
| One clear primary action per screen | Each screen gets one linear `PrimaryAction` token that must be used exactly once, or explicitly given up with `.none()`. Two primary buttons, or a forgotten one, is a compile error |

### 3. Capabilities

| HIG rule | How |
|---|---|
| Use standard controls instead of custom look-alikes | App packages depend on Plasma without `allow_ffi`, so they can't reach AppKit, UIKit, Metal or Blood's custom-drawn `ui` package. `blood check` refuses an app that tries |
| Exceptions are visible | The only escape hatch is a separately granted `plasma.custom` package, which shows up in the app's manifest for review |

### 4. Compile-time evaluation of constants

When a value is a constant, Plasma checks it while compiling:

- Tab and toolbar labels stay short enough not to truncate on iPhone
- Titles follow Apple's capitalization style for the element type (title case for buttons and menus on macOS, for example)
- At most five tabs on iPhone; more must go in a "More" tab

Text that only exists at run time, such as data from a server, gets the same checks in `plasma.hig.audit` instead.

### 5. Tests (`plasma.hig.audit`)

Layout-dependent rules run headless in `blood test`, across Mac, iPhone and iPad sizes, light and dark mode, and every Dynamic Type size:

- Tap targets of at least 44 × 44 points on iPhone and iPad
- Text contrast of at least 4.5:1
- No truncated or overlapping text at the largest accessibility text sizes
- Every interactive element reachable by keyboard on Mac and by VoiceOver

### What stays with people

Tone of writing, icon design and whether a flow makes sense can't be automated. Garden tracks a short manual HIG review as a gate on each release.

## Limits

- Blood is pre-alpha and Apple's APIs change every year.
- Linking an app needs a Mac with Xcode 26. `plasma.core` and type-checking everything run anywhere.
- A press that destroys something stays disabled on iPhone, because that renderer can't ask for confirmation yet.
- Passing these checks isn't the same as passing App Store review.
