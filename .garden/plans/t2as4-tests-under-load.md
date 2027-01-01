# Three Mac tests fail when the computer is busy

- **An undo.** Plasma lets AppKit close one step before the next Undo. It waited three passes of the run loop for that, whatever happened in them. Now it waits until the step is closed. The loss itself couldn't be repeated: 240 pairs of Undo at a load of 250 to 580 were all right, in Plasma's tour and in Garden. So this closes the one way that the code left open.
- **"Copied".** It shows for a moment, and reading one picture takes longer than that on a busy Mac. The test takes pictures from before it comes, one after another, and reads them afterwards.
- **The join link.** macOS answers -600 until it has noticed that the app is open. The test asks again until the link is taken, for 15 seconds at most.
