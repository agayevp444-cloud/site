---
name: video-montaj
description: Video editing / montage with ffmpeg — cut, trim, join clips, resize/crop for Reels, TikTok, Shorts (9:16) or YouTube (16:9), add music, burn subtitles, speed up, fade, extract audio, make thumbnails, compress. Use for "montaj", "video kəs", "reels", "subtitr", "video edit", "trim", "kesim", "altyazı". For animated graphics built from code (intros, kinetic text) use the Remotion skills instead.
---

# Video montaj (ffmpeg)

Work on copies; never overwrite the source. Write outputs next to the input as `<name>-<what>.mp4`
unless the user names a path. Check `ffmpeg -version` first; inspect every input with
`ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,duration -of compact <file>`.

## Defaults (state them in one line, then go)

- Codec: H.264 `-c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p`, audio `-c:a aac -b:a 160k`, `-movflags +faststart`.
- Vertical (Reels/TikTok/Shorts): 1080x1920, 30 fps. Horizontal (YouTube): 1920x1080.
- Keep the source frame rate unless a platform needs otherwise.

## Recipes

| Task | Command |
|---|---|
| Trim (re-encode, frame-accurate) | `ffmpeg -ss 00:00:05 -to 00:00:20 -i in.mp4 -c:v libx264 -crf 20 -c:a aac out.mp4` |
| Trim fast (keyframe, no re-encode) | `ffmpeg -ss 5 -to 20 -i in.mp4 -c copy out.mp4` |
| Join same-format clips | write `list.txt` with `file 'a.mp4'` lines, `ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4` |
| Join different clips | `-filter_complex "[0:v]scale=1080:1920,setsar=1[v0];[1:v]scale=1080:1920,setsar=1[v1];[v0][0:a][v1][1:a]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]"` |
| 16:9 → 9:16 crop to center | `-vf "crop=ih*9/16:ih,scale=1080:1920"` |
| 16:9 → 9:16 with blurred fill | `-filter_complex "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20[bg];[0:v]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2"` |
| Add music under voice | `-i video.mp4 -i music.mp3 -filter_complex "[1:a]volume=0.2[m];[0:a][m]amix=inputs=2:duration=first[a]" -map 0:v -map "[a]" -c:v copy` |
| Replace audio | `-i video.mp4 -i music.mp3 -map 0:v -map 1:a -c:v copy -shortest` |
| Burn subtitles | `-vf "subtitles=subs.srt:force_style='FontSize=18,Outline=2,Alignment=2,MarginV=60'"` |
| Fade in/out (dur D) | `-vf "fade=t=in:st=0:d=0.5,fade=t=out:st=D-0.5:d=0.5" -af "afade=t=in:d=0.5,afade=t=out:st=D-0.5:d=0.5"` |
| Speed ×2 | `-filter_complex "[0:v]setpts=0.5*PTS[v];[0:a]atempo=2.0[a]" -map "[v]" -map "[a]"` |
| Extract audio | `-vn -c:a libmp3lame -q:a 2 out.mp3` |
| Thumbnail at 3 s | `-ss 3 -i in.mp4 -frames:v 1 thumb.jpg` |
| Compress for messaging | `-c:v libx264 -crf 28 -preset slow -vf "scale=-2:720" -c:a aac -b:a 96k` |
| Text overlay | `-vf "drawtext=text='Salam':fontcolor=white:fontsize=72:x=(w-tw)/2:y=h*0.8:box=1:boxcolor=black@0.4:boxborderw=20"` |

## Subtitles from speech

If there is no `.srt`, use the Remotion captions skill (`remotion-captions`) or whisper if installed,
then burn them with the recipe above. Azerbaijani text needs a font with ə/ğ/ş glyphs (DejaVu Sans is safe).

## Finish

Report output path, duration, resolution and size (`ffprobe` + `ls -lh`). Grab one frame
(`-frames:v 1`) and look at it before saying the result is right.
