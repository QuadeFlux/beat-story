# Beat Story · v3.0.0

[![Lights Out, a silent 20-second animated preview of two dorm rooms signaling with lamps](examples/lights/preview.webp)](examples/lights/lights.mp4)

**Lights Out** · 20 seconds · 10 shots · 32 sound effects<br>
[Watch with original sound effects](examples/lights/lights.mp4) · [View the shot sheet](examples/lights/storyboard.jpg) · [中文](README.md) · [Download ZIP](https://github.com/QuadeFlux/beat-story/releases/download/v3.0.0/BeatStory-3.0.0.zip)

Turn a story and a local music track into a 2D animatic. Codex or Claude Code writes the scene plan and captions, and can write custom drawing code. Beat Story analyzes music and schedules movement, cuts, titles and foley on a shared timeline. Drawing, mixing and encoding run locally. No extra image or video generation API is required by the default workflow.

## Quick start

1. Extract the whole ZIP, including the hidden `.claude` directory. Open the folder containing `requirements.txt` in Codex or Claude Code. Work only with trusted projects. Episode-specific `custom.py` files execute Python code.
2. Install Python 3.10+ (3.12 recommended), FFmpeg with the ass filter, libx264 and AAC, ffprobe, and a CJK font such as Noto Sans CJK. Make the executables available on PATH. See [system dependencies](README.md#系统依赖) for platform notes. An installed font can be selected with `BEATSTORY_FONT`.
3. Run `python install.py` on Windows or `python3 install.py` on macOS/Linux. It sets up NumPy and Pillow inside the project's .venv and checks external tools. For later commands use `.venv/Scripts/python.exe` or `.venv/bin/python`. You may ask the assistant to help.
4. Paste either prompt below. In Claude Code you can also invoke `/beat-story` with your request from this project. The bundled examples, offline helper and most engine messages use Chinese. Ask your assistant for English captions and output.

### Try a built-in example without a song

```text
Read .claude/skills/beat-story/SKILL.md and use this project's virtual environment.
Run tests/gen_music.py music/demo with the project Python and choose music/demo/paper-rain-92.wav.
Create a new episode with the homework template. Keep its existing story and shots.
Render a 20-second, 16:9 preview with continuous music, timed captions and foley, no narration.
Give me the MP4, contact sheet, timing table and editable project, then wait for feedback.
```

To run it manually with the virtual environment activated, use a fresh episode name.

```sh
python tests/gen_music.py music/demo
python .claude/skills/beat-story/engine/bs.py new episodes/first --template homework --music music/demo/paper-rain-92.wav
python .claude/skills/beat-story/engine/bs.py build episodes/first
```

### Make an original animation

Put one local track you have permission to use in `music/` (for example WAV, FLAC, MP3 or M4A). A streaming URL alone cannot supply the audio. Choose a track long enough for a continuous segment, with distinct attacks and a clear change in energy.

```text
Read .claude/skills/beat-story/SKILL.md. Create a new 20-second 16:9 episode with the song in music/.
Ask me if the song is missing or ambiguous.
Story: Everyone wants to leave the office but nobody goes first. An intern says goodbye.
Laptops snap shut in sequence. The camera pulls back. Only the intern is still there.
Pick a continuous music segment. Time gestures, props, cuts and sound effects to the music.
Use simple 2D silhouettes, no narration and readable English captions that enter on beats.
Show the reveal before explaining it. Render an MP4 and share the contact sheet, cue table and project.
Stop before polishing the art.
```

You can replace automatic selection with “Align the first frame of the reveal to 50 seconds in the original track and work backwards” or “Start the music at 32 seconds and use the next 20 seconds.” The time refers to the original track. A locked position can be weak musically. Listen before accepting it.

## Review and revise

Start with `episodes/first/runs/v01/film.mp4` and `check.jpg`. Inspect `cues.csv`, `caption-beats.csv`, `fx.csv` and `timing.json`. Keep the whole episode folder and original song. Ask for a new version, for example “Have the intern hesitate for half a second before turning around. Keep all laptop impacts and caption times unchanged. Tell me if there isn't enough room.” New styles may require additional drawing code. Once approved, request a 1920×1080 export at the original frame rate.

The editable [Lights Out scene](examples/lights/scene) uses the same recording of *Chaikovsky* as the timing reference. Supply your own matching version to [rebuild it](examples/lights/README.md#本地复现). The preview is silent. The MP4 contains foley only. *Half a Sentence* on the website was individually art-directed. Its private characters and card animation are not included.

## Limits and rights

- Native landscape 16:9, default 960×540, up to 1920×1080 at 30 or 60 fps. Vertical compositions require reframing. No voice synthesis or lip sync.
- Irregular rhythms may need a manual cue. Inferred beats are marked. Check timing, caption readability and audibility yourself.
- Detailed fingers, complex walks, fights and character interactions require extra work. A one-line idea is enough to begin a draft. Finishing a custom film takes iteration.
- Code, documentation and original examples are free under the [MIT license](LICENSE). No commercial songs are bundled. Third-party fonts, tools, recordings and other inputs remain subject to their own terms. Assistant usage may incur charges.

[Website](https://quadeflux.com/) · [X @Quadeflux](https://x.com/Quadeflux) · [Changelog](CHANGELOG.md) · [quadeflux@gmail.com](mailto:quadeflux@gmail.com)
