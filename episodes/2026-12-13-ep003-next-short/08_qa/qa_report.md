# QA report: 2026-12-13-ep003-next-short, stage 8

**Round 2 · Verdict: ESCALATED to the owner** (1 blocker, 2 majors, all three needing an owner decision; 3 minors)

## Rounds
| round | file | result |
| --- | --- | --- |
| 1 | render/final_r1.mp4 | FAIL: motion gate median 0.126 (film grain 0.03 read as motion; denoised copy PASS 0.065); word_masking 'the'@33.93 (timeline misplacement, fixed); media_registered (re-mixed mix.wav, registered); avg_shot_len; caption_data |
| 2 | render/final.mp4 (grain 0.01) | motion gate median 0.097 in range, but 3 FIX flags; denoised copy PASS with no FIX. masking PASS, provenance PASS, everything else ok except the two v4-kit checks below |

## Open, for the owner
1. **Motion gate (blocker):** the flags are grain, not camera (evidence above). Choose: a third delivery render with grain 0, or a waiver.
2. **avg_shot_len <= 2.0 s (major):** a v4 bar that contradicts the v5 bible's camera bar and the motion gate's 6 cuts/min cap. Waive.
3. **caption_data (major):** the check reads a v4-only file and can't run on the director project. Waive; captions verified by eye.

## Look (step 4)
6x4 contact sheet of final.mp4 matches draft_r5: same shots and captions; no narrator, mascot or logo in any frame; captions legible; the thumbnail (cart, ribbon, NO MOTOR. 2.8x FASTER) still matches the film.

## Spec
cog-finalize PASS: 60.03 s, 1080x1920, 30 fps; loudness, dead frames, audio gaps, loop seam, thumbnail all ok.

## Owner decision (2026-12-14 11:xx IST)
The owner: "Done the work, schedule it ... the video is just ok, so I do not spend more usage limit on this."
Waived by the owner, not fixed: the motion gate FIX flags on final.mp4 (grain noise; denoised copy PASS), avg_shot_len and caption_data (v4-kit checks), and the open frame-review F17 (in-scene cuts). No third delivery render. Final verdict recorded as pass on the owner's waiver; the escalated round's findings closed as wontfix.
