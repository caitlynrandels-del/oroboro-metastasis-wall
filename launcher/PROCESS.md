# The manual process `oro` automates

This is a record of the packaging steps Caitlyn previously had to do by hand to go from a source file or AI snippet to something that actually runs. Each step is cited to a file in the public repos under `github.com/caitlynrandels-del` (clones reviewed in `/tmp/gscan` on November 17, 2026). Nothing here is invented to fill gaps. Past chat transcripts were not re-opened in this pass; the prior “From snippets to running apps” review and the repo files are the sources.

A compiled `.app` still cannot be produced on Linux. `oro` automates the project-file and simulator steps so that, on a Mac, they do not require the Xcode GUI.

## 1. Create an Xcode visionOS project and paste the Swift files in

**What she had to do.** Every visionOS README in the account tells her to start from an empty Xcode project and copy files into it. None of the public repos shipped a `.xcodeproj`, `.xcworkspace`, `Package.swift`, `project.yml`, or `Info.plist`. A search of `/tmp/gscan` on November 17, 2026 found no `.metal` shaders either.

- `VisionRxGuesstimate/README.md`, “How to build,” steps 1–3 (lines 14–16):

  > 1. Open Xcode and create a new **visionOS App** (SwiftUI).
  > 2. Replace the generated Swift files with the ones in this folder (or copy the code).
  > 3. Build and run on Apple Vision Pro or the visionOS Simulator.

  The same README lists a complete source tree (`VisionRxGuesstimateApp.swift`, `Models/`, `Views/`). `VisionRxGuesstimate/VisionRxGuesstimate/VisionRxGuesstimateApp.swift` already has `@main`. The only missing piece was the project file.

- `sky-ari-ai/sky-ari-OASIS-ULTIMATE/VISION_PRO_GUIDE.md`, Option 2, lines 30–32:

  > 1. Create new visionOS project in Xcode
  > 2. Add RealityKit + ARKit capabilities
  > 3. Copy VisionPro_SkyOasisBridge.swift into project

  The Swift file’s own header says “Save as SkyOasisBridge.swift in your visionOS Xcode project.” There is no `@main` App in that file (an `ImmersiveView` is defined; no App wrapper).

- `oroboro-relay/README.md` lists `OroboroRelayVisionOS.swift` as a “VisionOS / SwiftUI sketch.” The file has no `@main`, ends in a `#Preview { OroboroRelayView() }`, and constructs `OroboroNexus()` and `OroboroTranscriber()` (lines 28–29) that are not defined in the file or elsewhere in the repo.

**What oro does.** `oro vision <folder>` writes an XcodeGen `project.yml` and a real `*.xcodeproj` (including a shared scheme so `xcodebuild -scheme` works without first opening the GUI). If there is no `@main`, it writes a small App wrapper in a Generated directory and does not edit the original Swift. On a Mac it then runs `xcodebuild` for the visionOS Simulator, boots the simulator with `xcrun simctl`, installs, and launches. `--open` only opens Xcode. `--generate-only` stops after writing the project.

The ready-made package at `apps/VisionRxGuesstimate/` is that project, already generated, with her sources copied unmodified.

## 2. Rename HTML so a browser or GitHub Pages will open it

**What she had to do.** Several complete apps were saved under a name that will not open as a page:

| File | Why it fails |
| --- | --- |
| `Oroboro/index.html.txt` | Genesis v0.3 canvas stored with a `.txt` extension; double-clicking will not open it as HTML |
| `DnD_Widget_ChatGPT/indelx.html` | typo; a Pages site looking for `/index.html` 404s |
| `O.W.L.S/.html` | hidden file, no real name |
| `Oroboro-Widgets-KISS-Style-.../Index.html` | capital `I`; GitHub Pages is case-sensitive |
| Extensionless HTML documents such as `BROADWAY-PROJECTION-MASTER/Broadway Projection Master`, `Full-Interactive-React-App-Firefly-Edition-/Firefly ORB React Mini`, `OpenSourceDATASim/DataSim` | browsers and Pages do not treat them as `index.html` |

The contrast is `oroboro-relay/index.html` and `colorado-water-rights-assistant/index.html`, which already use the lowercase homepage name. The water-rights README (“Quick Start (Local)” and “Deploy as a Real Website”) is the packaging pattern to copy.

