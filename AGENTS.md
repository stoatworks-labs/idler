# idler — orientation for another LLM (or a newcomer)

**What it is:** the Windows 95/98 screensaver suite, as **two** FFGL 2.1 plugins
for Resolume Arena/Avenue. `Idler` is a source that draws a saver over its own
background; `Idler Mask` is an effect that draws it over — or cuts it into — the
incoming clip. Eleven savers, one plugin. C++17 + GLSL 4.1, CMake, universal
macOS `.bundle` and a Windows `.dll`. Public, MIT,
`github.com/stoatworks-labs/idler`.

`CLAUDE.md` is the command reference — build, install, verify. This file is the
*why*: read it before touching the replay, the coordinate conventions, or the
framebuffer.

---

## The one idea

**Every saver is a pure function of (time, seed).**

A saver is handed a `Settings` — which carries a time in seconds and a seed and
nothing else that varies — and fills a `Scene`. It is not told what the last
frame looked like, and it does not keep one.

Four things follow, and all four are why it is written this way:

- **Nothing drifts with the frame rate.** A Mystify polygon bounces because its
  position is a triangle wave of time, not because something integrates a
  velocity and tests for a wall. Resolume's frame rate drops when the show gets
  heavy, and a saver that slowed down under load would come apart from the music.
- **Any frame renders on its own.** `idtest --time 84.5` renders the frame at
  84.5 seconds cold. Nearly every test here depends on it.
- **Beat sync is free rather than bolted on.** Time is just a number. Give it
  the host clock and the saver free-runs; give it the host's bar position and it
  locks, with no second code path.
- **Scrubbing works.** Drag Phase and the picture goes where you dragged it,
  because nothing had to have happened first.

### The two that could not be, and what was done about them

**3D Pipes grows.** Where a pipe goes next depends on where it has already been
— it must not run back through itself — so segment 400 is not computable from
the clock without segments 1 to 399. **3D Maze** is milder but the same.

Rather than give those two a private exception, they are made pure by
**deterministic replay** (`GrowingSaver` in `Savers.h`). A tick is a fixed unit
— one cell of travel — and the state at time *t* is *by definition* the state
reached by replaying from the seed to tick `floor( t × tickRate )`.

**The cache is an optimisation and must never change the answer.** It holds a
state and the tick it belongs to, and it is used only to skip forward. A
different seed, a parameter that changes how growth works, or a time earlier
than the cache all rebuild from tick zero. `idtest --replay` is the test for
exactly this, and it demands **byte-identical** frames — a cache that is merely
nearly right passes every visual check there is.

Replay only works if the random decisions replay too, which is why `Random` in
`Hash.h` is a **counter** rather than a state machine: draw *n* is
`Hash2( n, seed )` and depends on nothing before it, so a checkpoint is one
integer.

---

## The traps

Ordered by how much time they will cost you.

**This is the one plugin in the fleet that allocates its own framebuffer, and it
has to.** Six savers are perspective 3D with self-overlapping geometry, and a
depth test needs a depth buffer; the host's framebuffer is colour-only and there
is nothing to borrow. `Target` is written by hand rather than subclassed off
`ffglex::FFGLFBO` because **both** of that class's bugs live in the parts that
would have been inherited: `Release()` leaks the colour texture (it tests
`depthBufferID` twice), and `Initialise` allocates under a `ScopedTextureBinding`
whose destructor **clears** the binding to 0 rather than restoring it — so
allocating silently unbinds the caller's input texture, on the allocating frame
only. `Target::Ensure` saves and restores `GL_TEXTURE_BINDING_2D` and
`GL_FRAMEBUFFER_BINDING` for that second reason.

**`ScopedFBOBinding` restores the framebuffer and NOT the viewport**, so the
off-screen pass's size leaks into the composite pass. The symptom does not look
like a viewport bug: the plugin renders correctly into a *corner* of the frame,
which in any viewer that shows transparency as white reads as the effect having
blown out to solid white. `Render` restores both by hand.

