# The line around an active dot is a circle, and the dot in the header opens what is running

## The line

- Always a circle that turns, whichever machine runs the tests. Words say which kind of machine: VoiceOver at the dot, and the ticket's page.
- 2.5 points wide, in its dot's colour, from Plasma's `pointer-rows`.
- The dots keep their own forms: round, square, and half of each.

## The dot in the header

It opens, of the run that began last:

- **The Results of the use case** whose test is running. Also from another part of that use case, such as its Details.
- **The run's own page** when the running test has no use case in Garden yet, before the first test, and between two. It shows the test that runs now, or the one that ended last, with its steps and pictures, and who runs it where. Its address is `queues/` and the turn's id.

Where it already leads, it does nothing. Other runs that go on are listed under Also Running, on both pages. A use case's Results also lead to the whole run, as one agent may run several tests side by side.

A test whose run went silent isn't said to run: it says where it stopped.

With nothing running it leads to what was tested last, as before.

## Not in here

A page that is open doesn't move on by itself when the run goes on to the next test: the dot leads there.
