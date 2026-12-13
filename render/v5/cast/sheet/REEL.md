# The v5 cast: character sheet and test reel

`out/sheet_reel_r2.mp4` is 1080x1920 at 30 fps and runs 53.6 s (r1 ran 52.9 s with the same pages). The first 9 s are the character sheet, one page a second; the rest is the test reel. The segments are joined by hard cuts. A small tag in the top-left corner names each segment.

## Sheet pages (one second each)

| Time | Page |
| --- | --- |
| 0-1 | S1: the seven cast members, lit, standing on the ground |
| 1-2 | S2: Randall (top) and the rival (bottom), each in six views: front, 3/4, profile, back, profile from the other side, 3/4 from the other side |
| 2-3 | S3: the townswoman and the carpenter, six views each |
| 3-4 | S4: the surveyor and the elder, six views each |
| 4-5 | S5: the child, six views; below, Randall's head and shoulders in front, 3/4 and profile |
| 5-6 | S6: Randall's 18 expressions |
| 6-7 | S7: the 11 mouth shapes, for Randall and the townswoman |
| 7-8 | S8: five hand shapes and the front layer of the grip, for four cast members |
| 8-9 | S9: hair styles, beards, hats and noses on one head, then five props |

## Reel

**R1 (9.0-16.0): Randall walks.** Randall walks left to right in profile across a dirt field with a rail fence behind him. The camera pans with him. He slows, stops, turns to face the camera and puts his hands on his hips.

**R2 (16.0-23.9): the townswoman walks a curve.** She starts at the back of the field by the fence and walks a curving path toward the camera, which holds still. She stops near the camera, turns to face it, smiles and waves with her right hand.

**R3 (23.9-32.1): the rival's double take, one continuous shot.** Randall stands to the right, at the back, with his hands on his hips. The rival strolls in from the left in profile, stops and turns to face the camera. He glances toward Randall, looks away, then snaps back in a double take: a quick crouch, arms flung out, eyes and mouth wide. He holds the shock, then shakes his left fist toward Randall with an angry face. The camera pushes in slowly through the whole shot.

**R4 (32.1-39.6): grip, at dusk.** Randall stands in three-quarter view with a lit lantern on the ground near his right foot. He bends, takes the lantern by its handle and stands up with it, then raises it beside his face and looks around, worried. The lantern lights him and the ground near him. Behind him on the left, the carpenter, in profile, swings a hammer at a stake in three bursts.

**R5 (39.6-43.6): one spoken line.** A medium close-up of Randall in three-quarter view. He says: "A straight road makes my land worthless!" He points forward on "straight road" and shakes his right fist on "worthless", with a frustrated face that turns angry. The voice is a local stand-in for testing only.

**R6 (43.6-53.6): preset parade.** Four panels, one character each, run a series of short acting actions. The name of the current action is shown under each panel.
- Top left, the surveyor: think, idea, explain, present, nod yes.
- Top right, the townswoman: laugh, clap, celebrate, bow, beckon.
- Bottom left, the elder: sigh, shake no, scratch head, facepalm, shrug.
- Bottom right, the child: hop, cheer, wave, panic, cower.

## Logs

`out/acting_log_r1.jsonl` has one line per actor per frame. Each line records:
- the view;
- the active actions and their phase;
- the expression and mouth shape;
- the hands;
- each foot's contact, phase and contact point;
- the root position;
- any rig faults.

`out/acting_log_r1_summary.json` holds the totals.