**A core profile is only required to support a line width of 1.0, and macOS
supports exactly that.** `glLineWidth( 4 )` raises no error, sets no state, and
draws hairlines. So every line in this plugin is **real geometry**:
`Mesh::AddPolyline` builds mitred quads, and Wireframe shading fades in
fragments near a triangle edge rather than using `glPolygonMode`.

**Wireframe de-indexes the mesh, and only wireframe does.** A shared vertex
cannot carry three different barycentric corners at once. That happens in
`UploadMesh`, not in any saver.

**A ranged parameter cannot have a ranged default.** `SetParamInfo` clamps an
`FF_TYPE_STANDARD` default into 0..1 *before* returning, and `SetParamRange` can
only be called afterwards. There is no `SetParamDefault`. So every host
parameter here is 0..1 and the conversions live in `Controls.cpp`. A default
field of view of 60 degrees would silently become 1.

**Option parameters do NOT hold 0..1.** They hold the element value the operator
chose — 0, 1, 2… — read through `Option()`, which rounds and clamps. The clamp
is for a stale composition naming an element that no longer exists.

**A TEXT parameter without a `SetTextParameter` override makes the whole plugin
uninstantiable.** The SDK's `instantiateGL` sets every parameter's default on a
fresh instance and **deletes the instance if any set returns FF_FAIL**, and the
base `SetTextParameter` is a stub that returns exactly that. `PT_ABOUT` is
display-only and still returns `FF_SUCCESS`. This shipped in three fleet plugins
before it was found, and it is invisible to every harness here — they drive the
class directly and never go through `plugMain`.

**`FFGLShader::Set` has no matrix overload, and no overload a `mat4` would fail
to convert to** — so a wrong call would compile. Both matrices go through a raw
`glUniformMatrix4fv` on a `FindUniform` location.

**Most parameters are supposed to do nothing most of the time.** Eleven savers
share seven generic scene controls: `Fog` is dead in Mystify, `Line Width` is
dead in FlowerBox, `Text` is dead in nine of eleven. That is the cost of the
design, and `tools/sweep.py` carries the context table that stops it reporting
half the parameter list as broken. **Add a saver and that table wants
revisiting.**

**The host clock has a unit AND an epoch, and they are separate traps.**
`SetTime` is undocumented in both. The unit is measured against a `steady_clock`
and voted on over several frames — Resolume sends milliseconds, the harness
sends seconds. The **epoch** was assumed to be zero for a year, and Resolume's
is not: it hands over a monotonic clock that read **956,833 seconds — eleven
days — on an Arena that had been open for minutes**. `UpdateClock` now measures
that too, taking the smallest raw time seen as the origin. Smallest rather than
first, so a host that restarts its clock (a looping clip, a retrigger) lands
back at zero instead of spending a loop at a negative time.

Getting the epoch wrong did not look like a clock bug, which is why it survived
so long. It looked like a broken saver:

- **The growing savers freeze.** Eleven days is past `kMaxReplaySteps` on the
  very first frame, so the tick stops advancing. The alpha inside the tick did
  not, so the maze camera slid forward one cell, snapped back and swung its
  heading round for ever — reported, twice, as "the maze is stuck doing 180s".
  The cap now applies to the alpha as well: past it the picture stops, and it
  looks stopped.
- **Every saver judders.** `Settings::time` is a float, and a float32 at 956,833
  resolves 0.0625 — four frames at 60fps share one time value.

The diag log said `replay capped at 400000 ticks` every session. Read it.
`idtest --clock` is the regression test, and it drives the real `SetTime` from
that epoch rather than pinning, because pinning is what hid this.

**Beat sync recovers a bar count without keeping one** — `round( estimate −
barPhase )` reconciles the clock's estimate with the exact position inside the
bar. It can name the wrong *absolute* bar if the transport did not start at
zero. For the nine pure savers that is invisible, because their animation
repeats. For the two growing ones it is **not**: an integer bar offset means the
pipe network starts part-grown. That is a defensible reading of "locked to the
transport" and it is written down rather than worked around, because the
alternative is a bar counter, which is state.

