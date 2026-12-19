---
name: summarize-cs-128-lessons
description: Summarizes a CS 128 lesson page saved from cs128.org (.html) into a numbered Obsidian Markdown note, "N. Lesson Name.md", at in-depth (1/3), standard (1/4), or lightweight (1/6) of the lesson's text length, with code snippets and the lesson's diagrams, then lists the in-lesson activities to finish on the site. Use when the user uploads a CS 128 lesson .html or asks to summarize a CS 128 lesson.
---

# Summarizing CS 128 lessons

A standard CS 128 lesson at UIUC takes 1.5-2 hours to read. This skill enables an agent to generate a summary of that lesson while keeping the core outline, content, programming snippets and diagrams. Upload the lesson as a `.html` file and the agent will produce a markdown file as a summary of the lesson. Open the `.md` file on an application like Obsidian to read through it.Choose whether the agent generates an in-depth summary, standard or lightweight summary of the lesson. 

## Workflow

Copy this checklist and track progress:

```
Lesson Summary Progress:
- [ ] Step 1: Settle depth and date
- [ ] Step 2: Extract the lesson
- [ ] Step 3: Settle the lesson number
- [ ] Step 4: Draft the summary
- [ ] Step 5: Check the draft against the Summary checklist
- [ ] Step 6: Build, and fix until it passes
- [ ] Step 7: Deliver the note and the report
- [ ] Step 8: Record the lesson number
```

**Step 1: Settle depth and date.**

- **Depth** sets the length in prose characters, code excluded, relative to the lesson's prose: in-depth 1/3, standard 1/4, lightweight 1/6. If the user names none, use in-depth and say so when delivering.
- **Date**: today in the user's time zone, written M/D/YYYY with no leading zeros (`10/9/2026`).

**Step 2: Extract the lesson.** Run (requires `pip install beautifulsoup4`):

```bash
python scripts/extract_lesson.py "Pointers.html" --out cs128_work/pointers
```

It reads from the first section after Learning Objectives through Summary and ignores Programming Activity and Additional Practice. Read all of `cs128_work/pointers/lesson_source.md`. It holds every section in order with prose, code, and tables, plus:

- `<!-- section text: ... summary budget: ... -->`: the section's prose length and its share of the target at each depth.
- `[FIGURE n · captured]`: a diagram copied from the page, with a description of what it shows.
- `[FIGURE n · NOT captured]`: a diagram that could not be copied, with the reason.
- `[ACTIVITY n · kind]` and `[RUNNABLE n · title]`: interactive parts of the page. Their code is lesson code you may reuse; the activities themselves stay out of the note. Activities marked `interactive diagram` draw memory step by step and can't be copied; the build reports them.
- `## Summary checklist`: the lesson's Summary section, one claim per line.

If it prints "No lesson sections found", the file is not a saved cs128.org lesson. Ask the user to open the lesson and save it with Save Page As (Webpage, Complete).

**Step 3: Settle the lesson number**, the `29` in `29. Built-in Arrays.md`. Use the first of these that applies, and never guess:

1. A number the user gives.
2. The lesson log, the memory file `cs-128-lesson-summaries.md` (use `memory:memory_list` to find every copy, including one inside a Project): reuse the logged number if this lesson's title is already there, else take the highest logged number plus one.
3. Files named like `28. Pointers.md` in the folder where the user keeps these notes: the highest number plus one.
4. Ask the user. If the user does not want a lesson number, skip this step.

