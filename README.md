# MERIT_Stimuli
Public Repo for MERIT task Stim

## Generated stimuli

Everything below is produced by `scripts/generate_stimuli.py` (requires Pillow).
Stimuli are 500x300 on black, matching `flanker_stim/`. Instruction screens are
1024x1024, black on white. File names are lower case with underscores, so each
one is a valid MERIT stimulus name.

| Folder | Contents | Response | Scorable in MERIT today |
|---|---|---|---|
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

## Manifests

Each folder has a `stimuli.csv` with one row per stimulus. The MERIT authoring
server reads it with `read_stimulus_table`.

| Column | Meaning |
|---|---|
| `name` | Stimulus name. It appears in MERIT's output data. |
| `url` | Where MERIT loads the image from. Built from `BASE_URL` in the script. |
| `role` | `target`, `cue`, `fixation` or `instructions`. |
| `correct` | For targets, the button that is the right answer, in capitals (`LEFT`, `RIGHT`, `PRESS`, or an ink color such as `RED`). `none` means the right answer is not to respond; the server reports such rows as problems. |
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
