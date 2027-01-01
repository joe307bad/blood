# Garden reads Robot files in any language

A test's steps and tags were cut in the middle of a letter when a file had Japanese, Arabic or emoji in it, and the file wasn't read.

- A line is split where Robot splits it: at a tab or at two or more spaces, also the wide space of Japanese, and never inside a letter.
- A test's name in the list begins with its first letter, however many bytes that has.

Not part of it: settings and sections in another language (`*** Testy ***`). Robot itself only takes those with a language chosen.
