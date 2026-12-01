---
name: reference-video
description: Frame-by-frame analysis of a reference video (or GIF) and an original recreation of its technique — never a copy. Measures every cut, shot length, fade, easing curve, element position/scale, color palette, typography and audio beats, then rebuilds the same craft with new content. Use whenever the user sends or names a reference video, says "referans", "reference", "bunun kimi", "buna bənzər", "like this", "nümunə", "bu stildə", "analiz et", or wants a video/motion piece "in the style of" something.
---

# Reference video → original work

The goal is to understand *how* the reference works well enough to rebuild the craft, and then make
something that is clearly the user's own. Measure, don't guess: every claim in the breakdown must point
to a frame number or a number from the tools below.

## 0. Intake

- Locate the file. If the user gave a link instead of a file, ask for the file (do not scrape platforms).
- Copy nothing out of the working tree; outputs go to the scratchpad: `<scratch>/ref-<name>/`.
- Ask nothing else yet — the analysis answers most questions.

## 1. Measure (tools, not eyes)

```bash
python3 -I .claude/skills/reference-video/scripts/analyze_reference.py <video> <scratch>/ref-<name>
```

It decodes **every frame** and writes: `report.md/json` (shots, cuts with frame numbers, fades,
motion class per shot, palette, audio onsets, BPM, which cuts land on beats), `sheets/` (contact sheet per
shot), `keys/` (full-res in/mid/out per shot), `cuts/` (±3 frames around every cut), `motion.png`.
Default cut threshold `--scene 0.3`; if a visible cut is missed lower it to 0.2, if a camera move is split
raise it to 0.45 — and say which you used.

For every element that moves (title, logo, product, shape), measure it:

```bash
python3 -I .claude/skills/reference-video/scripts/measure_motion.py <out>/frames <first> <last> \
  --mode bright|dark|color [--color #hex] [--tol 40] [--roi x,y,w,h] --fps <fps>
```

It returns the fitted easing (linear, quad/cubic/quart/quint/expo, back, or spring with damping),
overshoot, start/end position as a fraction of the frame, hold frames before/after, and duration.
Use `--roi` to isolate one element when several move at once.

## 2. Look (every frame that matters)

Read with the Read tool, in this order: `motion.png` → every `sheets/shot_XX.jpg` → every `cuts/cut_XX.jpg`
→ `keys/` frames. For any shot with fast or complex motion, open the individual frames in `frames/`
around the peak. Do not skip shots; a 30 s edit usually has 15–40 of them.

Write down for each shot, citing frame numbers:
- **Composition**: subject placement (thirds/center/edge), safe margins, depth layers, negative space.
- **Camera / move**: push, pull, pan, whip, handheld, parallax, zoom; measured easing.
- **Transition in/out**: hard cut, match cut (what matches), whip, mask/wipe, zoom-through, fade, dissolve,
  light leak, glitch; on beat or not.
- **Type**: weight, case, size relative to frame height, tracking, how it enters (per-letter / per-word /
  per-line, stagger in frames), how long it holds (reading time ≈ 0.3 s per word minimum), how it exits.
- **Color & light**: palette hexes from the report, contrast, grade (teal-orange, desaturated, crushed blacks).
- **Texture**: grain, blur, motion blur, chromatic aberration, vignette, glow.
- **Sound**: what lands on beats (cuts, hits, text pops), drops, risers, silence.

## 3. Breakdown for the user

Give a short, concrete breakdown (in the user's language): the rhythm (avg shot length, BPM, % cuts on
beat), the 3–5 techniques that make it work, and a shot table. Include the contact sheet of the most
characteristic shot. Be explicit about what was measured versus inferred, and about limits (e.g. sound
design layered under music cannot be separated; text content in frames was read visually).

## 4. Recreate — technique yes, content no

Keep: rhythm, shot-length pattern, easing curves, transition types, typographic *system* (hierarchy,
motion of type), color *relationships* (contrast, temperature, saturation range), audio-sync logic.

Change, always: footage/imagery, the text, logo and brand marks, the exact palette (shift hue or derive from
the user's brand), the typeface (pick one with the same role — e.g. a different condensed grotesk), the music
(never reuse the reference audio; use the user's track or ask), character designs and any distinctive
signature element. If the user asks for an exact copy of someone else's work, explain this and offer the
technique-level recreation instead.

Build with: Remotion skills for motion graphics and kinetic type (use the measured easings —
`Easing.bezier`/`spring({damping, …})` — and frame counts from the report), `video-montaj` (ffmpeg) for
edits of the user's own footage.

## 5. Verify against the reference — the quality gate

Run `analyze_reference.py` on **your output** too and compare the two reports side by side:
shot count and average length within ±15 %, cuts on beat at least as often as the reference, easing of
each recreated move matches (same family), no frame with text outside the 5 % safe margin, no black or
duplicate frames at cuts. Look at your own contact sheets the same way you looked at the reference.
Fix and re-render until the comparison holds, then show the user the comparison table and the file.