**Audio Speed is the one integration in the plugin, and it is deliberately its
own control.** There is no "what was the spectrum forty seconds ago", so an
audio-driven clock cannot be scrubbed and cannot be a pure function of time. It
is separate from Speed, and it defaults to zero, so nothing else loses the
property by accident.

**The effect variant must default Background Alpha to 0, and the source to 1.**
They are the same class with one flag, so it is natural to give them the same
defaults, and v0.1.0 shipped doing exactly that. An opaque black background
covers the clip the effect exists to draw over: Over looks like the effect
replaced the clip, and Reveal, Hide and Colourise become no-ops, because the
scene's alpha is 1 everywhere and there is nothing for them to cut against. The
source wants the opposite — opaque black is what makes its output usable as a
luma mask on the layer above. **Presets skip the background on the effect** for
the same reason they already skip Mask Mode and Mix: on an effect the background
is a compositing decision about somebody else's clip, not a property of how the
saver looked. Found by porting to OFX, where the mask plugin rendered the saver
over a test clip that had vanished.

**`set -o pipefail` plus `grep -q` is a trap, and `tools/verify.sh` had it.**
A `grep -q` that finds its match exits immediately; the writer upstream takes
SIGPIPE; under pipefail the whole pipeline reports failure even though the match
succeeded. So `nm -gU "$binary" | grep -q plugMain` reports a correctly-exported
symbol as missing. It is **output-size dependent**, so it fails intermittently
and on the larger binary first — here it gave a false FAIL on the OFX bundle
while the identical FFGL line got away with it. Capture into a variable and match
with `case`, which has no pipeline at all. The direction matters: written as
`if ! ... | grep -q FORBIDDEN`, the same bug is a false **PASS**.

**`flat`, `active`, `filter`, `input`, `output`, `sample` and `common` are GLSL
reserved words**, and a shader that will not compile surfaces only at runtime,
as "the plugin does nothing". That is what `Diag` is for.

**Resolve's Fusion page reports no frame rate on its clips, and a missing property
throws.** Found 2026-10-03 in a real DaVinci Resolve Studio 21.1, on the fleet's
sibling ports (Fusion page: MediaIn → OFX tool → MediaOut, then a render job): the
job failed with "The Fusion composition … could not be processed successfully".
Fusion gives `kOfxImageEffectPropFrameRate` on the effect but on no clip, and leaves
out the clips' unmapped rate and range. The Support library turns a missing property
into a C++ exception (`PropertyUnknownToHost`), and one thrown out of `render` is
`kOfxStatErrMissingHostFeature`: a failed frame. This port read the clip's rate
unguarded, so it failed every frame there.

`framesPerSecond()` in `source/ofx/IdlerOFX.cpp` asks the output clip, the source
clip and the effect, each in its own `try`, and takes the first positive, finite
rate; otherwise 24, Resolve's default timeline rate. In Fusion that is the effect's
rate, which follows the timeline: a raw-API probe plugin read 24 there in a 24 fps
project and 25 in a 25 fps one (2026-10-04). So in Fusion the savers run at the
composition's own rate, as the plugin description and the README say. A host that
reports zero now gets 24 as well, where this file used to assume 25. **Read no host
property in an action without a guard**, and never let a clip's frame range bound a
fetch. This port reads no frame range.

