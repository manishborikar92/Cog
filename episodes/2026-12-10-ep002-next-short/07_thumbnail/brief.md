# Thumbnail brief: 2026-12-10-ep002-next-short

## Audience
Players who grew up with *Pac-Man* or retro arcade games, plus programmers and curious viewers who love seeing how tiny low-level hardware quirks (like 1980 Z80 assembly) silently shape famous game behaviour.

## Promise
Every time you turned up in *Pac-Man* to dodge the pink ghost, a 1980 16-bit register overflow quietly threw its aim four tiles up and four tiles left.

## Emotion
"Wait, what?" disbelief mixed with tactical delight—the realization that escaping Pinky upward wasn't luck, it was a hardware bug.

## Curiosity gap
How can simply facing **up** break the smartest ghost's aim? The thumbnail shows the broken aim / overflowing register / upward escape without explaining the `ADD HL, HL` carry-bit mechanism—only watching the Short closes the gap.

## Subject
Two interlocking heroes from the episode's "phosphor bench" world:
1. The **16-bit `HL` register** (`H | L` byte divider wall) erupting with a coral `#FF3B30` carry bit (`0x00FF` → `0x03FC`).
2. **Pinky's magenta `#FF4FA3` crosshair & capsule** snapping `4 UP, 4 LEFT` into an empty wall while the **amber `#FFD13B` Pac-wedge** escapes upward.

## Title pairing
Working title: `"The 1980 Bug That Broke Pac-Man's Pink Ghost"`
The title carries the searchable nouns (*1980*, *Bug*, *Pac-Man*, *Pink Ghost*). The thumbnail text carries the emotional hook and never repeats the title's words (`WHY UP / SAVED YOU`, `ALWAYS / TURN UP`, `NEVER / CAUGHT YOU`).

## Honesty
Everything depicted is directly in the script and `04_script/direction.md`:
- Phosphor-bench 2D vector logic-analyser aesthetic (carbon `#0B0D14`, steel `#0F1A2E`, amber `#FFD13B` = viewer, magenta `#FF4FA3` = Pinky, coral `#FF3B30` + `#FFF7E8` = the bug, no cyan).
- Every number/hex value is taken verbatim from `03_research/research_dossier.md` section 2: `0x00FF`, `0x03FC`, `03 → 04`, `4 UP, 4 LEFT`, `28 × 36`, `16-bit HL`.
- No mascot, no frog, no logo, no copyrighted sprites (abstract geometric Pac-wedge and ghost-capsule silhouettes only).
