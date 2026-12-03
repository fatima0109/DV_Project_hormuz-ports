# Task card template (copy for any new task)

```
TASK ID:        <phase>-<lane>-<n>          e.g. P1-C-2
TITLE:          <verb + object>             e.g. Extract incident tables from JMIC PDFs
OWNER (human):  S1 / S2 / S3                REVIEWER: <name>
AGENT MODEL:    Sonnet (default) / Opus (merge)
DEPENDS ON:     <task IDs / checkpoint IDs that must be approved first>
READ FIRST:     docs/04_agent_protocol.md, <other docs>

INPUTS:         <exact paths>
OUTPUTS:        <exact paths, file formats, columns>
WRITE ONLY TO:  <folders this lane owns>

STEPS:
  1. …
  2. …
  (each step small; each has a visible result)

STOP POINTS:    after step <k> → CP <id> HTML → wait
CHECKS:         <integrity checks to run and show>
ACCEPTANCE:     <how the reviewer knows it's done>
NOT ALLOWED:    <decisions this task must not make>
TIME BOX:       <hours>. If exceeded, stop and report.
```
