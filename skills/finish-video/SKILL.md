---
name: finish-video
description: "Combine video clips and recordings into one MP4. Resize footage, normalize frame rates and keep audio aligned across silent cuts."
metadata:
  version: "1.0.0"
---

# Finish a video

Check the media folder and edit brief for approved takes, playback order and output size. Probe streams with FFprobe. Confirm ambiguous ordering instead of relying on file timestamps.

Use Python 3.11+, FFprobe and FFmpeg with libx264 and AAC. From the skill directory, pass complete MP4, MOV, MKV or WebM clips in playback order. Use a new output path on a filesystem supporting hard links.

```sh
python scripts/finish.py --size 1280x720 -o /work/final.mp4 /work/opener.mov /work/demo.webm
```

Choose even dimensions (default 1920×1080). The helper fits with black padding, rounds each clip to 30 fps, aligns the first audio track, adds silence and trims audio tails. It checks both tracks, frame count and full decoding before publishing. Prepare edits, alternate tracks, subtitles and HDR conversion separately.

Check the opening and closing frames, legibility and audio around cuts. Report unresolved timing or content issues.

On repeat runs, check private workspace notes and revalidate any saved conventions. With permission, record the verified resource role and conventions there for teammates. Omit credentials and private content. Leave the shared skill unchanged.

## Example requests

- Join the silent title card and the lecture. Start the sound when the lecture begins.
- Combine these portrait and landscape product clips into a 720p MP4 without cropping them.
- Make one training video from these three recordings. Check the audio at each cut.
