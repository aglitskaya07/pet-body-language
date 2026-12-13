[Русский](README.md) · **For Codex with Video Understanding only**

# How your pet communicates

Bulka meets another dog. Her tail is wagging. Try covering the tail with your hand for a second. Which way are her paws moving?

**Pet Body Language** is a Codex skill that turns home videos of your dog or cat into a short, personal science documentary. Watch the encounter at normal speed, catch a small movement on replay and see which explanations the footage supports. The story depends on what your pet actually does.

**[Watch Bulka Under the Microscope](https://github.com/aglitskaya07/pet-body-language/releases/download/v1.1.0/bulka.mp4)** (Russian audio and captions, MP4, 2:30, 98 MB) · [Read the scene guide in English](examples/bulka.en.md)

<a href="https://github.com/aglitskaya07/pet-body-language/releases/download/v1.1.0/bulka.mp4"><img src="examples/cover.jpg" width="24%" alt="Bulka at the start of the film"> <img src="examples/science.jpg" width="24%" alt="Nose licks in two experimental conditions"> <img src="examples/sound.jpg" width="24%" alt="Both dogs start turning before the knock on the audio waveform"> <img src="examples/blink.jpg" width="24%" alt="Two eye movements recorded 15 seconds apart"></a>

## Which videos to choose

Put **one pet’s everyday videos from different days and situations** in a folder. Try 20–40 clips for a first film or just a few to test it out. Original phone recordings such as MOV and MP4 work in portrait or landscape. There’s no need to label emotions.

- **Wide shots.** During play or a greeting, keep both animals in view, including paws, body and tail. A few seconds on either side of a pause can show who restarts the game.
- **Close-ups.** Look for a steady view of the eyes, ears and muzzle in good light. It helps to see the usual position of the ears before anything changes.
- **Scenes with sound.** Keep the original soundtrack, normal speed and an uninterrupted stretch before and after the action. That makes it possible to compare the start of a head turn with a knock or a human voice.
- **Clips to compare.** Include quiet moments and similar encounters on different days. The same gesture followed by different actions can make a compelling scene.

A clip showing only the face can still help with facial movements. Use natural encounters. Never frighten your pet, withhold a reward or stage a meeting to get a reaction.

## Try it in Codex

Open your video folder as a project in **Codex on your computer**. The session needs Video Understanding, permission to read the selected folder and the ability to run editing tools. Paste this prompt and change the name and species.

> Use the English skill from https://github.com/aglitskaya07/pet-body-language to make a short science documentary in English about my dog Bulka’s body language using the videos in this folder. Replay details I might miss and explain what they could mean.

Codex checks one clip first and tells you if Video Understanding is unavailable. If Codex can’t open GitHub, [download the English skill](https://github.com/aglitskaya07/pet-body-language/releases/download/v1.1.0/pet-body-language-en.zip), unzip it and point Codex to the extracted `SKILL.md`.

**Keep your videos off GitHub.** The editing scripts work on local copies. Video Understanding may require transferring footage and sound to a server. Choose clips you are comfortable sharing with the service. Check for private conversations, documents and other personal details.

## What you get

**An MP4 film**, typically 2–4 minutes long, with original scenes, replays, freeze frames and visual cues. A handful of clips might yield just one detailed sequence. On macOS, the included editor can use an installed English voice. On any system, supply a recording or choose on-screen text.

**A short viewing guide** with timestamps in your originals, links to the studies, alternative explanations and an introduction you can share with viewers.

Bulka’s Russian episode uses ElevenLabs narration. We made an animated chart, synchronized split screens and an audio waveform for specific scenes. The techniques used in your film will depend on the material. Paid narration is optional and costs extra.

## The science behind the film

**What you can see.** Researchers use catalogs of observable actions called ethograms. The skill has separate guides to posture, movement and interaction in [dogs](locales/en/references/dog.md) and [cats](locales/en/references/cat.md). During the greeting, Bulka steps back, pauses and reaches toward the other dog again. Her tail wags as she moves in both directions.

**How facial movements are described.** [DogFACS](https://animalfacs.github.io/DogFACS/), the Dog Facial Action Coding System, describes visible movements of a dog’s face using facial anatomy. For instance, [published criteria](https://pmc.ncbi.nlm.nih.gov/articles/PMC6917793/#Tab4) use half a second of eyelid contact as the dividing line between a blink and an eye closure. The film compares visible actions with those definitions. Certified DogFACS coding requires specific training.

**What a gesture might mean.** [Bremhorst and colleagues](https://link.springer.com/article/10.1007/s10071-021-01532-1) filmed dogs waiting for a reward and facing a visible reward they couldn’t reach. The [observations](https://static-content.springer.com/esm/art%3A10.1007%2Fs10071-021-01532-1/MediaObjects/10071_2021_1532_MOESM1_ESM.xlsx) show nose licks in 4 of 82 three-second clips while waiting and 14 of 82 when the reward was out of reach. In the other 68 clips of the second condition the dogs never licked their noses. Individual dogs appeared in several clips. A single nose lick gives us too little evidence to say Bulka felt frustrated.

**Cats have their own research.** In [a study of slow blinking](https://www.nature.com/articles/s41598-020-73426-0), cats narrowed their eyes more often when owners slow-blinked at them than when owners didn’t interact with them. Seeing the human’s actions matters when comparing a home video with this experiment. A sleepy cat filmed in isolation leaves room for other explanations.

## What the method can tell you

- You can check whether both dogs started turning before the knock. What happened off camera is still unknown. If the audio is out of sync, even the order may be uncertain.
- Slow motion helps you inspect recorded movement. It cannot recover eyes hidden by fur, paws outside the frame or movement between exposures.
- A pattern in one pet requires independent encounters. A replay, a copy and a second angle of the same greeting all count as one event.
- Codex can misread a movement. Check important claims against the originals. A pet’s emotional state remains a hypothesis. Don’t use the film to diagnose a condition or decide whether an interaction is safe.

<details>
<summary>Codex instructions, references and technical checks</summary>

[English skill](locales/en/SKILL.md) · [Production](locales/en/references/production.md) · [Viewing guide](locales/en/references/method.md) · [Comparing stills, video and sound](locales/en/references/experiment.md)

For a one-off project, download the repository to a separate directory. To install, extract one language edition into your personal Codex skills directory. Both ZIPs use the same folder name, `pet-body-language`.

Editing requires Python 3.11+, the packages in [requirements.txt](requirements.txt), FFmpeg with libx264, AAC and `reset_sar`, and FFprobe. [Martian Grotesk](https://github.com/evilmartians/grotesk) is bundled under the [SIL Open Font License 1.1](fonts/OFL-MartianGrotesk.txt).

Run `python3 -B tests/smoke.py` from the repository root to test the editing workflow on synthetic footage. Access to Video Understanding and the accuracy of behavioral interpretations require separate checks. Run `python3 -B tools/package.py dist` to build both language editions.

</details>
