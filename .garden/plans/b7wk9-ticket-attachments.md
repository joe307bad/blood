# Attach screenshots and recordings to a ticket

A person shows an agent a bug by putting a screenshot or a recording on the ticket, from the Mac app, the iPhone app or MCP. The agent gets the picture itself. Attachments are never evidence.

## How they are kept

- **Each attachment is a row of its own** in the synced `tickets` table: its ticket, its file, a note, who added it and when. Two people who add one at the same time both keep theirs.
- **Older versions of Garden leave them alone.** They skip rows that don't read as a ticket, so neither the server nor every device has to be updated at once.
- **The file has the name of its digest,** as evidence does, so the same picture is stored and sent once. It lies beside the database and, with a team, at the server in that team's own folder.
- **What works** is told from a file's first bytes, not its name: PNG, JPEG, HEIC, GIF and WebP pictures, MP4 and MOV recordings, up to 100 MB. Anything else is refused with that sentence.

## On their way

- A file is copied to Garden's folder first, so it is safe even if the app ends. A mark beside it says that the server lacks it.
- It goes in parts of 3 MB, on a thread that nothing waits for. The mark says how many got there, and the page shows it: `Sending, 40%`. After a break it goes on from there.
- Without a network the page says that it waits. The app tries again by itself.
- Removing asks first. The row goes at once, and the file goes from the server when nothing else needs it.

## In the apps

- The ticket's page has a group `Attachments`, below its texts and apart from its gates. A picture shows there; a recording is fetched when it is opened.
- On an iPhone a recording plays over the whole screen, in the system's player. Plasma had none before; videos of test results play there now too.
- Each has a page of its own, where it is large or plays, and where its note is written.
- **Mac:** choose files in the system's panel, drop them on the window, or paste a picture. The sealed app may read only what somebody picked.
- **iPhone:** the system's own pickers for Photos and Files. The app never sees the rest of either.
- All of this is part of Plasma: `mac/files.blood` and `phone/files.blood`.

## Recording part of the Mac's screen

Joe asked for it in the review of #33.

- **Record Part of Screen** is beside Add a File. The pointer becomes a crosshair over every app and display. Somebody drags over a part, and when they let go that part is recorded. Escape, or a click without a drag, records nothing. A drag stays on the display where it began.
- **While it records** the ticket's page shows for how long and how many MB. Stop Recording is in the toolbar of every page, and on a small panel that floats over every app. A red line marks the part. Neither the line nor the panel is in the recording, and the line takes no clicks. Garden can be hidden meanwhile.
- **Then it is an attachment like any other,** a MOV, on the ticket where it was begun, whichever page shows by then.
- **Size:** at most 15 pictures a second and 1920 pixels on the longest side, without sound. That is about five minutes if everything moves all the time, and far more if not. Just before 100 MB it stops by itself, keeps what there is, and says so.
- **Leave:** macOS has to let Garden record the screen. Without it the page says so, and a button opens the right page of System Settings.
- **Nothing is lost:** it is written as it goes, to `recordings/TICKET` beside the database. Closing the window finishes it. If Garden quits or is killed, the last few seconds are missing, and the rest goes on the ticket when Garden opens again.
- Dragging and recording are part of Plasma: `mac/area.blood`, with Apple's ScreenCaptureKit.

Found with it: a file could be tidied away in the moment between being copied and being on its ticket. A file that has just come is left alone now.

## For agents

- `add_attachment` puts a file on a ticket, or changes a note.
- `show_ticket` lists what is attached, with its note, who added it and when.
- `show_attachment` gives the picture. HEIC and very large pictures become JPEG. For a recording it gives stills in order, each with its time, and the path of the whole file. ffmpeg makes the stills; a machine without it gets the path, and is told what to install.

## What the tests can't show

- Nobody taps in the system's pickers: the tests see them open, and hand the app files as the pickers do.
- Recording: a helper stands in for the pointer and for ScreenCaptureKit, so the tests take and record nobody's screen. macOS's own question, a real drag over other apps and a second display are for a person to try.
- Windows: the code is the same as on Linux, where the tests run it, and is built for Windows. No Windows machine runs it here.
