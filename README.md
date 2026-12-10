# MERIT_Stimuli
Public Repo for MERIT task Stim

## Generated stimuli

Everything below is produced by `scripts/generate_stimuli.py`, except the
flanker images. Stimuli are 500x300 on black, matching `flanker_stim/`.
Instruction screens are 1024x1024, black on white. File names are lower case
with underscores, so each one is a valid MERIT stimulus name.

To regenerate, install Pillow and run:

```
python scripts/generate_stimuli.py
```

A run overwrites every generated image and manifest, including
`flanker_stim/stimuli.csv`. Make changes in the script, not in the output
files, or they will be lost on the next run.

The script uses macOS fonts: Arial Bold for stimuli and Helvetica Neue for
instruction screens. On another machine it falls back to DejaVu Sans Bold for
stimuli and stops if no listed font is found, so regenerated images may look
different. Edit `FONT_CANDIDATES` and `HN` in the script to change fonts.

| Folder | Contents | Response | Scorable in MERIT today |
|---|---|---|---|
| `general/` | shared screens any task can use: `fixation_cross`, `fixation_asterisk`, `feedback_correct` (green), `feedback_incorrect` (red), `feedback_too_slow` (yellow) | none | n/a |
| `flanker_stim/` | arrow flankers, two fixation crosses (the images are hand-made; only the manifest is generated) | Left / Right = direction of the middle arrow | yes |
| `stroop_2color/` | RED/BLUE words + `XXXX` neutral, in red/blue ink | Left = red, Right = blue | yes |
| `stroop_4color/` | RED/BLUE/GREEN/YELLOW + `XXXX`, desaturated inks | button matching ink color | yes |
| `dpx/` | 6-dot patterns on a 4x4 grid: cues A, B1-B6 (blue); probes X, Y1-Y6 (white). `probe_y*_d{n}` differ from X by *n* moved dots (d1 = hardest AY lure). `trial_types.csv` gives the AX/AY/BX/BY pairings | Right = A then X, Left = any other pair | yes |
| `pvt/` | green `go_dot`, `blank`, `fixation`, `feedback_too_soon` | press on dot | yes, without the "Too soon!" feedback |
| `gonogo/` | frequent `M`, rare `W`; two instruction screens: rare-left variant (Right for M, Left for W) and classic go/no-go (withhold on W) | see below | rare-left yes, classic no |
| `oddball_visual/` | standard (blue circle), target (blue square, equal area), 4 novel shapes for a 3-stimulus version; two instruction screens: two-button and classic | two-button: Right for standard/novel, Left for target; classic: press on target | two-button yes, classic no |
| `oddball_auditory/` | 100 ms tones, 10 ms ramps, 44.1 kHz/16-bit mono: standard 1000 Hz, target 2000 Hz, white-noise novel; two instruction screens: two-button and classic | two-button: Right for standard/novel, Left for target; classic: press on target | two-button yes, classic no |

MERIT scores a trial with no response as incorrect. The classic go/no-go needs
"no response" to be correct on the rare no-go trials, and the oddball tasks need
it on the frequent standard trials, so these cannot be scored until MERIT
supports that.

Until then, replace the withheld response with a rare manual one. Use the
rare-left variant in `gonogo/` instead of the classic go/no-go: participants
press Right with the right hand for the frequent `M` and Left with the left hand
for the rare `W`. The oddballs have the same two-button version: Right with the
right hand for standards (and novels), Left with the left hand for the rare
target. Every trial then has a correct button, and a failure shows up as a Right
press on a rare trial.

These are different tasks from the classic versions, but the component
processes are related. After a handful of trials, the frequent Right press
becomes the dominant (prepotent) response. On a rare trial, participants must
first withhold that response, just as on a no-go trial, and then also make the
non-dominant Left response. So the rare trials still measure response
inhibition, with response selection and execution added on top. Results are
not directly comparable to classic go/no-go or oddball data: error rates,
reaction times and ERP components such as the no-go N2/P3 or the oddball P3 may
differ, partly because the rare trials now include a motor response.

### Shared fixation and feedback

Point any task's fixation or feedback to the images in `general/`:

