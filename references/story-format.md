# Story format

Create a UTF-8 JSON file. Each scene contains one short spoken beat and a visual setting. Example:

```json
{
  "title": "A coastal trading town",
  "language": "en",
  "voice": "en-US-AndrewNeural",
  "scenes": [
    {"narration": "Imagine a town shaped by the sea.", "setting": "coast", "plate": "coast.jpg", "gesture": "point"},
    {"narration": "Ships carried goods between communities.", "setting": "coast", "plate": "ship.jpg", "gesture": "explain"},
    {"narration": "Trade connected people across the islands.", "setting": "street", "plate": "village.jpg", "gesture": "point"}
  ]
}
```

Settings are coast, street, forest, room and space. Optional `plate` names refer to bundled illustrative artwork in assets/plates or an absolute path to an authorized image. Omit it to render a textured 3D set with Blender. The bundled plates are illustrative reconstructions, not photographs. Use a distinct scene for each beat.

Language defaults to English. For Filipino try `fil-PH-AngeloNeural` or `fil-PH-BlessicaNeural`. Voice availability depends on the Edge service. Set `rate` (for example `-4%`) and `pitch` (for example `-2Hz`) at the top level. Listen to names and adjust the written pronunciation if necessary. Use `sources` for factual reference URLs and `music: false` to mute the original generated score.

Optional scene effects include `mist`, `birds`, `route` and `lanterns`. The last two use screen coordinates designed for the bundled desk and village illustrations. Adjust their positions in `scripts/produce.py` for other artwork. See `examples/map-that-led-home.json` for a fictional example.

Use `framing: "harbor"` for a closer view of the upper coastal scene with a presenter panel. Use `presenter: "panel"` to request a framed guide on any plate.

## Scene-timed sound effects

Optional top-level `foley` events use a zero-based scene index and seconds from the start of its spoken beat. Place each event at the visible contact and review the encoded result.

```json
"foley": [
  {"scene": 0, "offset": 0.7, "kind": "knock", "gain": 0.12, "pan": 0.6},
  {"scene": 1, "offset": 0.4, "kind": "handle", "gain": 0.08}
]
```

Kinds are `footstep`, `knock`, `handle`, `cloth`, `rain` and `impact`. Rain also accepts a duration in seconds. Gain is linear from 0 to 1. Pan ranges from -1 for left to 1 for right. These are synthesized effects, so replace or supplement them with authorized recordings when a more realistic sound is needed.
