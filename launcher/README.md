# oro — from a file to a running app

`oro` is a small launcher for Caitlyn Randels' Oroboro / visionOS work. It does the packaging steps that used to be manual: fix an HTML filename so a browser will open it, serve the page, generate an Xcode project from a folder of Swift files, and (on a Mac) build and launch the app in the Vision Pro simulator — without clicking around in the Xcode GUI.

It lives on this computer as `/workspace/oroboro-launcher/`. You run it on your Mac. **A compiled `.app` cannot be built on Linux.**

## Simple version

1. Copy this whole `oroboro-launcher` folder onto your Mac (not just the `oro` script).
2. Make `oro` easy to run:

```bash
mkdir -p ~/bin
ln -sf /path/to/oroboro-launcher/oro ~/bin/oro
chmod +x /path/to/oroboro-launcher/oro
# add ~/bin to PATH if it is not already, e.g. in ~/.zprofile:
#   export PATH="$HOME/bin:$PATH"
```

Or: `sudo cp -R /path/to/oroboro-launcher /usr/local/lib/oroboro-launcher` and `sudo ln -sf /usr/local/lib/oroboro-launcher/oro /usr/local/bin/oro`.

3. Check what is installed:

```bash
oro doctor
```

4. For the eyesight-test app, this is the one command that should produce a running simulator app on a Mac with Xcode and the visionOS platform:

```bash
oro vision /path/to/VisionRxGuesstimate
```

A ready-to-open copy (sources plus an Xcode project) is already in:

- folder: `apps/VisionRxGuesstimate/`
- zip:    `VisionRxGuesstimate-xcode.zip`

Unzip the zip on your Mac, then either run `oro vision` on that folder or double-click `VisionRxGuesstimate.xcodeproj` and press Run (Apple Vision Pro simulator).

## Examples using the real repos

```bash
# Web: oroboro-relay already has a lowercase index.html
oro ~/src/oroboro-relay

# Web: Genesis v0.3 is stored as index.html.txt — oro copies it to
# index.html in a serve folder and does not rename or delete the original
oro ~/src/Oroboro/index.html.txt

# Same for typo / hidden / capital names (indelx.html, .html, Index.html)
oro ~/src/DnD_Widget_ChatGPT
oro ~/src/O.W.L.S
oro ~/src/Oroboro-Widgets-KISS-Style-...

# Python: warns if referenced files are missing (e.g. cockpit/index.html)
oro python ~/src/State-Engine-Interface

# visionOS: generate the project, build, boot the Vision Pro simulator, launch
oro vision ~/src/VisionRxGuesstimate

# Just write the Xcode project, or just open it
oro vision --generate-only ~/src/VisionRxGuesstimate
oro vision --open ~/src/VisionRxGuesstimate

# Enable GitHub Pages (only when you type deploy; oro run will not do this)
oro deploy ~/src/oroboro-relay
```

`make` wrappers: `make doctor`, `make vision SRC=/path/to/VisionRxGuesstimate`, `make run SRC=...`.

## What it does for each kind of input

**HTML.** If the file is already `index.html`, it is served from its folder with `python3 -m http.server` (bound to 127.0.0.1). If the name will not open as a homepage (`index.html.txt`, `indelx.html`, hidden `.html`, `Index.html`, or an extensionless HTML “React Artifact”), oro copies it to `.oro-build/serve/index.html`, leaves the original alone, and also links sibling JS/CSS so relative paths still work. On a Mac it opens the browser; on a machine with no display it just prints the URL.

**Python.** It runs `run_desktop.py`, `main.py`, `server.py`, or `app.py`, and warns about missing files those scripts open (the State-Engine cockpit is the known case) and about `engine.world` vs `engine/World.py` case mismatches.

**Swift / visionOS.** It scans the folder (never editing your sources), writes an XcodeGen `project.yml` and a real `.xcodeproj` with a shared scheme, includes `.metal` files and asset catalogs if they exist, and generates a small `@main` App wrapper in a Generated folder only when no `@main` is present (for example `OroboroRelayVisionOS.swift`). Then, on a Mac, it runs `xcodegen` if you have it (`brew install xcodegen` — oro will offer), otherwise uses the project it just wrote, then `xcodebuild` for the visionOS Simulator, `xcrun simctl boot`, install, and launch. `--mac` and `--ios` switch the target. `--open` stops at opening Xcode.

`oro doctor` checks Xcode / CLT, `xcodebuild`, the visionOS SDK and runtime, `xcodegen`, `gh`, and `python3`, and prints the exact install command for anything missing.

`oro --dry-run …` prints the steps without writing or running them.

## VisionRxGuesstimate — is this the latest eyesight app?

Yes. Among the public repos under `caitlynrandels-del`, it is the most recent vision / eyesight app:

