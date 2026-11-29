# idler

> **AI-assisted project.** This codebase was created with [Claude](https://claude.com/claude-code)
> (Anthropic), directed and reviewed by a human author. Every saver is checked
> by an offline harness that drives the real plugin class in a headless GL
> context: it renders frames and checks the mesh each saver builds, that every
> saver draws at five different times including zero, that no control is dead,
> and (for the two savers that grow) that a frame reached by replaying the
> clock is **byte-identical** to the same frame rendered cold (see
> [Status](#status)). I've loaded both plugins into Resolume and run them; what
> *hasn't* been checked there is listed under [Status](#status). Check it in
> your own rig before you trust it in a show.

The Windows 95/98 screensaver suite, rebuilt as a generator for Resolume
Arena/Avenue, for every show that's ever wanted to look like an unattended
office PC in 1998.

The [project page](https://stoatworks-labs.com/software/idler/) has the downloads, the [user guide](https://stoatworks-labs.com/software/idler/guide/), the video and the [browser demo](https://idler-demo.stoatworks-labs.com/).

Eleven savers in one plugin, the flat ones that shipped with Windows and the
OpenGL ones that came with Plus! and became stock in 98:

| | |
|---|---|
| **Mystify** | Bouncing polygons trailing their own history |
| **Beziers** | The same motion, drawn as curves |
| **Curves and Colors** | A spirograph drawing itself on a rotating palette |
| **Flying Windows** | The four-pane logo streaming out of the screen |
| **Flying Through Space** | The starfield |
| **Scrolling Marquee** | A text banner crossing the frame |
| **3D Maze** | A first-person walk down brick corridors |
| **3D Pipes** | Plumbing growing into a box, teapots and all |
| **3D Flying Objects** | Lit solids tumbling past |
| **3D FlowerBox** | A polyhedron morphing on the spot |
| **3D Text** | Extruded lettering, turning |

It ships as two plugins: **Idler**, a source, and **Idler Mask**, an effect that
draws the saver over the incoming clip, or reveals, hides or tints the clip
through it.

[![Idler — the Windows 95/98 screensavers, rebuilt for Resolume](docs/video-thumb.png)](https://www.youtube.com/watch?v=r_ZPnHM8-NY)

*[Watch the tour](https://www.youtube.com/watch?v=r_ZPnHM8-NY) (58 seconds, all
eleven savers). It's all the real plugin. An FFGL plugin doesn't have a window to
film, so the footage is rendered by the plugin's own harness from a cue sheet in
this repo (`tools/video.cues`) rather than filmed off a screen.*

<!-- downloads:start -->

## Download

**[v1.0.12](https://github.com/stoatworks-labs/idler/releases/tag/v1.0.12)** — prebuilt for macOS, Windows and Linux. Pick your platform:

<details>
<summary><b>macOS</b> — Universal (Apple Silicon + Intel)</summary>

| Build | Download | Size |
| --- | --- | --- |
| Universal (Apple Silicon + Intel) · .dmg disk image | [`idler-1.0.12-macos-universal.dmg`](https://github.com/stoatworks-labs/idler/releases/download/v1.0.12/idler-1.0.12-macos-universal.dmg) | 707 KB |
| Universal (Apple Silicon + Intel) · .zip archive | [`idler-macos-universal.zip`](https://github.com/stoatworks-labs/idler/releases/latest/download/idler-macos-universal.zip) | 626 KB |
| Universal (Apple Silicon + Intel) · .zip archive (OpenFX — Resolve, Vegas, Nuke) | [`idler-ofx-macos-universal.zip`](https://github.com/stoatworks-labs/idler/releases/latest/download/idler-ofx-macos-universal.zip) | 343 KB |

</details>

<details>
<summary><b>Windows</b> — x64</summary>

| Build | Download | Size |
| --- | --- | --- |
| x64 · .exe installer | [`idler-1.0.12-windows-x86_64-setup.exe`](https://github.com/stoatworks-labs/idler/releases/download/v1.0.12/idler-1.0.12-windows-x86_64-setup.exe) | 306 KB |
| x64 · .zip archive | [`idler-windows-x86_64.zip`](https://github.com/stoatworks-labs/idler/releases/latest/download/idler-windows-x86_64.zip) | 383 KB |
| x64 · .zip archive (OpenFX — Resolve, Vegas, Nuke) | [`idler-ofx-windows-x86_64.zip`](https://github.com/stoatworks-labs/idler/releases/latest/download/idler-ofx-windows-x86_64.zip) | 127 KB |

</details>

<details>
<summary><b>Linux</b> — x64</summary>

| Build | Download | Size |
| --- | --- | --- |
| x64 · .zip archive (OpenFX — Resolve, Vegas, Nuke) | [`idler-ofx-linux-x86_64.zip`](https://github.com/stoatworks-labs/idler/releases/latest/download/idler-ofx-linux-x86_64.zip) | 811 KB |

</details>

All builds, checksums and release notes: [github.com/stoatworks-labs/idler/releases](https://github.com/stoatworks-labs/idler/releases).

macOS builds are signed and notarised and open normally. The Windows builds are unsigned, so SmartScreen warns once.

<!-- downloads:end -->

## Why it is not just nostalgia

Every saver is a **pure function of (time, seed)**. Nothing integrates a
velocity, and nothing remembers the previous frame.

That's what makes the plugin usable in a show:

- **It can't drift.** Resolume's frame rate drops when the show gets heavy, and
  a saver that slowed down under load would come apart from the music.
- **Beat sync is free.** Time is just a number, so handing it the host's bar
  position locks the animation with no second code path.
- **Phase is scrubbable and keyframable.** Drag it and the picture goes where
  you dragged it, including for 3D Pipes: the network grows to wherever you
  put the slider.

The two savers that really do grow, Pipes and Maze, get there by
**deterministic replay** from the seed, so the same composition builds the same
pipe network on the show laptop and the rack machine.

## Controls

Eleven savers share one parameter list: seven generic scene controls (Density,
Complexity, Size, Length, Line Width, Variation, Shading) that each saver maps
to whatever it has that's analogous, plus motion, camera, colour and the
Mask/Mix output pair.

**Start from a preset.** The first eleven presets are each saver set up the way
it actually ran. Picking a saver from the dropdown alone gives you that saver
driven by whatever the sliders happen to say, which often isn't what it looked
like on the machine. The remaining presets are looks that were never on
anybody's monitor: a wireframe maze over transparency, a hyperspace starfield,
pipes as a tinted overlay.

Colour Mode is worth knowing about: **Classic** is each saver's own palette as it
was, and **Tint**, **Spread** and **Cycle** put the whole suite under one colour scheme,
which is what makes any of it usable behind a band.

On **Idler Mask** the saver's own opacity is called **Saver Opacity**. Arena puts
an Opacity of its own on every effect, and a plugin control with the same name
can't be reached past it. The source keeps the name Opacity.

## Presets in Resolume's menu

From v1.0.12 the presets are also in **Resolume's own preset menu**, the
dropdown at the top of the panel, on both plugins: the fifteen from the Preset
control, which also set the Preset control so the two agree, and four the
Preset control doesn't have, each built on one saver's own preset:

- **FlowerBox Wireframe**: the FlowerBox as a wireframe, cycling colour.
- **Beziers Neon**: Beziers in a magenta spread, thicker and longer.
- **Objects Wireframe**: the flying objects as amber wireframes.
- **Curves Cycle**: Curves and Colors on a cycling palette.

There's nothing to install. The first time Arena or Avenue loads Idler, it
writes them into `Documents/Resolume Arena/Presets/Sources/SW Idler/` and
`Presets/Video Effects/SW Idler Mask/` before Resolume reads those folders, so
they're there on the first launch. They leave Sync, Phase, Seed, Mask Mode, Mix
and the audio routing alone, because those belong to your composition, and on
Idler Mask the background and Arena's Opacity as well. Idler only replaces a
preset it wrote and you haven't changed: edit one and yours stays, and delete
one and it stays gone. Delete the whole folder to get them all back. Set
`STOATWORKS_ARENA_PRESETS=off` to stop it writing anything.

## Transparency

Up to v1.0.11 anything partly transparent from the **Idler** source came out
too dark and too thin in Arena: a background at 50% Background Alpha over black
read a quarter, not a half. Arena reads a source's pixels as straight colour,
and Idler handed it premultiplied ones, so the alpha was applied twice. From
v1.0.12 the source hands over straight colour, measured in Arena 7.29 (a 50%
white background reads 50%, a 25% red one 25%). Idler Mask was right all
along, because Arena reads an effect's pixels premultiplied.

## Building

```bash
git clone --recursive https://github.com/stoatworks-labs/idler
cd idler
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
cmake --install build        # into ~/Documents/Resolume Arena/Extra Effects
```

macOS builds universal (arm64 + x86_64) by default. Windows needs vcpkg for
GLEW; the manifest is in `vcpkg.json`.

From v0.1.1 the release also ships **`Idler.ofx.bundle`**: the same eleven savers as OpenFX
plugins for DaVinci Resolve, Nuke and Natron, a generator and a matching filter
in one bundle. Copy it into `/Library/OFX/Plugins`. An OFX host hands a plugin a
buffer rather than a GL context, so that build rasterises in software; the savers
themselves are the same code, and `idtest --raster` checks the two renderers
against each other. Sync there offers Free and Manual only, because OFX carries
no tempo, so Phase is the thing to keyframe.

**Resolve's Fusion page reports the frame rate on the effect but not on its clips.**
The first OpenFX builds read a clip's rate, which Fusion leaves out, and failed
every render there. Now Idler asks the output clip, the source clip and then the
effect, so in Fusion the savers run at the timeline's own rate (checked at 24 and 25
fps). It only assumes 24 fps, Resolve's default timeline rate, where a host reports
no rate at all.

## Status

Checked offline by `tools/verify.sh`, which runs:

- **universal build**, `plugMain` exported, `CFBundleExecutable` correct, and an
  ad-hoc codesign: the same checks the release workflow does, run locally where
  they're cheap
- **geometry**: the mesh each saver builds: triangle counts, bounding boxes,
  indices in range, every normal unit length
- **coverage**: all eleven savers emit geometry that lands on the frame, at
  five times including zero
- **replay**: a frame rendered cold and the same frame reached by running the
  clock up to it are byte-identical, for all eleven
- **sweep**: 64 control/context pairs, none dead

Both plugins have been **loaded into Resolume and run**, and all eleven savers
render there. v1.0.12 was checked in Arena 7.29 on macOS through its REST API:
all 38 presets are listed and recall exactly, and the source's transparency was
measured over an opaque layer (see [Transparency](#transparency)).
`tools/verify.sh` also runs `idtest --alpha`, which checks the same thing
offline.

**The Windows build is loaded into a real Arena 7.27.1 at every release**, not
only compiled: both plugins register with the right name, uid and category,
and every control the host reports matches the ones declared, 39 on the
source and 40 on the Mask (Arena's own Opacity and Saver Opacity): name,
order, type, range and default. That check runs on software rendering, so it says
nothing about a vendor driver, and on a machine with no sound device.

What that **doesn't** cover, and you should assume is untested:

- **Bar sync hasn't been checked against a real transport**, and I haven't
  reviewed how the parameter groups land in the inspector.
- **It's never been used on a live show.**
- **The OpenFX build has run only on Resolve's Fusion page** (Resolve Studio
  21.1, 2026-10-04, for v1.0.11's Fusion fixes): both plugins render there in a
  render job, and the generator's frames move. Never on Resolve's Edit or Color
  page, in Nuke or in Natron. Otherwise it loads and renders under `ofxprobe`, a
  test host, and its software rasteriser is checked against the GL one on all
  eleven savers.

## Not affiliated with Microsoft

This is an original implementation of screensavers everybody remembers. No
Microsoft code, artwork or assets are used or included. The Flying Windows logo
is a four-quad gesture toward the mark, not a reproduction of it, and 3D Pipes'
teapot is generated from a profile curve rather than being Newell's dataset.

<!-- attributions:start -->
This project is built on other people's work — see [ATTRIBUTIONS.md](ATTRIBUTIONS.md).
<!-- attributions:end -->

## Licence

MIT. See [LICENSE](LICENSE).
