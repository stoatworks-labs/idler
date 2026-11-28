# idler user guide

idler is **the Windows 95/98 screensaver suite, rebuilt as a generator** for
[Resolume](https://resolume.com) Arena and Avenue: eleven savers in one plugin, and again as an
OpenFX plugin for Resolve, Nuke and Natron.

![3D Pipes growing into its box](hero.png)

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

> **Before you rely on this:** every saver is checked by a harness that drives the real plugin
> class in a headless GL context: the mesh each one builds (triangle counts, bounding boxes,
> indices in range, every normal unit length), that all eleven draw at five different times
> including zero, and 64 control/context pairs with none dead. For the two savers that *grow*, a
> frame reached by replaying the clock is **byte-identical** to the same frame rendered cold.
>
> **Both plugins have been loaded into Resolume and run, and all eleven savers render there.**
> The **Windows** build is checked in a real Arena 7.27.1 at every release now, rather than only
> compiled: it loads, both plugins register with the right name, uid and category, and all 39
> controls the host reports match the ones declared (name, order, type, range and default).
> Still untested: bar sync against a real transport, how the parameter groups land in the
> inspector, and the OpenFX build anywhere but Resolve's Fusion page. That release check runs
> on software rendering and on a machine with no sound device, so it says nothing about a vendor
> driver or about the audio-driven controls. It's never been used on a live show.
>
> This codebase was created with AI assistance, directed and reviewed by a human author.

---

## Installing

Drop both plugins into `~/Documents/Resolume Arena/Extra Effects` (or the Avenue equivalent) and
restart Resolume. macOS builds are signed and notarised; the Windows builds are unsigned, but only
the installer trips SmartScreen.

**Idler** is a source. **Idler Mask** is an effect that draws the saver over the incoming clip,
or reveals, hides or tints the clip *through* it.

### OpenFX hosts

Copy `Idler.ofx.bundle` into `/Library/OFX/Plugins` (macOS),
`C:\Program Files\Common Files\OFX\Plugins` (Windows) or `/usr/OFX/Plugins`
(Linux). A generator and a matching filter are both in
the one bundle. An OFX host hands a plugin a buffer rather than a GL context, so that build
rasterises in software; the savers themselves are the same code, and the two renderers are checked
against each other. Sync there offers **Free and Manual only**, because OFX carries no tempo, so
Phase is the thing to keyframe.

---

## Start from a preset, not from the dropdown

**The first eleven presets are each saver set up the way it actually ran.** Picking a saver from
the dropdown alone gives you that saver driven by whatever the sliders happen to say, which often
isn't what it looked like on the machine.

That's down to how the plugin is shaped (see the next section). The remaining presets
are looks that were never on anybody's monitor: a wireframe maze over transparency, a hyperspace
starfield, pipes as a tinted overlay.

### In Resolume's own preset menu

From v1.0.12 the presets are also in **Resolume's own preset menu**, the dropdown at the top of the
panel, on both plugins. There's nothing to install: the first time Arena or Avenue loads Idler, it
writes them into `Documents/Resolume Arena/Presets/Sources/SW Idler/` and
`Presets/Video Effects/SW Idler Mask/`, before Resolume reads those folders.

| Preset | What it is |
|---|---|
| Mystify … 3D Text | The eleven savers as they ran, the same as the Preset control's |
| Maze Wireframe, Warp Speed, Mystify Overdrive, Pipes Overlay | The Preset control's four other looks |
| FlowerBox Wireframe | The FlowerBox as a wireframe, cycling colour |
| Beziers Neon | Beziers in a magenta spread, thicker and longer |
| Objects Wireframe | The flying objects as amber wireframes |
| Curves Cycle | Curves and Colors on a cycling palette |

The fifteen from the Preset control also set the Preset control, so the two always agree. None of
them touches Sync, Phase, Seed, Mask Mode, Mix or the audio routing, because those belong to your
composition, and on Idler Mask they leave the background and Arena's own Opacity alone too.

They're ordinary Resolume presets. Idler only replaces one it wrote and you haven't changed: edit
one and yours stays, and delete one and it stays gone. Delete the whole folder to get them all back.
Set `STOATWORKS_ARENA_PRESETS=off` in the environment to stop it writing anything.

---

## Seven sliders, eleven savers

Every saver shares **one** parameter list: seven scene controls, generic on purpose (**Density,
Complexity, Size, Length, Line Width, Variation, Shading**), each mapped by each saver to whatever
it has that's analogous.

**Density** is Mystify's polygon count, the starfield's star count, and the number of pipes
growing at once. It's a different quantity in each, and that's the trade: the alternative was
about ninety parameters, roughly eighty-two of them dead at any moment, plus a saved composition
that renumbers itself whenever a saver is added.

Two consequences to expect:

- **A preset built for one saver rarely reads well on another.** Move between savers by moving
  between presets.
- **Most controls are dead most of the time, and that's intended.** Fog does nothing in Mystify, which has
  no depth; Line Width nothing in FlowerBox, which has no lines; Text nothing in nine of the
  eleven. A control that appears to do nothing is usually a control that does nothing *on this
  saver*.

**Colour Mode is the other one worth finding.** *Classic* is each saver's own palette as it was.
*Tint*, *Spread* and *Cycle* put the whole suite under one colour scheme, which is what makes any
of it usable behind a band.

---

## Why it cannot drift

Every saver is a **pure function of (time, seed)**. Nothing integrates a velocity, and nothing
remembers the previous frame.

That's what makes the plugin usable in a show:

- **It can't drift.** Resolume's frame rate drops when the show gets heavy, and a saver that
  slowed down under load would come apart from the music.
- **Beat sync is free.** Time is just a number, so handing it the host's bar position locks the
  animation with no second code path.
- **Phase is scrubbable and keyframable.** Drag it and the picture goes where you dragged it,
  including for 3D Pipes, where the network grows to wherever you put the slider.

The two savers that really do grow, **Pipes** and **Maze**, get there by deterministic replay
from the seed, so the same composition builds the same pipe network on the show laptop and on the
rack machine.

**3D Maze has no edges.** The maze is built around the camera as it walks and dropped behind it,
so there's no far wall to reach and no point at which you're re-walking corridors you've
already seen. **Complexity** sets the scale of its structure (6 to 16 cells between junctions)
rather than how big it is, because it doesn't have a size.

---

## Using Idler Mask

The effect variant is the one that earns its place in a real show. Rather than putting a saver on
its own layer and choosing a blend mode, it draws the saver over the clip with the controls on the
clip, and the Mask/Mix pair lets the saver *reveal*, *hide* or *tint* the footage instead of
just sitting on top of it.

A wireframe maze used as a mask over a camera feed is a different thing from a wireframe maze over
black, and it costs no extra layer.

**On Idler Mask the saver's opacity is called Saver Opacity.** Arena puts an Opacity of its own on
every effect, which fades the whole effect against the clip it was given, and a plugin control
with the same name can't be reached past it. So Saver Opacity fades the saver over the clip, and
Arena's Opacity fades everything Idler Mask does. On the Idler source it's still called Opacity.

---

## If it looks wrong

**I picked a saver and it looks nothing like I remember.** Pick its **preset** instead. See above.

**A slider does nothing.** It's probably not live on this saver. Fog needs depth; Line Width
needs lines; Text needs one of the two savers that draw any.

**The animation slows down when the show gets heavy.** It shouldn't: nothing here integrates per
frame. If you see it, that's a bug worth reporting.

**3D Pipes builds a different network on the other machine.** Check the **Seed** travelled with
the composition. Replay is deterministic from the seed and nothing else.

**3D Maze or 3D Pipes won't move.** Fixed in v1.0.7. Before it, the plugin assumed the host's
clock started at zero, and Resolume's doesn't: it hands over a clock reading days, which put the
two growing savers past their replay limit on the first frame. The maze looked like a walk stuck in
one corridor turning on the spot. If you see it, you're on an older build; the plugin's log
(`~/Library/Logs/idler/`) says `replay capped` when it happens.

**The background or the saver looks too dark and too thin where it's partly transparent.** Fixed in
v1.0.12, on the Idler source. Arena reads a source's pixels as straight colour and Idler handed it
premultiplied ones, so the alpha was applied twice: a white background at 50% Background Alpha came
out a quarter grey over black, not half. Idler Mask wasn't affected.

**In Resolve's Fusion page, every render fails.** Fixed in v1.0.11. The Fusion page reports the
frame rate on the effect but not on its clips, and the OpenFX build before it read a clip's rate,
which failed every frame there. It now takes the effect's rate, so in Fusion the savers run at the
composition's own rate, and it assumes 24 fps only where a host reports no rate at all. It also
declares its output as changing every frame, without which Fusion renders the generator once and
repeats that frame.

---

## Not affiliated with Microsoft

This is an original implementation of screensavers everybody remembers. No Microsoft code, artwork
or assets are used or included. The Flying Windows logo is a four-quad gesture toward the mark
rather than a reproduction of it, and 3D Pipes' teapot is generated from a profile curve rather
than being Newell's dataset.
