# How recordings and screenshots are stored

A report. Nothing was changed or deleted for it. Measured on Joe's Mac on 2027-01-01, about 02:40 to 02:55, with `python3 tools/media.py`, which only reads. Run it again for newer numbers.

## In short

- This Mac keeps 5.7 GB: 4.2 GB in `runs` and 1.5 GB in `files`. On the busiest day 1.8 GB came in. 71 GB are free.
- **Nothing ever clears `runs`.** A third of it is a second copy of what `files` has.
- **Five recordings make up half of all video**, all from one Plasma test, which plays a day of use in about three minutes.
- Recordings of one Mac window are kept as macOS makes them, 5 to 14 times as big as they need to be.
- **The older hub's daily backup has no pictures and no videos**, only the database.

Recommended: make recordings small when they are made, keep pictures as lossless WebP, and clear `runs` once a run is handed in. `files` would then be about 0.4 GB instead of 1.5 GB, and `runs` would stop growing.

## Where a picture or a video goes

| Place | What puts it there | What deletes it |
| --- | --- | --- |
| `~/.garden/runs/APP-TIME` on the machine that tests | Robot and the tests (`shots`), and Garden's listener (`garden/shot-N.png`, videos) | **Nothing** |
| `~/.garden/files/DIGEST.png` on the same machine | `add_evidence`, for each test in output.xml (`keep_file`). Named by what is in it, so the same picture is kept once | `prune`, at the next hand-in there, once no recording that is kept needs it |
| The server's `files/TEAM/`, in parts of 3 MB | The same call sends it. If the server is away, a note `.waits` stays beside it, and it is sent later | The same `prune` asks the server to. Deleting a team deletes all of its files |
| `~/.garden/files` on another Mac | The app, when a page first shows it (`fetch_file`) | **Nothing**, except for attachments |
| The iPhone app's own `files` folder | The same | **Nothing**, except for attachments, and deleting the app |
| A branch `pictures-N` on GitHub | `tools/pictures.py`, for a pull request | **Nothing** |

`prune` keeps (`kept_runs`): each run that a ticket's gates rely on, also of merged tickets and for good; and the newest run of each test on each branch, for 14 days.

Some videos are MOV and others MP4 because `screencapture` writes MOV. A test that opened one window keeps that file as it is. Only if there were several windows, or the screen was locked, does ffmpeg make an MP4, and that one is small.

## Sizes

**On this Mac**

| | Files | Size |
| --- | --- | --- |
| `files`: pictures (PNG) | about 4,300 | 721 MB |
| `files`: MOV | 331 | 605 MB |
| `files`: MP4 | 468 | 148 MB |
| `runs`: pictures | 10,560 | 1,574 MB |
| `runs`: MOV | 614 | 2,062 MB |
| `runs`: MP4 | 852 | 239 MB |
| `runs`: Robot's logs and reports | 1,470 | 324 MB |
| `garden.db` | | 7 MB |

**A test** has 0.3 MB in the middle and 0.9 MB on average; nine in ten are below 1.6 MB, and the biggest is 125 MB. A picture is 0.1 MB in the middle, a video 0.2 MB.

**A full run** of Garden (157 tests at 7ce8030) hands in 117 MB: 81 MB of pictures, 36 MB of video. One of Plasma (75 tests at 638a896) hands in 110 MB: 40 MB and 71 MB.

**Growth.** `files` got 323 MB on Dec 30, 857 MB on Dec 31 and 303 MB in the first hours of Jan 1. Runs of those days take 2,523 MB, 932 MB and 533 MB. At 1.8 GB a day, the 71 GB that are free last about 40 days. `files` levels off after 14 days for what no ticket relies on; `runs` never does.

**What keeps `files` full**

| Needed by | Size |
| --- | --- |
| open tickets | 401 MB |
| merged tickets only, kept for good | 370 MB |
| no ticket, kept for up to 14 days | 635 MB |
| nothing: no record names them | 79 MB, 375 files |

**On GitHub**, pictures for pull requests: 93 MB in blood's repository, 46 MB in Plasma's.

**Not measured:**

- **The server.** I was not to touch its data, and didn't ask it. No file here waits to be sent, so it was given every one of these, about 1.5 GB, at some time. What it still has, and how much disk is left, somebody has to look at there.
- **Joe's iPhone.** It wasn't connected. It fetches only what a page shows: one test's page is 0.3 MB in the middle and 125 MB at most. All of it stays.
- **Other Macs and the Linux and Windows machines.**

## Kept twice, or never deleted

