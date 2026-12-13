# From home videos to a finished film

Make a private working folder outside both the source folder and the public repository. Keep editing copies, plans, the source log and temporary files there. Run the commands below from that folder.

Set `SK` to the absolute path of the directory containing `scripts/` and `requirements.txt`. In the English ZIP, this is the extracted `pet-body-language` folder.

<!-- repo-only -->
In a repository checkout, go up two levels from `locales/en/` to find the scripts.
<!-- /repo-only -->

The examples use a POSIX shell. On Windows, adapt paths and commands for your shell. In PowerShell, use `$SK` and a Python 3.11+ interpreter such as `py -3`.

```sh
SK="/path/to/pet-body-language"
python3 -c 'import sys, numpy, PIL; assert sys.version_info >= (3, 11)'
ffmpeg -version
ffprobe -version
ffmpeg -hide_banner -h filter=scale | grep reset_sar
python3 -B "$SK/scripts/prepare.py" "/path/to/originals" "$PWD/proxy" --size 720
```

FFmpeg must support libx264, AAC and `reset_sar`. HLG footage also needs the `lut3d` filter. Rendering uses NumPy, Pillow with `ImageFont.getlength` and fonts that cover the on-screen text. Test the voice before editing. Get permission before using paid speech synthesis.

Before batch processing, verify Video Understanding in Codex using one approved clip. Make a technical copy of just that clip first if needed. A local script test cannot confirm video access.

## Check the footage

In `proxy/inventory.json`, each clip's `source`, `id`, `proxy` and `seconds` connect the original to its editing copy. The script accepts MOV, MP4, M4V, WebM, MKV, AVI, MTS and OGV. It skips hidden files and symbolic links.

- `ok` means the file passed the technical checks. Review the footage to see what the camera captured.
- `duplicate` points to an earlier copy. Use the first one.
- `check` needs investigation. Read the error before using the clip.

Use a fresh output folder if the collection or color conversion changes. Hashes catch exact duplicates. Check opening and closing frames to find excerpts and copies shared at different resolutions.

Compare color, contrast, aspect ratio, orientation, first and last frames, sound and duration with the original. Editing copies run at up to 30 frames per second. Return to the original for fast or ambiguous movements. HLG to SDR conversion is approximate. Convert PQ footage separately. To examine a short interval, extract frames into an empty folder.

```sh
mkdir detail
ffmpeg -nostdin -ss 2.8 -i "/path/to/original.mov" -t 1.5 -vf "showinfo,scale=480:-2" -fps_mode passthrough "detail/%04d.png"
```

Relate the `showinfo` timestamps to the start of the selected interval. Frame numbers alone cannot tell you elapsed time in a variable frame rate recording. Check the original track timestamps separately when grading footage or aligning sound with movement.

## Checking small movements

Choose the start and end criteria before measuring. For eyelids, mark the first frame showing closure and the first frame showing reopening. For a tail wag, find one extreme, the opposite extreme and the return. Check the neighboring frames on both sides. Record the original timestamps and the difference.

For variable frame rate video, FFprobe can list the presentation timestamps. This example numbers frames from zero.

```sh
ffprobe -v error -select_streams v:0 -show_frames -show_entries frame=best_effort_timestamp_time -of json "/path/to/original.mov" > frames.json
python3 -c 'import json; frames=json.load(open("frames.json"))["frames"]; print([(i,f.get("best_effort_timestamp_time")) for i,f in enumerate(frames) if 120<=i<=143])'
```

Replace 120–143 with the relevant range in the original. Frame numbers from an editing copy at a different frame rate will not match. Subtract the original presentation timestamps. If each boundary is uncertain by one frame, the duration may be off by up to two frame intervals. Round to the precision the recording supports. If that uncertainty spans a coding threshold or the contact point is hidden, describe only what is visible.

Label playback speed and quote durations in original time. After rotation or cropping, check each marker against the eye, paw or other visible landmark. Stop tracking when it disappears. Match scale and speed in comparisons. Align the original tracks before comparing a sound with a movement. Distinguish the narrator's words from speech in the recording.

