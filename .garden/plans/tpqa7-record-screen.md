# Record part of the Mac's screen onto a ticket

Joe asked for it in the review of #33: a person shows a bug by recording just the part of the screen where it happens. It builds on `b7wk9-ticket-attachments`, and is a pull request of its own on top of #33.

- **Record Part of Screen** is beside Add a File. The pointer becomes a crosshair over every app and display. Somebody drags over a part, and when they let go that part is recorded. Escape, or a click without a drag, records nothing. A drag stays on the display where it began.
- **While it records** the ticket's page shows for how long and how many MB. Stop Recording is in the toolbar of every page, and on a small panel that floats over every app. A red line marks the part. Neither the line nor the panel is in the recording, and the line takes no clicks. Garden can be hidden meanwhile.
- **Then it is an attachment like any other,** a MOV, on the ticket where it was begun, whichever page shows by then.
- **Size:** at most 15 pictures a second and 1920 pixels on the longest side, without sound. That is about five minutes if everything moves all the time, and far more if not. Just before 100 MB it stops by itself, keeps what there is, and says so.
- **Leave:** macOS has to let Garden record the screen. Without it the page says so, and a button opens the right page of System Settings.
- **Nothing is lost:** it is written as it goes, to `recordings/TICKET` beside the database. Closing the window finishes it. If Garden quits or is killed, the last few seconds are missing, and the rest goes on the ticket when Garden opens again.
- **It counts as not sent** while it is on its way to its ticket, also while it is still recorded. Changing the server, signing out and showing another team name it first, as they do an attachment that only this Mac has.
- Dragging and recording are part of Plasma: `mac/area.blood`, with Apple's ScreenCaptureKit.

Found with it: a file could be tidied away in the moment between being copied and being on its ticket. A file that has just come is left alone now.

## What the tests can't show

A helper stands in for the pointer and for ScreenCaptureKit, so the tests take and record nobody's screen. macOS's own question, a real drag over other apps and a second display are for a person to try.
