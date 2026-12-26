---
name: kathashift
description: Create cinematic 2.5D illustrated stickman stories and narrated documentaries with textured settings, articulated acting, music, sound effects and captions. Use when the user requests KathaShift or this animation style.
---

# KathaShift

Read [the production workflow](references/production-workflow.md) and [the animation standard](references/animation-standard.md). Preserve the requested story, language and art direction. Archive doors, episode branding and horror effects belong only to stories that request them.

## Setup

Read [README.md](README.md). On first use run `python setup.py` in the skill directory. It creates an isolated environment, checks and unpacks bundled assets, installs dependencies and locates Blender. If missing, setup downloads official portable Blender on supported Windows/Linux x64 systems. Explain the download size and obtain any required platform permissions. Use `--no-download` to prevent downloading. On other platforms set BLENDER_PATH to an installed Blender 4.2 or later. Edge TTS sends narration text to Microsoft. No paid API key is configured.

## Production

1. Write the story as visual beats. For factual stories verify claims and record sources.
2. Create a new project folder. Use [the story format](references/story-format.md) for the general renderer. Choose relevant painted plates, authorized artwork or procedural Blender sets.
3. For detailed cinematic work, adapt the painted rigs, landmarks and contact curves from `reference/call-from-home/`. The general JSON renderer has a simpler presenter and cannot reproduce the painted reference quality by itself.
4. Use the requested voice. English defaults to Ryan Neural. For Tagalog try Angelo Neural or another available Filipino voice and review pronunciation. Create original music and synchronize effects to visible actions. Optional scene-relative foley is documented in the story format.
5. Run the renderer using the isolated Python environment. Preview first, then render to a new output folder. Inspect the encoded video and audio for contact, proportions, gaze, movement, captions and sound levels. Fix visible issues.
6. Return the video and captions. Publishing or scheduling requires a separate explicit request.