Checked against a test host stricter than Fusion, which withholds the effect's rate
too (`ofxprobe --quirks fusion`, a scratch build of resolume-ofx-bridge's probe):
the previous build fails under it with `kOfxStatErrMissingHostFeature`; this one
renders at the 24 fps fallback, byte-identical to a 24 fps host's render and unlike
a 25 or 30 fps one, in the plugin's own context and in General; and a host that
reports a rate gets exactly the output it got before.

**Declare the output frame-varying, or Fusion repeats a generator's first frame.**
`getClipPreferences` calls `setOutputFrameVarying( true )`. The savers run off the
frame's time. Without that declaration a host may treat the output as fixed while
the inputs and parameters hold still. Measured 2026-10-04 in Resolve Studio 21.1's
Fusion page: every fleet generator rendered frames 20-22 byte-identical, none having
declared it, and with the declaration they animate.

Idler's generator was one of them: frozen before, moving after. Its effect, fed by a
MediaIn, was re-rendered every frame either way.

The flag changes no pixels: `ofxprobe` renders byte-identical with and without it,
on a moving sequence, on a still and under `--quirks fusion`.

---

**Arena reads a source's output as straight alpha and an effect's as
premultiplied.** The composite pass blends the saver over its background
premultiplied, which is right for the Mask and was wrong for the source:
Background Alpha 50% over black read 64 in Arena 7.29, not 128, because Arena
multiplied by the alpha a second time. On the source (`!overInput`) the
composite shader now divides the alpha out (`StraightOutput`, clamped, with
alpha 0 left alone) and blending is off for that one draw so the pixels reach
the host as written. The browser demo never sets `StraightOutput`, because a
WebGL canvas composites premultiplied, and the OFX build has its own compositor
and doesn't link `idler_core`. `idtest --alpha` checks it on the source's real
draw path; `--alpha-negative` turns the division off and must fail. Measured in
Arena with an opaque black layer underneath, because Arena's
`/composition/monitors/1/snapshot.jpg` ignores the composition's alpha.

**Arena puts an Opacity of its own on every effect, and hides the plugin's.**
Every FFGL effect is wrapped in Arena's dry/wet, named Opacity; a plugin
control with the same name doesn't appear in the effect's REST parameters, and
Resolume's presets and saved compositions can't hold it. So on the Mask the
saver's opacity is **Saver Opacity** (`SetParamInfof( PT_OPACITY, overInput ?
... )`). The source keeps **Opacity**: a source has no dry/wet, nothing collides,
and renaming it would reset that control in every saved composition. Don't
"tidy" the two names into one. The parameter id is the same on both, so the
preset table and `Controls.cpp` don't care.

---

## Arena presets

Resolume's own preset menu is filled from `presets/arena.json`, which
`tools/arena_presets_table.py` writes from `source/Presets.h`, so the menu and
the Preset control can't disagree: each factory row becomes an Arena preset
that also sets Preset to the row's name. `presets/arena-extra.json` adds the
Arena-only looks; `"both"` goes on both plugins, and `"base"` starts an extra
from a factory row, so it only lists what it changes. `arena_presets.py build`
(stoatworks-backend `resolume-presets/`) turns the JSON into the XML under
`presets/arena/`, and CMake compiles that in (`arena_presets_embed`).

- **`installBundled` runs in the constructor, not `InitGL`.** Resolume reads the
  preset folders while it scans plugins, before any GL context exists, so
  writing them from `InitGL` puts them there one launch late.
- **`keep` is per kind.** Both plugins leave Sync, Phase, Seed, Mask Mode, Mix and
  the audio routing alone. The Mask also keeps the four background controls,
  because over a clip they're the operator's choice, and Arena's Opacity, which
  is the effect's dry/wet. `order_for` maps the table's Opacity to Saver
  Opacity for the Mask.
- **Text isn't in `keep` or in a preset.** It's a text parameter, and the schema
  harvest only reads the controls Arena gives a range or options for.
- `tools/verify.sh` runs `arena_presets_table.py --check` and the XML build's
  `--check`, so a changed factory row without a rebuilt menu fails locally.
- Arena 7.29 keeps a preset's values after a REST set: no "is the host restating
  itself" guard was needed.

## The OpenFX build

`source/ofx/` is a second **renderer**, not a second plugin. `Savers.cpp`,
`Controls.cpp`, `Mesh.cpp` and `Presets.h` are linked straight into the OFX
target from the same files the FFGL bundles use — the CMake list of savers is
declared once and shared, because a twelfth saver added to a duplicated list
links fine on the side it was added to.

An OFX host hands over a buffer and expects pixels; Resolve will call the CPU
path whenever it likes and Natron has no GL path at all. So `Raster.cpp`
rasterises `Scene` in software, mirroring `Shaders.cpp` and the GL state
`Idler.cpp` sets. Two renderers for one plugin is a divergence waiting to
happen, and the divergence anyone would actually hit is a preset that looks
right in Resolume and wrong in Resolve — which is what `idtest --raster` exists
to catch. It compares the picture rather than the pixels, because a GPU's fill
rule, interpolation precision and `fwidth` are its own.

Two things the software path cannot cut a corner on:

- **Near-plane clipping.** A vertex at or behind the eye has w <= 0 and the
  divide puts it somewhere meaningless rather than merely wrong. 3D Maze walks
  the camera down a corridor with walls passing either side, so it fires on most
  of that saver's frames.
- **Draw order.** With blending and the depth test both on, the picture depends
  on the order the mesh was built in, so triangles are never sorted.

What differs from FFGL, deliberately: Sync offers Free and Manual only (OFX
carries no tempo, and deriving one from the frame number would be a different
feature wearing the same name), and there is no audio. The render is
`eRenderInstanceSafe` because the growing savers keep a replay cache, and two
concurrent renders of one instance sharing it would flicker between two network
lengths; the compositing pass is still threaded.

**The only real OFX host it has run in is Resolve's Fusion page** (2026-10-04, for
the v1.0.11 fixes above); otherwise only `ofxprobe`.

## Checking your work

`tools/verify.sh` runs the lot, including the bundle checks the release workflow
does — architecture, `plugMain`, `CFBundleExecutable`, and an ad-hoc codesign of
a *copy*. Those are duplicated here on purpose: a check that only ever runs in
CI, after a tag, is a check that will catch you after the tag.

The three that matter check different things:

- **`--replay`** guards the central claim, above. Byte-identical or it fails.
  It is blind to a saver being *consistently* wrong.
- **`--geometry`** measures the mesh rather than the picture: triangle counts,
  bounding boxes, indices in range, and that every normal is unit length. That
  last one earns its place because a zero-length normal is a NaN once
  normalised, and one NaN normal takes the lighting of the **whole draw call**
  with it — so the symptom is a saver that goes black with nothing to say why.
  It is blind to everything after the mesh: camera, shading, compositing.
- **`--coverage`** requires every saver, at five times including zero, to emit
  geometry that lands somewhere. Crude, and it earns its place because the most
  likely way to break one of eleven savers is to make it draw *nothing*, which
  is invisible in a repo where the default saver still works.
- **`--walk`** follows the 3D Maze camera for twelve minutes of playback,
  quantises the eye to a cell and requires a window of a hundred ticks to touch
  at least twelve distinct ones. It exists because of a bug every other check
  here passed — see below.
- **`--alpha`** renders the source's real composite at Background Alpha 50%
  and 25% and requires straight colour out: white stays white with alpha 127
  to 128, red stays red at 63 to 64, and an opaque frame is byte-identical to
  before. `--alpha-negative` keeps the old premultiplied output and must fail.
- **`sweep.py`** is the only thing that catches a dead control.

**A contact sheet cannot catch a motion bug, and one got out because of it.**
Shipped 3D Maze walked into a dead end, turned round, and then preferred to
carry straight on at every junction on the way back — which, travelling
backwards, is exactly the corridor it had arrived down. So it retraced its
approach perfectly, reached the dead end at the other end of it, and did the
whole thing again. On the factory preset the camera saw fifty of a hundred
cells in twelve minutes, and spent one of those minutes inside nine of them.
Every single frame was correct: the geometry was valid, the replay was
byte-identical, the coverage was lit, the sheet looked like a maze. The picture
was right and the *walk* was wrong, and nothing here looked at the walk. Fixed
by counting how often each exit from each cell has been taken and choosing
among the least-used (`ChooseHeading` in `Maze.cpp`); `--walk` is the check.
**Count exits, not cells** — with cell counts the walk can sit between two dead
ends bouncing off each in turn for ever.

**`idtest --sheet` asserts nothing and is the most valuable of the lot.** Every
real bug found in this repo so far was found by looking at one, not by an
assertion: the pipes beaded at every cell because a joint ball went on every
path point rather than every corner; the maze walls flat enough that a frame
facing one read as a rendering failure; the Mystify trail spanning a thirtieth
of the motion, so twelve trail steps landed on top of each other. **All three
passed every assertion above.** Regenerate it after any change to a saver, and
look at it.

**Host verification is Allan's, not an agent's**, as far as the GUI goes:
driving Resolume's window from a session is unreliable, so nothing here should
attempt it. Arena's REST API is a different matter. v1.0.12 was checked through
it in Arena 7.29 on 2026-11-28: all 38 presets listed and recalled exactly on
both plugins, and the source's alpha measured over an opaque layer.

**Both plugins have been loaded into Resolume and run, and all eleven savers
render there** (Allan, 2026-08-04, ahead of v0.1.0). That is the first time a
plugin in this fleet reached a real host before its release rather than after.

Still unchecked in the host, and worth saying so rather than letting the
distinction rot: whether **Bar sync** locks against a real transport, and how
the **parameter groups** land in the inspector. Neither is provable offline —
the harness supplies its own clock and has no inspector.

---

## Things deliberately not done

- **No brick texture in 3D Maze.** The walls are tessellated into courses of
  brick as real geometry instead. A bitmap would have to be carried in the
  plugin and would look like a low-resolution bitmap on a 4K output. This is
  not decoration: a maze walk spends much of its time facing a wall half a cell
  away, and a *flat-shaded* wall makes that frame one rectangle of one colour,
  which reads as the renderer having failed.
- **The teapot is not Newell's.** It is built from a profile curve, a swept
  spout and a torus arc. At the size of a pipe elbow the difference is below a
  pixel, and a table of 306 control points typed from memory is a table that can
  be quietly wrong — where a generated teapot either has a spout or does not,
  and `--geometry` can check it.
- **No lowercase in the font.** Lowercase is drawn as small capitals. A stroke
  font's lowercase is a second full alphabet of different construction, for two
  savers that are nearly always set in capitals.
- **The Flying Windows logo is a gesture, not a reproduction.** Four sheared
  quads in the four colours. It reads as the mark at speed and copies nobody's
  artwork.
- **3D Flying Objects are allowed to pass through each other.** Keeping them
  apart needs a collision response, which is state, and would cost the
  seekability.
- **No multisampling on the target.** The 2D savers antialias in the geometry;
  the 3D ones are hard-edged solids that read correctly aliased, as they did on
  the machine.
- **The long-session limits are known and left alone.** `Settings::time` is a
  float: it resolves 4 ms at twelve hours and 15.6 ms, a whole frame at 60fps,
  from about 36 hours (2^17 s), so motion gets uneven long before that. The growing savers' replay cap (400,000 ticks, 69
  hours) stops Pipes and Maze where they are. Both are measured from Idler's
  own origin, not the host's, so a show would have to run that long. Fixing the
  first means carrying time as a double or a wrapped pair through every saver.
- **No culling.** Several savers are single-sided surfaces seen from both sides,
  and the fragment shader already flips the normal on a back face.

## The OpenFX port, when it happens

There is **no OFX build**, and the tree deliberately says so: `external/openfx`
and `cmake/InfoOFX.plist.in` are not vendored, because a vendored SDK that
nothing compiles reads as a half-finished port. Both come back when the port
does — copy the plist template from **flipbook**, which is the one parameterised
on `@PROJECT_NAME@` rather than hardcoding the previous plugin's
`CFBundleExecutable`. That mistake costs a tag: the bundle assembles, `lipo` and
`nm` pass, the plugin loads and renders, and `codesign` fails.

Porting is not a thin shim here. The FFGL build is a GPU renderer with a depth
buffer; an OFX host wants a CPU render, so it needs a **software rasteriser over
`Scene`** — triangles with a z-buffer and the same shading rules. That is the
work, and `Scene` was shaped to make it possible: a saver never touches OpenGL,
so all eleven would come across unchanged.

Related: [orrery](https://github.com/stoatworks-labs/orrery) (the CMake, harness
and Diag patterns came from there), downpour, old-cathode, nesolume.

## Notes

`docs/NOTES.md` carries this repo's working notes — current status, decisions
already made, and the traps that have actually bitten. Read it before changing
anything non-obvious. Cross-cutting fleet knowledge lives in
[fleet-notes](https://github.com/stoatworks-labs/fleet-notes).
