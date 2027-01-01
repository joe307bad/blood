# Use cases keep their results when an agent works in another project's folder

An application that names no project repository took whichever checkout the agent worked in. Its tests were then read from there, and its own were gone: its use cases said "No test yet".

- The repository an application was synced from counts as its project, if it names none. A checkout is one of it if any of its remotes is that repository, so a fork's checkout fits.
- `start_run`, `add_evidence` and whatever else reads the tests' files refuse another project's checkout. They name the repository to work in and the variable that sets the folder.
- `check_gates` reads no tests there, and doesn't look for the branch there either. It works the gates out from the pull request's newest commit, and says what it didn't read and why.
- Tests that were taken from a wrong folder before go once the application's own folder is read again: its files are then all there is.

An application that was neither synced nor told its repository works as before, as there is nothing to compare with.
