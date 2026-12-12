# Review Desk link and video guide

For [installation and model setup](../../README.md), use the three requirements files in this directory. Automatic playback requires Edge, Playwright and a cached Whisper Tiny model.

## Watch a public video

Paste a YouTube link into Assistant. Review Desk opens an isolated player and analyzes speech and sampled images locally. When evidence appears, ask a question. The progress bar follows playback. Speech and frame counts show unfinished analysis. A slow model can finish after playback ends.

The first ten minutes are eligible for review. Images are sampled near the opening and about every 30 seconds thereafter. A new browser page can resume from the most recent sample if playback stalls. If retries fail, use Watch again or inspect the partial evidence. Ads, inaccessible videos and missing audio may affect results. The app does not sign in to YouTube.

## Inspect evidence

Open Link Agent for individual timestamped observations. Public HTTPS pages, GitHub repository READMEs, GitHub file links and supported direct media links use Open source. For an authorized local clip choose Upload, then Analyze video. The selectable frame interval applies to local clips and direct media, independently of automatic YouTube playback.

Use Save to library only for material you want to keep. The database stores extracted evidence and source labels in plaintext. Downloaded evidence JSON excludes raw frames.