| Tree | Git author date (America/Denver) | What it is |
| --- | --- | --- |
| **VisionRxGuesstimate** | **Tue Nov 17, 2026, 3:18:50 p.m.** | Complete SwiftUI visionOS prototype: Landolt C acuity, blur match, astigmatism fan, results. Has `@main`. |
| oroboro-relay (`OroboroRelayVisionOS.swift`) | Sat Nov 14, 2026 | ATC Relay SwiftUI sketch, no `@main`, undefined types |
| sky-ari-ai (`VisionPro_SkyOasisBridge.swift`) | last repo commit Sun Aug 2, 2026 | Sky Oasis bridge sketch, no `@main` |

`colorado-water-rights-assistant` was pushed later the same afternoon (3:47 p.m.) but is a web research tool, not an eyesight or visionOS app.

The VisionRx sources do **not** use the camera, AVFoundation, or ARKit. The in-app copy says it “uses only the Vision Pro display and your responses.” The generated project therefore does **not** add an `NSCameraUsageDescription`. It does add hands-tracking and world-sensing usage strings because this is a visionOS app.

## Physical Vision Pro (not the simulator)

The one-command path above is for the **simulator**. Installing on a physical headset is a short extra checklist, and it needs a signing identity:

1. On the Mac, open Xcode once and sign in with your Apple ID (Xcode > Settings > Accounts). A free Apple ID is enough for your own device; a paid Developer Program account is needed for some distribution.
2. Set your Team ID so oro / xcodebuild can sign:
   `export DEVELOPMENT_TEAM=YOUR10CHARID`
   (or `oro vision --team YOUR10CHARID …`). The Team ID is in the Apple Developer membership page or in Xcode’s account details.
3. On the Vision Pro: Settings > General > Developer, turn on **Developer Mode**, then restart if asked.
4. Connect the headset to the Mac (network / cable as Xcode currently requires), trust the computer, and pick the device as the xcodebuild destination instead of the simulator. The first run will prompt you to trust the developer on the headset.
5. oro’s default simulator build uses `CODE_SIGNING_ALLOWED=NO`, which will not install on a device. Once `DEVELOPMENT_TEAM` is set, oro passes that through as `CODE_SIGN_STYLE=Automatic`.

oro does not automate Apple ID sign-in, Developer Mode, or device pairing. Those are one-time steps on the Mac and the headset.

## Expert notes

- Bundle id default is `com.caitlynrandels.<AppName>`. Override with `--bundle-id` or `ORO_BUNDLE_PREFIX`.
- Generated files default to `<project>/.oro-build/`. `--in-place` writes `project.yml` and the `.xcodeproj` next to the sources (the ready-made VisionRx package was built that way). `--build-dir DIR` overrides the location. Original Swift / HTML / Python files are never overwritten.
- If `xcodegen` is on your PATH, oro runs it after writing `project.yml` so you get a standard XcodeGen project. If it is not, the hand-written `project.pbxproj` + shared scheme is enough for `xcodebuild -scheme …` without opening the Xcode GUI first.
- `oro deploy` only enables GitHub Pages with `gh api` (POST `/repos/:owner/:repo/pages`). It does not commit, push, or rename files. If the homepage is still `index.html.txt` or `indelx.html`, Pages will 404 until you commit a lowercase `index.html`.
- Missing Swift types are reported, not invented. `oroboro-relay`’s `OroboroRelayVisionOS.swift` constructs `OroboroNexus` and `OroboroTranscriber` that are not defined in that file, so a simulator build of that sketch will fail until those types exist.
- Deployment target defaults: visionOS 2.0, iOS 17, macOS 14. Override with `ORO_VISIONOS_VERSION`, `ORO_IOS_VERSION`, `ORO_MACOS_VERSION`.
- No `.metal` files, `Package.swift`, or checked-in `.xcodeproj` were found in the public clones used to design this tool. If you add shaders or asset catalogs later, oro will include them.
- Windows OneDrive paths in some READMEs (`c:/Users/caitl/OneDrive/Desktop/...`) are ignored; oro serves from the folder you pass.

## Limitations

- **Linux cannot compile the `.app`.** This tree can generate `project.yml` and a `.xcodeproj`, serve HTML, and run Python. `xcodebuild` and the Vision Pro simulator only exist on a Mac with Xcode.
- Physical Vision Pro install needs signing and a Developer Mode headset, as above.
- Unity / C# trees (the Sky Oasis `VisionPro_Bridge.cs` set) are not handled.
- oro will not invent missing UI (for example `State-Engine-Interface/cockpit/index.html`) or missing Swift types.
- GitHub Pages enablement requires `gh` to be installed and authenticated, and an explicit `oro deploy`.

## Layout of this folder

```
oroboro-launcher/
  oro                  # the launcher (bash 3.2, macOS-friendly)
  lib/gen_xcode.py     # project.yml + .xcodeproj generator (required sibling)
  Makefile
  README.md
  PROCESS.md           # the old manual steps, with file citations
  apps/VisionRxGuesstimate/   # ready-to-open eyesight-test package
  VisionRxGuesstimate-xcode.zip
```
