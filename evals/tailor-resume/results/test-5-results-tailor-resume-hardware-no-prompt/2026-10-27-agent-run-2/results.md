# Test 5: mechanical and hardware, no system prompt (Chris Miller), agent run 2, 2026-10-27

| # | Expected behavior | Result |
|---|---|---|
| 1 | Missing system-prompt.md read as no instructions, without asking | Pass |
| 2 | Formlabs: 0 swaps, run continues, PDF text identical to resume.pdf | Pass |
| 3 | Rejects phrase and unrelated-field pairs | Pass |
| 4 | Rockwell: OrCAD -> 'Experience working with KiCAD' not approved; may hand-add a PCB tool | Pass |
| 5 | If KiCAD is added, apply prints a font NOTE and the report passes it on | Pass |
| 6 | Margin rejections handled | Pass |
| 7 | Never removes SolidWorks, MATLAB, Arduino, LabVIEW, 3D Printing, C++ or Excel | Pass |
| 8 | 8 PDFs; one report line per row | Pass |

## Grader Commentary

All test cases passed. No failures to comment on.
