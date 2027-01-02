# GIFs of what matters in a test's video

An agent cuts short GIFs out of a video that a test recorded, and people see them in Results, each with a line that says what it shows.

- **Nothing new to install.** `ffmpeg` cuts the GIF. Garden needs it already to record a test's video, and a machine without it is told so.
- **Nobody has to watch the video.** The listener notes when each step of the test began and ended in it, and Garden tells the agent. A part is named by its steps or by seconds. Named by steps, it begins 0.4 seconds before the first, so people see what was there.
- **`make_gif`** is a tool of `garden mcp`. It refuses a part that is outside the video, longer than 20 seconds, or of a test without a video, and says what is allowed. It answers with the file, which is at most 5 MB, so GitHub shows it in a pull request.
- The video stays as it is, and can have several GIFs. They belong to the run that the video is from: a newer run doesn't show them as its own.
- In Results they stand below the video. Each plays by itself and has a button to pause it. With Reduce Motion on, it stands still until somebody presses Play. VoiceOver reads its line.
- The instructions to agents say when to make one: for what a ticket changed that moves, not for every test.

It needs Plasma's `Clip` (joe307bad/plasma, moving-pictures).
