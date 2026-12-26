---
name: kathashift
description: Produce narrated, textured cinematic stickman documentaries and animated stories as vertical videos. Use when a user asks to make a story or explainer in this visual style, including historical, eerie, educational or fictional stories.
---

# KathaShift

Turn the user's story into a finished local video. Choose the visual setting and tone from the story. Keep the textured environment, articulated stickman presenter, motivated camera movement and clear captions. Do not add Eerie Archives branding, episode numbers, horror styling or a fixed intro unless requested.

## Setup

Read [README.md](README.md) for installation. On first use run `python setup.py` from this skill directory. It creates an isolated Python environment, installs dependencies and finds Blender. If Blender is missing, setup offers a local official portable download on supported Windows/Linux x64 systems. Explain the download size and request any platform-required permissions before downloading. On other systems use an installed Blender 4.2+ or set BLENDER_PATH. No API key is required. Edge TTS sends narration text to Microsoft over the network.

## Produce

1. Write a focused script and divide it into visual beats. For factual stories verify claims against reliable sources and include links in the project. Distinguish illustrations from documentary evidence.
2. Create a new project folder outside the skill. Write a story JSON using [references/story-format.md](references/story-format.md). Choose appropriate sets, colors, camera moves and presenter gestures. Use painted plates from assets only when relevant; for other settings use Blender sets or user-authorized artwork. Add topic-specific props or extend the Blender scene script where needed.
3. Run `.venv/Scripts/python.exe scripts/produce.py --story PATH --output FOLDER` on Windows, or `.venv/bin/python scripts/produce.py ...` on Unix. Use `--preview` first to inspect representative frames. The full run creates a vertical MP4, SRT, narration and source metadata. Do not overwrite an existing finished project.
4. Inspect the preview and final video for scale, visible feet, expressive gestures, captions, audio clarity and smooth shot transitions. Correct weak shots and pronunciation. Render again into a new output folder. Music stays below speech.
5. Return the video path and caption file. Publishing and scheduling require a separate explicit request.

## Visual direction

Keep the guide large enough to read, with a planted contact shadow and directed gaze. Alternate wide views, interactions and reactions. Show the action described by the narration. Use gentle camera motion, atmospheric light and textured surfaces. For objects such as boats, animate their motion in the set. Avoid repeatedly returning to the same frame. Use the supplied painted scenes only when they match the story.
