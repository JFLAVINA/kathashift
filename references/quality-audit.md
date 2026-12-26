# Animation audit

The first sample and Blender smoke test revealed these issues:

| Finding | Fix |
| --- | --- |
| The guide appeared to stand on open water or on a desk. | Use a framed presenter panel for those plates and place the guide on the path in land scenes. |
| Every camera moved in the same direction. | Alternate the direction of eased camera travel across shots. |
| Explain gestures looked like a fixed pose. | Animate both arms, add brows and keep blink and mouth motion tied to speech. |
| The ship and sea were frozen within the plate. | Add a restrained displacement to the ship and water while keeping the horizon stable. |
| Blender 5.3 rejected the older EEVEE engine identifier. | Select the engine identifier supported by the installed Blender. |
| Long titles could overflow the label. | Measure the title and size the label to fit. |
| Returning to the coast repeated the opening composition. | Add a tighter harbor framing and a presenter panel for the closing shot. |
| Audio normalization could produce a 96 kHz output. | Explicitly encode delivery audio at 48 kHz. |

Review the rendered sample for scene-specific framing and narration. These changes preserve the original painted textures.
