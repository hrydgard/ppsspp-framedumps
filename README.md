# PPSSPP frame dumps

GE frame dumps (`.ppdmp`) of PSP games, together with what a real PSP renders for each of them. Most were
attached to [PPSSPP](https://github.com/hrydgard/ppsspp) GitHub issues over the years; more are recorded
directly. Use it to check PPSSPP's renderers against the
hardware, compare one backend with another, or find out whether a change makes any game look different.

PPSSPP doesn't include this repository (it's about 1.2 GB). Clone it next to your PPSSPP checkout:

```bash
git clone https://github.com/hrydgard/ppsspp-framedumps.git
```

## What's here

```
dumps/<name>.ppdmp           the frame dumps
ref/<name>-psp.png           what a PSP displays for that dump (480x272), for nearly all of them
ref/<name>-psp-depth.bin     the PSP's depth buffer after the frame, for nearly all of them
manifest.json                one entry per dump (see below)
renames.json                 the original file name of each dump -> its name here
frametests.json              a config for PPSSPP's frametests.py, comparing against ref/
KNOWN_DIFFERENCES.md         differences left for later, grouped by cause
tools/render.py              renders every dump with PPSSPPHeadless, on the desktop or an Android device
tools/compare.py             compares renders with the PSP references, or with each other
tools/add_dump.py            files a new dump with its references and manifest entry
```

