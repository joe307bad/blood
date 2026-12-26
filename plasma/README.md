# Plasma

Native iOS, iPadOS and macOS apps in Blood that use Liquid Glass and follow Apple's [Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/) (HIG).

Plasma is independent of the container projects: it shares the workspace, not the code. It can move to its own repository whenever that's more convenient.

Why the name: plasma is the clear, translucent part of blood, as Liquid Glass is the translucent layer of Apple's interface.

## Where Blood is today

Blood's [`ui`](https://github.com/anomalyco/blood/tree/dev/pkg/ui) package (v0.0.23) draws windows on the GPU with Metal on Apple platforms:

- **Glass behind the window is real.** On macOS 26 and later it places an `NSGlassEffectView` behind the whole window, falling back to `NSVisualEffectView` on older systems, plus a real vibrancy view behind sidebars.
- **Controls are not native.** Buttons, switches, fields, lists and toolbars are drawn by Blood itself. They don't get Liquid Glass, and they don't automatically get system behavior: Dynamic Type, standard menus and shortcuts, system accessibility, platform animations and the way controls adapt between iPhone, iPad and Mac.
- **iOS builds are static libraries.** Blood's Apple app targets only emit `staticlib`, so every iOS app needs a small Xcode host project around it.

Custom-drawn controls can imitate Apple's look but can't follow it: Liquid Glass refracts and adapts to content in ways that change between OS releases, and much of the HIG is behavior, not appearance.

## Approach: native controls, Blood logic

Plasma keeps Blood's app model (state, a `draw` function, messages and an `on` function) but renders through **real AppKit and UIKit controls**, bridged with Blood's [`objc`](https://github.com/anomalyco/blood/tree/dev/pkg/objc) package.

| Layer | Job |
|---|---|
| `plasma.core` (`caps: []`) | Platform-neutral description of the interface: navigation, toolbars, lists, forms, sheets, buttons, with HIG roles (primary, destructive, cancel) instead of colors and sizes |
| `plasma.appkit` | Maps it to AppKit: `NSToolbar`, `NSSplitView` sidebars, `NSGlassEffectView` and `NSGlassEffectContainerView`, menus, standard controls |
| `plasma.uikit` | Maps it to UIKit: navigation and tab bars, sheets, `UIGlassEffect`, standard controls |
| `plasma.hig` | Design tokens and checks: system fonts and text styles, spacing, SF Symbols by name, semantic colors, and HIG rules as tests |
| `plasma.host` | Xcode project templates for the iOS and macOS host apps, so `blood build` output becomes an installable app |

Liquid Glass then comes from the system wherever Apple applies it (toolbars, tab bars, sidebars, sheets, menus), and updates with each OS release without Plasma changing.

SwiftUI's glass modifiers can't be called from Blood, because SwiftUI is a Swift-only API. Plasma uses the Objective-C-visible AppKit and UIKit equivalents instead, and a small Swift shim in the host project if a SwiftUI-only feature turns out to be necessary.

## What Blood unlocks here

- **HIG rules as tests.** Because the interface is a plain Blood value, tests can check rules without running the app: tap targets of at least 44 × 44 points on iOS, a single primary action per view, destructive actions that need confirmation, every image labelled for accessibility, text that uses Dynamic Type styles.
- **Headless previews.** The same description renders in tests (`plasma.core` has no platform code), so layout bugs show up in `blood test` on any machine.
- **Contained native code.** Only `plasma.appkit` and `plasma.uikit` use FFI. App code using Plasma needs no `allow_ffi` beyond them.

## Milestones

1. A macOS window with a native toolbar, sidebar and Liquid Glass, driven by Blood state.
2. The same app description running on iOS in the simulator through `plasma.uikit` and a host project.
3. The `plasma.hig` checks running in `blood test`.
4. A real sample app (for example a checklist or notes app) that passes a manual HIG review on iPhone, iPad and Mac.

## Limits

- The HIG can't be fully automated. Tests catch rule violations; design review and App Store review still decide.
- Blood is pre-alpha, and Apple's APIs change every year. Expect breakage at each new OS release.
- Android, Linux and Windows are out of scope. Blood's own `ui` package remains the cross-platform option.
