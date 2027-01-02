# Saving works while many sessions are open and tests run

On 1 January 2027 from about 22:08 nobody could save in Garden for minutes at a time: `Error.Busy`. SQLite lets nobody write while anybody reads, and has no queue. Each open session's helper read the whole board every second, and kept the database open while it ran git. With six of them and a run's progress, there was never a moment in which a save could begin.

It happened again at 23:15, for 13 minutes: 200 looks at the file found no free moment. A save that was refused tried again about 20 times a second, and each try reads the file, so a few waiting saves kept each other out. It went on once some of them were ended.

- **A save gets its turn.** Whoever writes holds a lock beside the database, `.garden.db.turn.lock`, until they are done. Only the one with the turn tries; the others wait for the turn without reading. Whoever comes to read stops at it first, two seconds at most. Reads that go on already finish.
- **One watcher.** The helpers of all sessions say that they are there, in `garden.db.sessions`. The one that has `.garden.db.watcher.lock` watches the plans' files of all, says that their agents still work, and notices a sign-in. When it ends, however that is, another has the lock a second later.
- **It reads only after a change.** It looks at the times and sizes of the database's file, the plans' files and git's index. When one is another, it reads, closes the database, and only then asks git. After a read it waits four times as long as that took.
- **A save that can't be done** after 20 seconds says NOT SAVED and what to do. What an agent gave is kept in `garden.db.unsaved`. A run's results stay in their own files, so the tests needn't run again. What a person wrote in the app stays in its editor, as before.
- **An older Garden** knows none of these locks. It reads and writes as before, with its own helper, and is waited for.

What isn't covered: with many sessions of an older Garden a save can still wait long, until they are closed. The full test run beside ten sessions is measured by hand, with the numbers in the pull request.
