# TypeReel

**Style your subtitles and sync them to speech on Windows.** Give TypeReel your video and script. It follows your voice word by word, even when you switch between Roman Urdu and English in the same sentence.

<p align="center">
  <a href="docs/images/demo-first.png"><img src="docs/images/demo-first.png" width="388" alt="Roman Urdu aur English? Dono ek hi script mein."></a>
  <a href="docs/images/demo-second.png"><img src="docs/images/demo-second.png" width="388" alt="Har word, voice ke saath. Bilkul free. No watermark."></a>
</p>

<p align="center">
  Demos &nbsp; · &nbsp; <a href="docs/demo.mp4">Full caption</a> &nbsp; · &nbsp;
  <a href="docs/progressive.mp4">Progressive reveal</a>
</p>

<p align="center"><strong>Free to use · No watermark · No dedicated GPU required · Offline after setup</strong></p>

## What you can do

- **Keep your own wording.** Paste a script or open a text file. TypeReel uses forced alignment to find when each word was spoken.
- **Choose how words appear.** Show the whole caption at once or reveal each word as you say it. Earlier words stay in place until the next caption.
- **Choose what stands out.** Pick Editorial, Poster, Ink, or Modern. Click a word to emphasize it, then adjust the accent color, size, and height.
- **Export your captions.** MP4 includes your video and styled captions. Transparent MOV contains captions for use over your video in a compatible editor, with a choice of including the source audio or leaving it silent. SRT keeps the text and caption times. Transparent MOV files can be large.

## Get started on Windows

Use **64-bit Windows on an x64 processor** with Chrome or Edge. Allow at least **2 GB of free space** plus room for your video and exports.

1. Download the repository ZIP and choose **Extract All** in File Explorer.
2. Open the extracted folder and double-click **`Start.cmd`**. Keep its window open while editing.
3. The first launch downloads about **440 MB**, including a private copy of Python, the speech model, and video tools. You can run TypeReel offline afterward.

The editor runs locally in your browser. Your video, audio, and script stay on your PC. You don't need an account or a separate Python installation.

[Windows setup guide for v1.0.0](docs/Windows.txt)

## Try it with speech

The opening demo is silent and uses illustrative timings. To hear the alignment at work, use the bilingual recording included in the [Test folder](Test/).

1. Click **Choose video** and open [Test/mixed.mp4](Test/mixed.mp4).
2. Click **Open .txt / .srt** and select [Test/script.txt](Test/script.txt).
3. Set **Words per caption** to **4 words**, then click **Align script to speech**.
4. Press play. Under **Typography → Word display**, switch between **Full caption** and **Progressive reveal**. You can switch without aligning again.
5. Review captions marked **Check**, then choose **Export** or **Save SRT**. Save your files before clicking **Quit**.

## Save and reopen a project

Saving a project is optional. Use **Project > Save project** to keep your script, captions, word timings, edits and style in a `.typereel` file. Use **Save project** again to update the same file, or **Save as** to create a separate copy. Use **Open project** to resume a saved file. Keep your original video: it is not embedded in the project file. TypeReel remembers its location and asks you to locate it if it is missing or does not match. After reconnecting a moved video, save the project to keep its new location. The project file contains the local video path.

To offer your last saved or opened project at startup, select **Reopen last saved project at startup** in the **Project** menu. TypeReel reopens the saved project file and reconnects the video when available. If the project file is missing, TypeReel can recover the last locally stored copy; use Save as to save that copy. Projects restored from older versions may need to be opened from their project file once so TypeReel can remember where to save them. You can continue a quick task and export without saving a project.

## Export your captions

Click **Export** and choose **Finished MP4** to save your video with styled captions and audio. To use the captions in another editor, choose **Transparent MOV**. This creates a transparent caption layer without the source video; select **Include source audio** if you also want the first audio track. Place the MOV at the start of the matching video in a compatible editor. Transparent MOV files can be large.

Choose **Save SRT** for editable caption text and cue times. SRT does not retain styling or individual word timings.

## Write a script that matches your voice

Write Roman Urdu in Latin letters. Include repeats and small words you actually said. Start a new line wherever you want a caption break.

```text
Aaj hum aik short video banayenge.
Sirf 48{forty eight} seconds mein.
```

If you say *forty eight*, the second line displays **48**. If you say *artalees*, write `48{artalees}`. You can also write `COD{see oh dee}` for initials.

### Timing tips

- **Words per caption** is a maximum. Pauses, punctuation, and line breaks can create shorter groups.
- **Start here** and **End here** adjust the selected caption. Re-aligning resets manual timing and emphasis edits.
- Imported SRT files contain caption times only. To reveal individual words, align the imported text to speech first. This regenerates the caption boundaries.
- Background music, overlapping voices, and differences between the recording and script can reduce accuracy. Listen back before exporting.

## Limits and troubleshooting

Clips can be up to 10 minutes, 4 GB, 4096 pixels per side, and 400 captions. MP4 exports fit within 1080 × 1920 or 1920 × 1080 without upscaling. TypeReel uses the first audio track.

| Problem | What to try |
| --- | --- |
| The editor won't open | Run `Start.cmd` and open the full local address printed in the launcher. Each session has a new address. |
| Setup stops | Extract the ZIP to a short writable path and run `Start.cmd` again. If prompted, install the [Microsoft Visual C++ x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe). |
| The video won't play | Try an H.264 MP4 with AAC audio. |
| Words appear at the wrong time | Check the spoken wording and number pronunciations, then align again before making manual edits. |

## Project files

| Folder | Contents |
| --- | --- |
| [app/typereel](app/typereel/) | Speech analysis, word alignment, caption grouping, typography, video export, and local server |
| [app/web](app/web/) | Browser editor, preview controls, demo script, and SRT tools |
| [tests](tests/) | Automated checks for the caption engine and editor |
| [Test](Test/) | Bilingual recording, sample script, and credits |

## Third-party credits

TypeReel uses the [XLS-R forced aligner](https://huggingface.co/13fragments/xls-r-300m-forced-aligner) on the CPU. See the [model notice](app/Model-Notice.txt) and [model license](app/Model-License.txt). Video encoding uses FFmpeg through imageio-ffmpeg. The [font folder](app/fonts/) includes the license for each bundled typeface.

The speech test combines Urdu recordings from Google FLEURS with synthetic English speech. See [recording credits and edits](Test/Credits.txt) for attribution.