**Step 4: Draft the summary** in `cs128_work/pointers/draft.md`, following [Writing the summary](#writing-the-summary). Write only the sections; the build adds the properties (Date, Class, Professor, Subject) and the `# Title` line.

**Step 5: Check the draft against the Summary checklist.** Take the checklist claims one at a time and find the bullet that covers each. Add every uncovered claim to the section that teaches it; a claim about the page's activities needs no bullet. The Summary never becomes a section of the note.

**Step 6: Build, and fix until it passes.**

```bash
python scripts/build_summary.py cs128_work/pointers/draft.md --work cs128_work/pointers --depth in-depth --number 28 --date 10/9/2026 --out <download folder>
```

It checks section names and order, heading levels, figure placeholders, code (fences, and lines copied from the lesson), and length (target ±20%). `ERROR` lines mean nothing was written: fix each one in the draft and run it again. Act on `WARNING` lines too: place every unplaced figure, restore any section flagged as a stub, recopy any code line the build can't find in the lesson, and reword lines that point at the lesson page. When the length is off, the build prints each section's characters against its budget: cut from the highest ratios, add to the lowest, and aim for the target rather than the edge of the band. When adding, restore points the draft dropped instead of padding. `WROTE <path>` means the note is finished.

**Step 7: Deliver the note and the report.** Give the user the `.md` file to download: attach it in chat, or in a terminal save it in the current folder (or the one the user names) and print its path. Then reply with the report printed at the end of the build output (also saved as `cs128_work/pointers/report.md`), as is: the activities and runnable programs inside the lesson's sections that the user should complete on the lesson page, and the diagrams that are in the note, couldn't be copied, or are interactive. Add the depth used if the user didn't choose it.

**Step 8: Record the lesson number.** If memory tools are available, append this lesson's number and title, such as `29. Built-in Arrays`, to the memory file `areas/cs-128-lesson-summaries.md`, creating it if missing. Follow the memory system's own rules for where the file goes and how its lines are written.

## Writing the summary

These rules come from the user's reference notes. For a complete in-depth note in the expected style, see [reference/example_pointers.md](reference/example_pointers.md), the draft for the Pointers lesson.

**Structure**

- One `## ` heading per lesson section, using the section's exact name from `lesson_source.md`, in lesson order. Include every section; never merge or skip one.
- No other `#` or `##` headings, no text before the first section, and no Summary section.
- Under each heading, write bullets: `- ` for each point and a sub-bullet indented 4 spaces for its examples, specifics, and consequences. One idea per bullet, one or two sentences. The build converts the indentation to tabs, as in the user's notes.

**Content**

- Compress by choosing the lesson's own statements and trimming them. Keep definitions, rules, what code does, prints, or fails with, and why. Drop transitions, restatements, motivation, "predict" and "step through" instructions, and references to anything not in the note: an activity, a runnable, a figure that wasn't captured, another lesson.
- Bold each term the lesson bolds, where it is defined: `**dereference operator**`.
- Put code in backticks the way the lesson does: identifiers, types, keywords, operators, values written in code, flags, and file names.
- Keep exact facts: numbers, sizes, compiler names, flags such as `-Werror`, and the diagnostics the lesson quotes.
- Copy operators exactly. `&score` and `*score_ptr` mean different things, and one misplaced symbol inverts a point.
- Add nothing the lesson doesn't say. Never answer an activity or work out a program's output yourself: the user does those activities on the page. Record only the outputs and errors the lesson states, as bullets or as `// Prints` comment lines at the end of the code block.
- Reproduce the lesson's tables as Markdown tables. Keep every row; at lighter depths, shorten cell text.

**Code**

- Take snippets from `lesson_source.md`: code blocks, activity programs, and runnable files, in ```` ```cpp ```` fences. You may excerpt contiguous lines and remove their common indentation; never edit, join, or reorder lines.
- Use the shortest snippet that shows the point, and a whole program only when the point depends on it (its output, a compile error). Leave out compile commands and `File:` lines; when the file matters, name it in the bullet before the snippet.
- Every section that teaches through code gets at least one snippet, unless the program already appears in an earlier section; then refer to it there.
- Follow each snippet with one to three bullets on what it shows. Cited line numbers count lines of the snippet as it appears in the note.

**Diagrams**

- Put `{{FIGURE n}}` on its own line right after the bullet the diagram illustrates, once for every captured figure. The build swaps in the image; never write image Markdown yourself.

**Length**

- Each section's budget is in its `summary budget` comment, and the budgets add up to the target. Before writing a section, turn its budget into a bullet count: a bullet averages about 140 prose characters, so a 700-character budget is about five bullets.
- A short section dense with definitions may run up to about twice its budget, but only if long sections with worked explanations come in under theirs: the total must still land near the target. No section falls below half its budget: the build flags it as a stub.

**Example.** Lesson text in `lesson_source.md`:

```markdown
The literal `nullptr` represents the **null pointer**, the pointer value that points to no object. It can initialize, or be assigned to, a pointer of any base type, and a pointer that holds it has a well-defined value.

In the program below, `score_ptr` is declared without an initializer, and the next statement dereferences it. Predict the result of compiling the program with the command shown and running it.

> **[ACTIVITY 6 · Output prediction]**
(program, then the clang++ command)

A pointer declared without an initializer, such as `int* score_ptr;` inside a function, has an indeterminate value. Using that value in any way, including dereferencing it, has undefined behavior. The declaration itself is legal C++, and Clang compiles the program above without a warning when no warning flags are given. With warnings enabled, Clang reports `variable 'score_ptr' is uninitialized when used here`, and the course's compilation flags turn that warning into an error, so no program is produced. Clang also suggests a remedy: initialize the variable with `= nullptr`.
```

Summary:

````markdown
- The literal `nullptr` represents the **null pointer**, the pointer value that points to no object. It can initialize, or be assigned to, a pointer of any base type

```cpp
#include <iostream>

int main() {
  int* score_ptr;
  std::cout << *score_ptr << std::endl;
  return 0;
}
```

- A pointer declared without an initializer, such as `int* score_ptr;`, has an indeterminate value, and using it in any way, including dereferencing it, has undefined behavior
    - Clang reports `variable 'score_ptr' is uninitialized when used here`, the course's flags make that warning an error, and Clang suggests initializing the variable with `= nullptr`
````
