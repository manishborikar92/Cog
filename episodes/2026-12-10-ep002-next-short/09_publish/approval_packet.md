# Approval packet: 2026-12-10-ep002-next-short

| | |
| --- | --- |
| Topic | The 8-bit bug that broke Pac-Man's pink ghost (pillar B) |
| Delivery file | `episodes\2026-12-10-ep002-next-short\render\final.mp4` |
| Title | Why Pac-Man's pink ghost misses when you turn up (48/55) |
| Schedule | **Goes public automatically at 2026-12-11 21:30 IST** = `2026-12-11T16:00:00Z` UTC (YouTube scheduled publishing: private until then; moved from 2026-12-12 18:00 IST by the owner on 2026-12-11) |
| Thumbnail | `07_thumbnail/thumbnail.jpg` (custom, applied after upload) |
| Made for kids | no |
| Altered or synthetic content | no |
| Captions | `05_audio/voice/captions.srt` |
| Gates | topic_pick passed, script_lock passed, final_approval passed |

## Description

Every time you turned up in Pac-Man to dodge Pinky, an overflow in the 1980 arcade code threw her aim four tiles off course.

In the arcade original, Pinky is programmed to ambush four tiles ahead of you. Its Z80 chip packs X and Y into one 16-bit register, HL, so facing up is stored as 0x00FF (H = 00, L = FF, which means -1). To look four tiles ahead, the code doubles it twice: carry bits spill from L into H and give 0x03FC. Adding your position carries one more into H, so Pinky aims 4 tiles up and 4 tiles left, into an empty wall.

Sources:
- The Pac-Man Dossier (Jamey Pittman): https://pacman.holenet.info/
- Pac-Man Pinky's Targeting Bug (Don Hodges): https://donhodges.com/pacman_pinky_explanation.htm
- Pac-Man (Wikipedia): https://en.wikipedia.org/wiki/Pac-Man

#Shorts #PacMan #Programming

## Tags

Pac-Man, Pinky, Z80, assembly, arcade bug, overflow bug, 16-bit register, retro gaming, how it works, computer science

## Problems

none

Approve in chat to upload. On approval: `cog gate pass 2026-12-10-ep002-next-short final_approval --by user`, then
`cog-publish upload 2026-12-10-ep002-next-short --yes`.