The PSP references were made by replaying each dump on a PSP with pspautotests' `utils/ppdmp-playback`
(see "Replaying a dump on a real PSP" in PPSSPP's `docs/frametest.md`). The depth files are a u32 width, a
u32 height, then a u16 depth per pixel, row by row.

### Names

A dump's name is PPSSPP's own name for it, with the GitHub issue number in front when it came from an issue,
and optionally a short description after it:

```
ULES00262_0001 OutRun 2006 water reflections.ppdmp            recorded directly
11928 ULUS10064_0001 OutRun 2006 Coast 2 Coast USA missing water.ppdmp      from issue 11928
```

So a dump PPSSPP records (`ULES00262_0001.ppdmp`) gets its place here by adding a description, and by
prefixing `<issue> ` if it belongs to an issue. Its references are named the same with `-psp.png` and
`-psp-depth.bin` instead of `.ppdmp`.

- The game ID (disc ID, such as `ULES00262`) matters: PPSSPPHeadless applies the game's compatibility
  settings (`assets/compat.ini`) by it, and without them a dump can render differently from the game. Dumps
  from version 4 on store the ID themselves; for older ones headless reads it from the file name. (Older
  PPSSPP builds don't skip the issue number, so they need the change "Read a frame dump's game ID after a
  leading issue number in its name".)
- `_NNNN` is the number PPSSPP gave the dump. For the old issue dumps, whose original numbers were lost, it
  counts `0001`, `0002`, ... per issue and game.
- Descriptions are ASCII, without quotes or other characters that trip up shell scripts, and at most about
  64 characters. For issue dumps it's the issue title, or the name the dump was attached with.
- A few old issue dumps have no known game ID. They're named `<issue> <description>` (with `_2`, `_3` for
  several), until someone identifies the game.

### manifest.json

```json
{"name": "11928 ULUS10064_0001 OutRun 2006 Coast 2 Coast USA missing water", "source": "issue", "issue": 11928,
 "ppssppName": "ULUS10064_0001", "gameId": "ULUS10064", "gameIdSource": "title match", "dumpVersion": 3,
 "pspReference": true, "pspDepth": true, "notes": []}
{"name": "ULES00262_0001 OutRun 2006 water reflections", "source": "recorded", "issue": null,
 "ppssppName": "ULES00262_0001", "origin": "recorded in-game, stage 1 coast", "gameId": "ULES00262",
 "gameIdSource": "header", "dumpVersion": 6,
 "pspReference": true, "pspDepth": true, "notes": []}
```

`source` is `issue` for dumps from a GitHub issue (with `issue` set) and `recorded` for the others, which have
`issue: null` and may say in `origin` where they came from (who recorded them, and where in the game).
`frametests` marks the dumps taken from PPSSPP's frametests submodule (`Depth/`); their first note names the zip,
and `renames.json` maps `frametests/Depth/<zip>/<file>` to the name here. Dumps added from a local collection
of old issue attachments and recordings map from `library/<path>` (with a zip's name as a directory), and the
recorded ones among them name that path in `origin`.
`ppssppName` is the `<game ID>_<NNNN>` part of the name (null for the few dumps without a game ID).

`gameIdSource` says how much to trust the ID:

| Source | Meaning |
|---|---|
| `header` | stored in the dump itself (dump version 4 and up; every recorded dump) |
| `file name` | was in the file name the dump was attached with |
| `same issue` | taken from another dump of the same issue |
| `issue` | written in the GitHub issue |
| `title match` | the game named in the issue title, looked up in PPSSPP's `assets/redump.csv` (Europe preferred, then USA, then Japan when the title doesn't say) - a guess |
| `same folder` | taken from the other dumps it was kept with |
| `null` | unknown; the name has no ID |

`notes` lists anything unusual: dumps that hang the PSP replayer and so have no reference, and references that
were recaptured.

## Using it

The examples assume this repository and PPSSPP are next to each other, and a built PPSSPPHeadless.

```bash
export PPSSPP_HEADLESS=~/ppsspp/build/PPSSPPHeadless
```

### Check a renderer against the PSP

Render every dump, then compare with the references:

```bash
python3 tools/render.py --graphics vulkan            # out/vulkan/<name>.png
python3 tools/compare.py out/vulkan --sort            # most different first
```

`compare.py` uses PPSSPP's `Tools/image_compare.py` (found through `$PPSSPP` or `../ppsspp`). It ignores the
pixel-or-two differences any two rasterizers have, and counts only areas that really differ, plus broad
color shifts. It prints the differing pixels per dump and a total, so two builds can be compared by their
totals and by which dumps moved. `--heatmaps DIR` writes each differing dump next to its reference with the
differences marked.

The software renderer should match the references exactly for most dumps, so for it any change in the
list is worth a look. The hardware backends never match exactly; compare their totals before and after a
change instead.

### Compare two renderers, or two builds

```bash
python3 tools/render.py --graphics vulkan
python3 tools/render.py --graphics opengl
python3 tools/compare.py out/vulkan out/opengl --sort
```

Where two backends disagree, the reference usually says which one is right. To compare builds, render
with each into different directories (`--out`) and compare those.

### With frametests.py

PPSSPP's `frametests.py` can run the set directly; `frametests.json` compares the software, Vulkan and OpenGL
renderers with the PSP references and writes an HTML report to `out/frametests/`:

```bash
python3 ~/ppsspp/frametests.py frametests.json --filter="Pursuit Force"
```

It uses a plain MSE limit, which suits the software renderer; for the hardware backends `tools/compare.py`
says more.

### On an Android device

PPSSPP's headless build also runs on Android, from `adb shell`, with Vulkan and OpenGL ES. That checks the
phone's GPU drivers, which is where Android rendering bugs tend to come from. Compare the device with the
Vulkan render on a desktop rather than with the PSP references: the hardware backends never match those
exactly, and what matters here is whether the device draws the same thing.

Build the Android headless executable in the PPSSPP checkout, with the NDK version from
`android/build.gradle.kts`:

```bash
cd ~/ppsspp/android && NDK=~/Library/Android/sdk/ndk/<version> ./ab.sh APP_ABI=arm64-v8a HEADLESS=1 SKIPAPP=1 -j8
```

It lands in `android/libs/arm64-v8a/ppsspp_headless`. With a device connected (USB debugging on; no root
needed), render the set on it, render it on the desktop, and compare:

```bash
python3 tools/render.py --adb --graphics vulkan --args=--dump-compat     # out/android-vulkan/
python3 tools/render.py --adb --graphics opengl --args=--dump-compat     # out/android-opengl/
python3 tools/render.py --graphics vulkan --args=--dump-compat --out out/vulkan-compat   # on the desktop
python3 tools/compare.py out/vulkan-compat out/android-vulkan --sort --heatmaps out/heat-android-vulkan
```

`--dump-compat` applies the game's `compat.ini` settings, which headless otherwise leaves out for dumps (they
would skew a comparison with the PSP). Here the question is what the game looks like, and some games need
their settings on every backend: Coded Arms' lava floor z-fights without `AccurateSplines`.

