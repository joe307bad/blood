# Only results that Garden saw run turn a gate green

Today Garden believes any `output.xml`. One that was written by hand, that ran on another branch, or that ran with files nobody committed turns a gate green, and afterwards nobody can tell. On 31 December a branch's results counted for main this way.

- **The listener notes what it ran.** Beside the results, in `garden.json`: the run, its turn, the folder's commit when it began and when it ended, and which files had changes that weren't committed. Changes in `.garden/plans` don't count, because Garden writes those files itself.
- **Each result keeps why it doesn't count.** An outcome gets one more line, `doubt`, and it is empty for one that counts. A gate needs a result without a doubt. Results from before have no such line, so they stay as they are, and no ticket turns red by the update.
- **What raises a doubt:** no note from the listener; files with changes; another commit than the turn's, at the beginning or the end.
- **Without a turn** results are filed under the commit in the note, not under what is checked out when they are handed in. Without a note and without a turn they are refused, and the answer names `start_run`.
- **People and agents see it.** `add_evidence` says it when the results come in, the gate says it in place of "passed", and the test's page shows it. The result itself, its pictures and its video are kept.
- **Runs in several parts** have a note in each part. On a cloud machine the note is made there, so nothing has to be looked up here.

Tests: `left_out.robot` says for three of these steps how it was. Those follow. New ones: a run in parts with one part changed, a run on another machine's folder, files with names in other languages, and a green ticket from before the update.

What isn't covered: somebody who writes the note by hand as well. It keeps mistakes out, not a forger. A session that is older than the update hands in as it did before.
