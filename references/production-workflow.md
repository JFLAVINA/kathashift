# KathaShift production workflow

## Plan and stage

Break narration into shots with a clear action, screen direction, camera position and duration. Draw or generate relevant textured backgrounds and separate transparent character poses. Match character height to doors, chairs and props. Place feet on the ground plane and add contact shadows.

For detailed acting use the painted-rig reference in `reference/call-from-home/`. Its landmark arrays identify joints in the source sprites. Update them for new art. The motion modules drive walking, sitting and weight shifts. Use anticipation, contact and settling poses. Cut on action when a warped intermediate pose distorts hands or faces. The V6 reference uses layered painted poses and approximation of mouth shapes, not motion capture.

For a lighter production use `scripts/produce.py` with a story JSON. It can composite a simple presenter onto illustrated plates or Blender sets. For new stories, adapt the art and add story-specific gestures and props. The procedural renderer is not an automatic recreation of the painted reference.

## Sound and captions

Use the selected voice consistently. The default English voice is en-GB-RyanNeural. Filipino options include fil-PH-AngeloNeural and fil-PH-BlessicaNeural. Availability depends on the online Edge service. Review the spoken words and pronunciation. The general renderer obtains word timings from Edge boundaries, generates SRT captions and mixes an original locally synthesized score. Place foley at the visible contacts. Keep music below speech.

The detailed reference uses a separately mixed soundtrack and word timings. To adapt it, produce new speech and word timings, update scene timing and rebuild the score and effects for the new action. Its included finished mix belongs to that example.

## Review

Preview the moments before, during and after each contact or turn. Check eye direction, mouth placement, foot planting, hand grips, scale, occlusion and shadows. Inspect the encoded video and listen to its soundtrack. Verify captions against the actual speech. Fix issues before delivering. Preserve earlier exports and write the new output into a fresh folder.
