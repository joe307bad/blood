# Saving works while many sessions are open and tests run

On 1 January 2027 from about 22:08 nobody could save in Garden for minutes at a time: `Error.Busy`. SQLite lets nobody write while anybody reads, and has no queue. Each open session's helper read the whole board every second, and kept the database open while it ran git. With six of them and a run's progress, there was never a moment in which a save could begin.

It happened again at 23:15, for 13 minutes: 200 looks at the file found no free moment. A save that was refused tried again about 20 times a second, and each try reads the file, so a few waiting saves kept each other out. It went on once some of them were ended.

- **A save gets its turn.** Whoever writes holds a lock beside the database, `.garden.db.turn.lock`, until they are done. Only the one with the turn tries; the others wait for the turn without reading. Whoever comes to read stops at it first, two seconds at most. Reads that go on already finish.
- **The line is fair.** Who has waited longest looks most often whether it is free. Blood's own wait for a lock looks less and less often, so on a busy computer one of ten was overtaken again and again: half the saves took 0.7 seconds, and one 3.2. People's saves in the apps stand in the same line.
- **A save does only what it needs.** It no longer reads all tests and recordings first, and a session asks git once where its checkout is. The sign-in check only reads one line.
- **Who reads in order to save doesn't stand aside.** Only the tools that show something, the watcher and the apps' pages do. A save reads several times, and was overtaken each time, by up to 1.2 seconds.
- **A save of several things is one transaction:** all of it is kept, or nothing. Each thing by itself took as long as all of them.
- **A session that starts holds nobody up.** It notes which results the tickets need. Each one read everything while it held the line, up to 4 seconds. Now it works that out first, and in line only checks that nothing has changed since.
- **Opening the data is one question.** It ran 20 statements to set up what was set up long ago, for each save several times.
- **One watcher.** The helpers of all sessions say that they are there, in `garden.db.sessions`. The one that has `.garden.db.watcher.lock` watches the plans' files of all, says that their agents still work, and notices a sign-in. When it ends, however that is, another has the lock a second later.
- **It reads only after a change.** It looks at the times and sizes of the database's file, the plans' files and git's index. When one is another, it reads, closes the database, and only then asks git. After a read it waits four times as long as that took, two seconds at most, because most of a long read is standing in line.
- **A save writes only what it changed.** It used to compare every ticket, application and test with the text in the file, and wrote each that was another. Two versions of Garden write the same ticket a little differently, so each save wrote everything anew, and the other version's next save did it again. With two sessions of each, 12 saves took 34 seconds; now 1.4. It also no longer puts back an old copy of a ticket that somebody else changed meanwhile.
- **A save that can't be done** after 20 seconds says NOT SAVED and what to do. What an agent gave is kept in `garden.db.unsaved`. A run's results stay in their own files, so the tests needn't run again. What a person wrote in the app stays in its editor, as before.
- **An older Garden** knows none of these locks. It reads and writes as before, with its own helper, and is waited for.

What isn't covered: with many sessions of an older Garden a save can still wait long, until they are closed. An older Garden beside another older one still writes everything anew. The full test run beside ten sessions is measured by hand, with the numbers in the pull request.