The renderer supports static circles on freeze frames. For a moving marker, chart or synchronized split screen, make a separate insert in the working folder and review it in the export. Keep private recordings out of speech services. If the owner has authorized ElevenLabs for this project, send only the script, reuse approved takes and report any known credit usage.

## Edit plan

Save a UTF-8 file named `plan.json`. This example illustrates the format. Replace the filename, times, positions and text with values checked against the footage.

```json
{
  "language": "en",
  "title": "The head turn",
  "size": [720, 1280],
  "voice": "Samantha",
  "rate": 172,
  "sources": {"s1": "proxy/012345abcdef.mp4"},
  "scenes": [
    {"src":"s1", "start":0.1, "end":5.5, "hero":true, "above":true, "kicker":"Body language", "title":"Watch the ears"},
    {"src":"s1", "start":1.1, "end":3.1, "speed":0.5, "above":true, "title":"Take another look"},
    {"src":"s1", "start":2.1, "freeze":2.8, "marks":[[0.46,0.42,0.1]]}
  ],
  "narration": [{"at":1, "offset":0.25, "text":"When did the head turn?"}],
  "credits": "Include creators, source titles, links, licenses and changes where required"
}
```

- Keep `"language":"en"` for English replay and freeze labels. Write your own titles and narration in English. Use absolute paths or paths relative to the plan for video, fonts and audio. Forward slashes work well in Windows JSON paths.
- `size` sets width and height in even pixels. The bundled Martian Grotesk is the default. If needed, set top-level `bold` and `regular` to local font files. Check legibility and avoid covering the action. Use `\n` for line breaks in JSON.
- All times are in seconds. A scene lasts `(end − start) / speed` or `freeze`, rounded to the nearest 1/25 second. Normal speed is `1`. Freeze frames and speed changes get automatic labels and play only narration. At normal speed, `volume` multiplies the original sound level. Set it to `0` for silence. Speech lowers the background level. Use `badge` to label normal-speed replays.
- Each entry in `marks` gives the center as fractions of the final frame's width and height from the top left, then the radius as a fraction of the shorter side. Place circles on freeze frames. Never add a guessed line of sight. Set `above` to move a title to the top or `hero` for the cobalt title band. Keep the ears and paws clear of the band. Inspect the final overlays.
- List narration lines in chronological order. `at` is the zero-based scene index and `offset` is the delay from that scene's start. A line may continue across a cut. Spell out numbers, strip formatting from speech input and leave natural pauses around important sounds.

## Voice and captions

- On macOS, the renderer uses `say` for lines without a supplied audio file. Run `say -v '?'` and set `voice` to Samantha or another installed English voice.
- On any system, supply an existing recording in the line itself, for example `{"at":1,"offset":0.25,"text":"When did the head turn?","audio":"voice/01.wav"}`. Use a WAV or MP3 that FFmpeg can decode. This skips synthesis for that line. Outside macOS, supply a file for every spoken line.
- Test tricky names and technical terms in full sentences. Listen for pronunciation, stress and timing. Replace only the affected line using `audio` and check its transitions in the final MP4. If you cannot listen, tell the owner that pronunciation still needs review.
- If narration is unavailable, agree on a captioned version with the owner. Put short explanations in the relevant scene titles and set `"narration":[]`. Original audio remains at normal speed. Check that viewers have time to read each caption.

```sh
python3 -B "$SK/scripts/render.py" plan.json result.mp4 --stage voice
python3 -B "$SK/scripts/render.py" plan.json result.mp4 --stage check
python3 -B "$SK/scripts/render.py" plan.json result.mp4 --stage mix
ffprobe -v error -show_entries stream=codec_name,width,height,duration result.mp4
```

The `voice` stage creates AIFF files for lines using `say`. If a file is empty, check the process's access to system speech synthesis. The `check` stage checks line durations, overlaps and overruns. You can run `video` separately while refining the script. The `mix` stage builds missing shots, mixes the audio, checks decoding and writes `result.work/timeline.json`. Omit `--stage` to run the full sequence. Use a fresh MP4 filename for each new export.

Keep the plan and source log together. Match each claim to the original timecodes and relevant research. Flag tentative explanations. Watch the export and listen to the finished mix. Check rights for any public material and include the creators, titles, links, licenses and changes as required.
