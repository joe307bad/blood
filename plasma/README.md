# Plasma

A Blood package for native iOS, iPadOS and macOS apps that use Liquid Glass and follow Apple's [Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/) (HIG). The guidelines are enforced by the compiler wherever that's possible, and by tests everywhere else.

Plasma is **step 1** of the [workspace plan](../README.md). [Garden](../garden/README.md), our software factory, is its first app.

Why the name: plasma is the clear, translucent part of blood, as Liquid Glass is the translucent layer of Apple's interface.

## Where Blood is today

Blood's own [`ui`](https://github.com/anomalyco/blood/tree/dev/pkg/ui) package (v0.0.23) draws windows itself with Metal. On macOS 26 and later it puts a real `NSGlassEffectView` behind the window, but its buttons, fields, lists and toolbars are drawn by Blood. They don't get Liquid Glass and don't behave like Apple's controls: no automatic Dynamic Type, standard menus and shortcuts, system accessibility or iPhone-to-Mac adaptation. Custom-drawn controls can imitate Apple's look, but much of the HIG is behavior, and Liquid Glass changes with every OS release.

So Plasma doesn't draw anything itself.

## Architecture: Blood describes, SwiftUI renders

```
  your app (Blood, no FFI)
      │  state, draw(), on(msg)
      ▼
  plasma.core          caps: []    typed view description + HIG rules as types
      │  view tree (generated C ABI)
      ▼
  plasma.swiftui       Swift       one generic renderer, written once
      │
      ▼
  SwiftUI ──▶ real controls, Liquid Glass, Dynamic Type, VoiceOver, menus
```

| Package | Language | Job |
|---|---|---|
| `plasma.core` | Blood, `caps: []` | The view description (navigation, sidebars, toolbars, lists, forms, sheets, alerts, buttons) and the types that make HIG violations impossible to write. Pure: no I/O, no platform code. |
| `plasma.hig` | Blood, `caps: []` | Design tokens, SF Symbols as a generated enum, constant checks, and `plasma.hig.audit` for the rules that need layout. |
| `plasma.bridge` | Blood + `blood-swift` | Sends the view tree and messages across the C ABI. [`blood-swift`](https://github.com/anomalyco/blood/tree/dev/tools/blood-swift) generates the Swift package from the compiler's own header, so the two sides can't drift apart. |
| `plasma.swiftui` | Swift | A single generic renderer that turns the view tree into SwiftUI, with `.glassEffect()` and `GlassEffectContainer` where the HIG calls for them. App authors never touch it. |
| `plasma.host` | Xcode templates | Host app projects for macOS and iOS, since Blood's Apple app targets build static libraries. |

**Targets:** macOS 26 and iOS/iPadOS 26 or newer, the first releases with Liquid Glass. No fallback for older systems.

**Why SwiftUI and not AppKit and UIKit:** one renderer serves Mac, iPhone and iPad; SwiftUI gets new Liquid Glass features first; and some of them, like the `.glassEffect()` modifier, exist only in SwiftUI. Blood can't call Swift directly, so the renderer is the one piece of Swift in Plasma.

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

## Milestones

1. `plasma.core` with the type-level rules, and a test for every rule proving that a violating program is refused.
2. The SwiftUI renderer on macOS: a window with a sidebar, toolbar and Liquid Glass, written only in Blood.
3. `plasma.hig.audit` running headless, in a container, in CI.
4. iOS and iPadOS through the same renderer and an Xcode host project.
5. Garden, built entirely with Plasma, passes the audit on Mac, iPhone and iPad.

## Limits

- Blood is pre-alpha and Apple's APIs change every year. Expect breakage at each new OS release.
- The renderer is Swift, so building a Plasma app needs a Mac with Xcode 26 or newer. `plasma.core`, `plasma.hig` and the audit are plain Blood and run anywhere, including in containers.
- Android, Linux and Windows are out of scope. Blood's `ui` package remains the cross-platform option.
- Passing Plasma's checks isn't the same as passing App Store review.
