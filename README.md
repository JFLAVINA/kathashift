# KathaShift

Cinematic 2.5D story animation for Codex. Textured illustrated scenes, articulated characters, motivated camera cuts, narration, captions, original music and synchronized effects.

## Install in Codex

Ask Codex

> Install KathaShift from https://github.com/JFLAVINA/kathashift and run its setup.

Codex should clone the repository into its skills directory, run setup, and report any missing prerequisites. Restart Codex if the skill is not listed. Setup needs Python 3.11+, Git and internet access. It creates an isolated environment and installs the Python dependencies. It detects Blender or downloads the official portable Blender 4.5.3 archive on supported Windows/Linux x64 systems when needed (roughly 400 MB). The download is checked against Blender's published SHA-256. On other platforms install Blender 4.2+ and set BLENDER_PATH. No paid API key is configured.

Manual Windows PowerShell installation

```powershell
git clone https://github.com/JFLAVINA/kathashift "$HOME/.codex/skills/kathashift"
python "$HOME/.codex/skills/kathashift/setup.py"
```

On macOS/Linux use `python3 ~/.codex/skills/kathashift/setup.py`. Set `BLENDER_PATH` to an existing executable or pass `--blender PATH`. Use `--no-download` to prevent a Blender download. Setup unpacks the included asset archives and writes local runtime configuration. Installed environments and generated videos are excluded from Git.

## Create a video

Prompt Codex with your story, language and desired length. For example

> Use KathaShift to make a 45-second vertical story about a missed train, with English narration and quiet suspense music.

Codex should write a scene JSON, adapt the artwork and action, preview it, render to a new folder, and inspect the result. For factual stories, verify sources and include links.

To run the included example on Windows, from this directory

```powershell
.\.venv\Scripts\python.exe scripts/produce.py --story examples/coastal-story.json --output outputs/coast-preview --preview
.\.venv\Scripts\python.exe scripts/produce.py --story examples/coastal-story.json --output outputs/coast-film
```

On Unix use `.venv/bin/python`. Use a new or empty output directory. A full run produces `final.mp4`, `captions.srt`, narration, the story and timing metadata. Default delivery is 1080 � 1920 at 24 fps, composited at 720 � 1280 and upscaled. Rendering speed depends on the machine.

## What's included

- `SKILL.md` and `references/animation-standard.md` � direction, acting, contact, camera and review standards.
- `setup.py` and `requirements.txt` � isolated installation, asset extraction, Blender detection and optional portable download.
- `scripts/produce.py` � scene-based renderer, Edge speech, word-timed captions, original synthesized score and FFmpeg assembly.
- `scripts/blender_set.py` � editable procedural Blender environments.
- `examples/`, `references/story-format.md` and bundled illustrated plates � starting points for new stories.
- `reference/call-from-home/` � the detailed, story-specific painted-rig V6 reference source, timeline, artwork and finished audio mix. It demonstrates advanced pose warping, facial acting, contact, staging and sound. It is a fixed story and requires new artwork, landmarks and timing for a different story.

After setup, preview the detailed reference on Windows

```powershell
$env:OPENBLAS_NUM_THREADS = "1"
.\.venv\Scripts\python.exe reference/call-from-home/render_final_pass.py --preview
```

The full reference render uses the same command without `--preview`. It writes its MP4 inside `reference/call-from-home/alternate-cut`. This is a long render. The example mix is supplied for reproduction. New stories require new narration and a newly synchronized mix.

## Voices, rights and limitations

Edge TTS uses Microsoft's online speech service and sends narration text to it. Voice availability and service terms can change. Listen to pronunciation before publishing. Set a voice, rate and pitch in the story JSON. No private voice model or third-party voice recording is included. Use only art and audio you have rights to use. The procedural score is generated locally. Bundled artwork is illustrative and should not be presented as documentary evidence.

Blender, FFmpeg, Python packages and speech services have their own terms. Review those terms for your intended use. The general renderer provides a moving presenter and scene effects. Detailed hand contact, bespoke acting and shot-specific foley require editing the scene and animation source. Review the encoded video and sound before publishing. KathaShift never uploads or schedules videos automatically.