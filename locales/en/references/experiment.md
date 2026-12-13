# What does motion add?

Show the same short episode under three conditions.

| Condition | Material |
| --- | --- |
| A | One central frame |
| B | The full clip without sound |
| C | The same video stream with sound |

Comparing A and B tests what changes with the presentation format, including how much visual information is available. Comparing B and C asks what sound adds. A single run cannot separate the effect of sound from normal variation between answers.

## Preparation

1. Choose the sample in advance. Include quiet scenes, transitions and cases where part of the animal disappears from view. Record how you selected them. Let the script choose the central frame. Count replays and excerpts from one event only once.
2. Review the originals and write one checkable fact per criterion for each case. Flag which facts require seeing a sequence. Separate animal movements, changes in the surroundings and sound. Record acceptable wording and rules for partial answers before reading any responses. An animal's subjective experience cannot serve as ground truth.
3. Use the private working folder and `SK` path described in the [production guide](production.md). Save `episodes.json` with a unique ID per case. Paths may be absolute or relative to the working folder. The times below are in seconds.

```json
[{"case":"Q1", "file":"/path/to/video.mp4", "start":0.5, "end":6.5}]
```

```sh
python3 -B "$SK/scripts/trials.py" episodes.json "$PWD/blind" --language en
```

Choose a new output directory. The script creates `A/`, `B/` and `C/` with independently randomized filenames and an identical English `question.txt`. Keep `key.json` private. It contains original paths and matches the three presentations to each case.

Use clips with an audio track for the full comparison. Exclude cases without audio from any estimate of the effect of sound. Convert HDR footage to SDR first. Check aspect ratio, orientation, brightness, duration and the time of the first frame.

The script makes C at 24 frames per second, extracts its middle frame as a PNG for A and copies its video stream into B without re-encoding. For an even frame count, it picks the later of the two middle frames. The `center_seconds` field estimates the corresponding time in the source.

## Independent reviews

Give each of three fresh Codex agents with no conversation history access to one condition only. Each agent reads its own `question.txt` and samples. Keep original filenames, the key, scoring criteria and other answers out of sight. Omit expected actions and pet names from the instructions. Vary sample order independently across conditions.

Use the same model, frame sampling interval and replay opportunities for B and C. Verify actual tool calls. Record sampling rates, skipped material and deviations from the protocol. If independent contexts or audio playback are unavailable, label the exercise a demonstration and state which comparisons were skipped. Missing audio tells us nothing about whether sound helps.

## Scoring and reporting

Save every response in full. Have a separate reviewer check each answer against the originals. Give a criterion `1` for an explicit correct observation and `0` for a missed observation. A justified decision to abstain when something is hidden also scores `0`. Keep that distinction in the notes.

Record contradicted actions in `mistakes` and unsupported categorical claims about the animal's internal state in `overclaims`. Explain uncertain cases in `note`. Record what was audible and whether the source was visible in `audio`. Preserve the same criterion order in A, B and C. This fictional `scores.json` illustrates one case with three criteria.

```json
[{
  "case":"Q1", "A":[1,0,0], "B":[1,1,1], "C":[1,1,1],
  "mistakes":{"A":[],"B":[],"C":[]},
  "overclaims":{"A":[],"B":[],"C":[]},
  "note":"All three identify the raised paw. Only B and C report the step forward and the return.",
  "audio":"A tap is audible in C. Its source is out of frame."
}]
```

```sh
python3 -B "$SK/scripts/score.py" scores.json > totals.json
```

The script totals the manual scores. Check the case list against the key and criterion order against the original rubric. Report denominators, hits, misses and both types of error for each condition. Report results for time-dependent criteria separately. Keep examples of improvement, ties and declines where available. With equal totals, check whether a different observation replaced one that was lost.

Include the relevant excerpts, timestamps and differences in wording in the private report. A result from a deliberately selected sample applies to those clips. It cannot establish the model's overall accuracy. To assess the contribution of sound more reliably, repeat the conditions in independent runs and record the presentation order.
