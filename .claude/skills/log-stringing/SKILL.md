---
name: log-stringing
description: Add a stringing job to a racket's log page (racketN.html). Use when the user reports a new string job, e.g. "#20 mains hawk power 1.25 55# crosses hawk touch 53.5# DT 37", "restrung 19", "new string jobs", or gives mains/crosses/tension/DT for one or more rackets.
---

# Log a stringing job

Each racket has a page `racketN.html` with a `<table class="stringing-log">`. Jobs are
listed **newest first**: insert the new `<tr>` as the first child of `<tbody>`.

## Row format

```html
                    <tr>
                        <td>MM/DD/YYYY <span class="note-icon" data-note="NOTE">📝</span></td>
                        <td>Head Hawk Power 1.25 @ 55#</td>
                        <td>Head Hawk Touch 1.20 @ 53.5#</td>
                        <td>37</td>
                    </tr>
```

- **Date:** `MM/DD/YYYY`. Use today's date unless the user gives one.
- **Mains / Crosses:** `<Brand> <String> <gauge> @ <tension>#`. Expand shorthand to match
  recent rows on that page (for example, "hawk power" becomes `Head Hawk Power`). Keep
  half-pound tensions as given (`53.5#`).
- **DT:** the bare number.
- **Note:** only when there is one. Omit the whole `<span class="note-icon">` otherwise.
  Write it as a full sentence and escape `"` as `&quot;`. Record mistakes and deviations
  here too: an "(oops)" next to a tension means it went in wrong, so say so in the note.

## Missing details

Never guess a gauge or tension. If one is missing, leave it out of the cell
(`Head Hawk Touch @ 53.5#`) and tell the user which field is missing so they can supply it.
Don't copy it from an earlier row, because gauges change from job to job.

## Several jobs at once

The user often reports two or more rackets in one message (`#19`, `#20`). Add one row to
each page. If a racket page doesn't exist yet, stop and ask. Creating a page is a separate
task (see README, "Adding a New Racket").

## Finish

Show the inserted rows (`git diff`) and summarize each in one line. If the user asks for a
commit, make one per racket with the message `Add stringing log entry for racket N on YYYY-MM-DD`.