**What oro does.** `oro serve <file-or-folder>` (or plain `oro <path>`) detects those names and HTML content, copies the file to `.oro-build/serve/index.html` **without destroying the original**, links sibling assets, and serves with `python3 -m http.server`.

## 3. Serve the folder and open a browser, using a path that exists on this machine

**What she had to do.** Several READMEs still tell her to `cd` into a Windows OneDrive path from an earlier machine, then start a static server:

- `sky-ari-ai/sky-logistics-mesh/README.md` lines 12–13:

  ```bash
  cd "c:/Users/caitl/OneDrive/Desktop/Sky (Ari AI)/sky-logistics-mesh"
  python -m http.server 8000
  ```

- The same path pattern is in `sky-ari-ai/sky-logistics-mesh-v2/README.md` and `AegisMesh/README.md` (`c:/Users/caitl/OneDrive/Desktop/sky-logistics-app`).

`oroboro-relay/README.md` is simpler and correct for a local file: “Open `index.html` to interact with the prototype.” That still leaves her doing it by hand, and GitHub Pages was not enabled on that repo, so there was no official live URL.

**What oro does.** It serves from the folder you pass (the clone on the new Mac), binds to 127.0.0.1, picks a free port, and opens the browser when a display is available.

## 4. Turn on GitHub Pages by hand

**What she had to do.** Widget repos such as `wii` and `Wattson-Widget` already have Pages on and are live. `oroboro-relay` and `Oroboro` — the two most important running HTML apps — did not, and some enabled sites still 404 because of the filename problems in section 2.

**What oro does.** `oro deploy <repo>` calls `gh api` to enable Pages on the current branch, path `/`. It only runs when that command is typed. It does not commit or rename files; if `index.html` is missing it warns that the site will 404.

## 5. Run Python launchers that point at files that are not in the repo

**What she had to do.** `State-Engine-Interface/run_desktop.py` lines 25–28 build `cockpit/index.html` and open it in a browser. The extensionless file `Open Native App` does the same with a `webview` window. There is no `cockpit/` directory in the repo. `api/oroboro_api.py` line 11 does `from engine.world import World`, but the file on disk is `engine/World.py` — a case mismatch that fails on a case-sensitive disk (and on this Linux box).

**What oro does.** `oro python <path>` runs the entry point and prints warnings for those missing or mis-cased references before the process fails less clearly on its own.

## Mapping, short form

| Manual step | Source | oro command |
| --- | --- | --- |
| Create a visionOS Xcode app and paste Swift in | `VisionRxGuesstimate/README.md` lines 14–16; `VISION_PRO_GUIDE.md` lines 30–32 | `oro vision <folder>` |
| Add `@main` when the sketch has only a View | `OroboroRelayVisionOS.swift` (no `@main`); `VisionPro_SkyOasisBridge.swift` | generated `Generated/OroGeneratedApp.swift`, sources untouched |
| Build, pick a simulator, Run in the GUI | same READMEs, step 3 | `xcodebuild` + `xcrun simctl boot/install/launch` |
| Rename `index.html.txt` / typo / hidden HTML | `Oroboro/index.html.txt`, `indelx.html`, `O.W.L.S/.html`, `Index.html` | `oro serve` copy-to-`index.html` |
| `cd` a Windows path, `python -m http.server`, open the browser | sky-logistics and AegisMesh READMEs | `oro serve` / `oro <folder>` |
| Enable GitHub Pages in the repo settings | contrast: live `wii` / `Wattson-Widget` vs `oroboro-relay` | `oro deploy` (explicit only) |
| Notice a missing cockpit or import case bug | `run_desktop.py` line 25; `api/oroboro_api.py` line 11 vs `engine/World.py` | `oro python` warnings |

## What was not found

- No existing launcher, Makefile, or XcodeGen spec in the public Oroboro / VisionRx / Relay / State-Engine trees.
- No Metal shaders.
- No Pip Window source tree and no `etc.mp4` on this computer (those were already reported missing in earlier work).
- ChatGPT / Gemini / Meta AI chats were not available to this review, so any build notes that exist only there are not cited.