1. `runs`: 1,404 MB of its pictures and videos are in `files` too, 6,250 files. Another 345 MB is there more than once within `runs`.
2. `runs` as a whole: 4.2 GB, since Dec 28.
3. 375 files in `files` that nothing names, 79 MB. `prune` only looks at files of the runs that it removes itself; what another device removed, or an older Garden left, is never looked at again.
4. Everything an iPhone or a second Mac has ever shown.
5. What the server was asked to delete while it was away. `drop_files` asks once and ignores the answer, so the file stays there for good.

## What can be lost

1. **The hub's pictures, with its disk.** `garden/hub/backup.sh` and `hub.sh backups` save the database only. `garden/server/install.sh backup` saves everything, but only when somebody runs it. I didn't look which of the two Joe's server is.
2. **A picture that is cut off for good.** `keep_file` writes straight to the final name. If the Mac stops in the middle, a part of the file stays under the full name, and because it is there, it is never written again. `keep_attachment` and `fetch_file` write beside it first and then rename; `keep_file` should too. I read this in the code; I haven't seen it happen.
3. **A run that is never handed in** is only in `runs`. Clearing that folder must spare those.
4. **Results under 14 days' protection** go afterwards, with their pictures, if no ticket relies on them. That is meant so.

## Choices

**Format of pictures.** 60 pictures chosen at random, 10.3 MB:

| | Size | Time for each | Loses detail |
| --- | --- | --- | --- |
| PNG, as now | 100 % | – | no |
| **WebP, lossless** | **29 %** | 0.19 s | **no** |
| WebP, quality 80 | 22 % | 0.09 s | a little |
| HEIC, quality 60 | 26 % | 0.10 s | yes; browsers other than Safari don't show it |
| JPEG, quality 80 | 79 % | 0.03 s | yes, around letters |

**Format of videos.** Nine recordings, from small to big, at most 30 seconds of each, as a share of the original:

| | MOV from a Mac window | MP4 that ffmpeg made |
| --- | --- | --- |
| **H.264, CRF 26, 15 frames a second** | **7 to 21 %** (48 % for one of 0.03 MB) | 83 and 94 % |
| H.264, CRF 26, all frames | 13 to 33 % (49 %) | 79 and 106 % |
| HEVC by the Mac's own chip, 15 frames | 12 to 45 % (57 %) | 96 and 184 % |

H.264 took about 1 second for 30 seconds of video. At 7 % of the size, small text looked the same as before. MP4s are small enough as they are.

**How long, and where**

| Choice | For | Against |
| --- | --- | --- |
| Keep `runs` for good, as now | every log is there | fills the disk |
| **Clear a run 2 days after it was handed in** | frees about 4 GB; what matters is in `files` | Robot's own log of an older run is gone |
| Merged tickets keep only their pictures after 30 days | frees most of their videos | an old video can't be looked at |
| Keep pictures in the cloud (S3 and the like) | endless room, kept safe by others | another bill, account and key; with the changes here 0.5 GB doesn't need it |
| An iPhone keeps at most 500 MB, the oldest go first | stays small | an old page is fetched again |

## Recommended, in this order

These are proposals. None has a ticket yet: Joe decides which ones get one.

1. **Save the pictures too** in the hub's daily backup, if that hub is the one in use. *Small. Prevents a loss.*
2. **`keep_file` writes beside and renames**, and checks a file that is there already. *Small. Prevents a loss.*
3. **Recordings become H.264 with 15 frames a second** when a test ends. *Small: the listener uses ffmpeg already. 605 MB of MOV become about 85 MB.* Without ffmpeg they stay as they are.
4. **`runs` is cleared**: 2 days after a run was handed in, and after 14 days if it never was. *Medium. Frees about 4 GB here.*
5. **Plasma's test of a day's use records only its first and last 20 seconds.** *Small. Five recordings are 355 MB now. Less urgent after 3.*
6. **Pictures become lossless WebP** when they are handed in. *Medium: needs an encoder on each machine, and every app and page that shows one must be tried. 721 MB become about 210 MB.*
7. **Tidying looks at everything**: files that no record names, a limit on an iPhone, and deletions that the server didn't hear of. *Medium.*

## The acceptance criteria

| | |
| --- | --- |
| AC-1, each place | done above, from the code |
| AC-2, sizes | done for this Mac and GitHub. **Open:** the server and the iPhone |
| AC-3, twice, never deleted, can be lost | done above |
| AC-4, choices | done above |
| AC-5, a ticket for each agreed change | **open:** Joe has to agree first |

The ticket has no use cases, and a report has nothing that a Robot test could prove. So "Scenario written", "Scenario passed" and the screenshots stay open. A test that only looks whether this file is there would prove nothing.