`--adb` pushes the binary, PPSSPP's `assets/` and the dumps to `/data/local/tmp/ppsspp-framedumps`; the
first time that's the whole 900 MB, later only what changed. The dumps then run one at a time from a script
on the device, with no adb round trip each. `--adb SERIAL` picks a device when several are connected, and
`--device-headless` another binary. It finds PPSSPP through `$PPSSPP` or `../ppsspp`.

PPSSPP's own frametests can do the same in one step: `python3 frametests.py frametests/frametests.json --adb`,
from the PPSSPP checkout, runs each dump on the device with both backends, compares it with the host's Vulkan
render, and writes an HTML report (see `docs/frametest.md`).

### Look at one dump

```bash
$PPSSPP_HEADLESS "dumps/<name>.ppdmp" --graphics=software --screenshot-save=out.png
$PPSSPP_HEADLESS "dumps/<name>.ppdmp" --graphics=software --replay-end=120 --screenshot-save=out.png --depth-save=out.d
```

`--replay-end=N` stops after the Nth draw, which helps narrow down which draw goes wrong; `--depth-save`
writes the depth buffer in the same format as the `-psp-depth.bin` references. The dumps also open in
PPSSPP's GE debugger.

## Adding dumps

New dumps can be dropped in `new/` with the name PPSSPP gave them, to be captured and moved out later.

1. Keep the name PPSSPP gave the dump, add a short description of what it shows, put `<issue> ` in front if it
   came from an issue (with a `_NNNN` not yet used for that issue and game), and put it in `dumps/`. The game's
   title is in PPSSPP's `assets/redump.csv`: look the ID up in the Serial column, where it's written with a
   dash (`ULES-00284` for `ULES00284`).
2. If you have a PSP, replay it there with pspautotests' `utils/ppdmp-playback` (see PPSSPP's
   `docs/frametest.md`), which writes `NAME-psp.png` and `NAME-psp-depth.bin`:

   ```bash
   cd ~/ppsspp/pspautotests
   python3 utils/ppdmp-playback/run.py --out /tmp/shots --timeout 20 --headless ../build/PPSSPPHeadless new/*.ppdmp
   ```

   Copy them to `ref/<name>-psp.png` and `ref/<name>-psp-depth.bin`. With `--headless` it also prints the MSE
   against PPSSPP's software renderer, which should be 0 or close to it; a bigger one is worth a look.
3. Add an entry to `manifest.json`, with `source` `issue` or `recorded`. The dump's version and game ID are in
   its header, right after the `PPSSPPGE` magic.
4. Check that it isn't a duplicate: a dump that renders the same frame as one already here adds nothing.

`tools/add_dump.py` does steps 1 and 3, and the copying in step 2, given the dump, its description and
`run.py`'s `--out` directory. It reads the version and game ID from the header:

```bash
python3 tools/add_dump.py new/ULES01595_0002.ppdmp "PES 2014 match near the ball" --refs /tmp/shots \
    --origin "recorded in-game, a match close to the ball"
```

Add `--issue N` for a dump from an issue, and `--note` for anything unusual.

Two things can get in the way. A dump can be too big for the replayer, which has about 22 MB of the PSP's
memory to hold it: then it has no reference (`pspReference` false), and a note says so. And the display can
show a buffer the frame doesn't draw into (Metal Gear Acid 2): the reference is then a black frame, which is
still what the PSP shows, and a note names the buffer that holds the frame, which `run.py --display` captures.

## Things to know

- A dump records the GE commands of one frame and the memory they used, including what was in VRAM when
  the frame started. An old dump made by a PPSSPP build with a rendering bug carries that bug's leftovers
  into VRAM, so a dump can differ from the game itself.
- Dumps older than version 4 don't store the game ID; their names carry it where it could be found.
- Some GE state outlives a frame on real hardware (how a zero normal is lit depends on the last Bezier patch
  drawn, even by an earlier program); the PSP replayer resets what is known, so the references start from
  the same state as PPSSPP.
- `renames.json` maps the original names, which earlier notes and scripts may still use.