| Image | URL |
|---|---|
| fixation cross | `https://raw.githubusercontent.com/none2serious/MERIT_Stimuli/main/general/fixation_cross.png` |
| fixation asterisk | `https://raw.githubusercontent.com/none2serious/MERIT_Stimuli/main/general/fixation_asterisk.png` |
| CORRECT (green) | `https://raw.githubusercontent.com/none2serious/MERIT_Stimuli/main/general/feedback_correct.png` |
| INCORRECT (red) | `https://raw.githubusercontent.com/none2serious/MERIT_Stimuli/main/general/feedback_incorrect.png` |
| TOO SLOW (yellow) | `https://raw.githubusercontent.com/none2serious/MERIT_Stimuli/main/general/feedback_too_slow.png` |

The cross is identical to each task folder's `fixation.png`, and the asterisk
has the same size and stroke. `general/stimuli.csv` lists only the two
fixations, because no manifest role fits feedback screens yet.

### Caveats

- `dpx/`: the 4x4 grid, 6 dots per pattern and cue/probe colors are defaults
  chosen for testing, not the published DPX parameters. Check them against
  Jones et al. (2010) and the CNTRACS DPX materials before research use.
- `oddball_auditory/`: the novel sound is a white-noise placeholder; studies
  usually use varied environmental sounds. Tone levels are not calibrated, so
  set the volume on the testing hardware.

### Instruction screen layout

When a screen shows examples for two buttons, examples for the Left button sit
against the left edge and examples for the Right button against the right
edge. Keep this for new screens: pass a side (`"left"`, `"right"` or
`"center"`) with each example in `instructions()`.

## arc-symbols

A matching task. Each image shows three cards in the top row (slots A, B and
C) and two cards in the bottom row. One bottom card is the same as one top
card. The answer is the side of that bottom card: Left or Right.

- Six stimulus types, one subfolder each: `slotA_left`, `slotA_right`,
  `slotB_left`, `slotB_right`, `slotC_left` and `slotC_right`. The folder name
  gives the top slot that holds the match and the correct side.
- 56 images in each folder, 336 in all (984x984, white background). The
  images are hand-made. The script writes only the manifest, `fixation.png`
  and `arc_symbols_instructions.png`.
- One manifest, `arc-symbols/stimuli.csv`, covers all six subfolders. Its
  `condition` column is the stimulus type.
- The `compatibility` column is an ad-hoc grouping from pilot data. It is not
  the original authors' analysis. Left with slot A and Right with slot C are
  `compatible`. Left with slot C and Right with slot A are `incompatible`.
  Either side with slot B is `neutral`.
- The task is meant for burst sampling: a few trials in each session, several
  sessions a day, over a week or more. A session uses a small sample of the
  images, not the whole set.

## Other folders

These are hand-made and have no manifest:

- `cut_spiral_trace_cropped.jpg`: a cropped spiral trace image (1100x1100),
  added for testing.

## Manifests

Each folder has a `stimuli.csv` with one row per stimulus. The MERIT authoring
server reads it with `read_stimulus_table`.

| Column | Meaning |
|---|---|
| `name` | Stimulus name. It appears in MERIT's output data. |
| `url` | Where MERIT loads the image from. Built from `BASE_URL` in the script. |
| `role` | `target`, `cue`, `fixation` or `instructions`. |
| `correct` | For targets, the button that is the right answer, in capitals (`LEFT`, `RIGHT`, `PRESS`, or an ink color such as `RED`). `none` means the right answer is not to respond; the server reports such rows as problems. No `correct` value is `none` at present: it appears only in the `classic_gonogo` and `classic_oddball` columns, which the server ignores. |
| `condition` | Label for grouping trials, such as `congruent`. |
| `audio` | URL of a sound that plays with the image. |
| `text` | Text of an instructions screen. The image carries the instructions, so this is only "Tap to begin." |

Columns after these are task-specific and the server ignores them.

Notes on single folders:

- `dpx/`: the correct button for X depends on the cue before it. The X image is
  listed twice, as `probe_x_after_a` (Right) and `probe_x_after_b` (Left).
- `oddball_auditory/`: a sound needs an image, so each tone row shows the
  fixation cross and plays the tone.
- `gonogo/`: `correct` holds the rare-left answer. `classic_gonogo` holds the
  classic answer.
- `oddball_visual/`, `oddball_auditory/`: `correct` holds the two-button answer.
  `classic_oddball` holds the press-only answer.
- `pvt/`: `blank.png` and `feedback_too_soon.png` are not listed, because no
  role fits them.
