# 46 — Review of the structural grid, and what was done

> Tier 1. One independent reviewer in a fresh context that did not write
> the code. It was given the code (`git diff 0030295 228b733 --
> screener/`) and the requirements (`CLAUDE.md`, `screener/README.md`,
> `screener/SITE_PLANNING.md`, the research hand-back), not the author's
> conclusions. It edited nothing in the repository and ran on copies. No
> network. Model names are omitted, as in the earlier folders.

## The review of `228b733`

**Blocking: none.** The three promises held on every run it made:

- **Prototype behaviour unchanged.** 23 of 23 review sites byte-identical
  in both angle modes (46 records); sheets identical on 10 sites.
- **The switch.** With `STRUCTURAL_GRID = False`, 46 of 46 default
  records identical to the state before the change, and the test files
  from before the change (259 tests) pass against the new code.
- **Every building on the grid.** 93 records (the 23 sites and 22 of its
  own in both angle modes, and three dock-turn sites: rotated, triangle,
  trapezoid, tiny, very large, assembled, four jurisdictions, two
  frontages), 87 with a building and 10 with a second one, checked by a
  geometric checker of its own that finds the dock walls from the
  courts, not from the planner's corner order: lengths, depths, the
  recorded grid, every door at a quarter-bay centre and none on a column
  line or within 60 ft of an end, the column lines at the right
  distances from each dock wall. No problem found. The checker fails on
  a copy with four faults planted.

27 planted faults against the new tests: 16 found, 11 not.

## Findings and what was done

| # | Finding | Severity | Done |
|---|---|---|---|
| F1 | A building that is exactly an operator prototype was reported as a market building. The market 260 ft depth added by this change overlapped the operator's 260 ft prototype and came first: the Fairburn review site's 520 x 260 ft plan read "rear-load 260 deep", not an operator prototype, and the same building was listed twice | should fix | A market building of the operator prototype's depth starts above the prototype's longest (648 ft and up). Inside the operator's range the building is the operator's. Tested: no market and operator variant of one depth share a length. |
| F2 | Small parcels that read feasible now read not feasible, unsaid. The shortest building was 240 x 160 ft; on the grid it was 260 x 160. Five of five lots of about 375 x 560 ft went from feasible to `POND_DOES_NOT_FIT` | should fix | The shortest length of each depth is the whole-bay length at or just under the old shortest (224 ft at 160 deep), so no depth's smallest building grew. **The other side of that:** a parcel too small for 240 x 160 may now show a plan (the 350 x 1,500 ft review lot: no plan before, a feasible 36,000 SF one now). Operator decision 11(d). The table of every depth's range is in `SITE_PLANNING.md`. **Not re-run:** the reviewer's five lots. |
| F3 | `Land.test_a_plan_of_the_pass_whose_docks_were_then_turned_is_still_the_passes` skipped itself on the grid, unseen and unlisted | should fix | It runs with the switch off (the fifth such test, listed in `01_decision_note.md`), and its skip is now a failure. No site was found that turns a plan of the land pass on grid sizes. |
| F4 | "What it did to the plans" gave floor area only and read better than the runs: the gain is one site, trailer stalls fall with the real angles, severity-2 flags rise | should fix | The section is a table with those figures (below, on the final code). |
| F5 | The shortening step subtracts 40 ft and drops to the next whole bay: steps of 40 to 68 ft, passing lengths skipped (336 ft drawn where 364 passes). The reviewer's own trial of stepping one bay at a time did not raise the total and cost two sites 13% and 33% | should fix (decide) | Once a shortened length passes, the one to three whole-bay lengths its last step passed over are tried, longest first (at most three; not after a jump to a coverage cap). This only adds tries after a pass, so it does not use up the search's ten tries a layout. On the 23 sites it changed two plans, both up (364 for 336 ft; 448 for 416 ft), none down. Tested on the 520 x 640 ft site with the sequence of lengths tried. **Not changed:** the 40 ft step itself; a 260 ft building is not shortened further (as before the grid). |
| F6 | `Land.test_the_pass_takes_a_larger_layout_not_a_worse_plan` set the switch off for its whole body, so its closing loop no longer ran on the shipped sizes | should fix | The switch is off only round its 560 x 600 ft part. |
| F7 | 11 of 27 planted faults survived: no cross-dock, no mirrored layout and no second building was ever checked | should fix | Three tests added: any building turned any way (rear-load and cross-dock, both mirrors, two angles, measured from the walls and courts as drawn); a planned cross-dock with a second building (its own grid, the "Column grid 2" row, both sets of lines); door positions with the switch off and in prototype behaviour. Re-run of the 11 on the new tests: 9 found. The last two then got a test each (the sheet draws only a grid the record carries; the switch restores the old depths: a pinned 400 x 190 ft plan). **Those two were not re-run as planted faults.** |
| F8 | Doc figures: the 28 ft step claim missed a 32 ft step; the largest sizes fell up to 2.5%, unsaid; the operator's shortest lengths (416, 616) unsaid; the prototype floor-area ranges in decision 4 | nit | Corrected; the range of every depth is tabled. |
| F9 | Claims about the sources stronger than the research hand-back: "always" along the dock wall, "56 at 40 ft", 240 and 280 as depths "read" (search text only, each 6 ft short), "a few" large cross-docks (two), "about a dozen Georgia buildings read", four doors to a bay (one article; 3.3 to 3.4 installed) | nit | The section says for each point how it was seen and what speaks against it; the code comment the same. |
| F10 | The depth list keeps three depths with no building found (195, 310, 470) and leaves out four that were found (220, 300; 480, 620) | note | Operator decision 11(c). Not changed. |
| F11 | The viewer drops `building.grid` (its whitelist) and the pipeline row has no grid column: the grid shows only on the sheet and in the record | note | **Not done.** Said in `01_decision_note.md`. |
| F12 | The cross-dock branches of one test never ran | note | Covered by F7's tests; the door check is now per dock wall. |
| F13 | The draft decision note named the wrong record key, overstated which depths are confirmed and did not list F3 | note | Corrected. |

The reviewer also noted that on one test site (700 x 700 ft with a
wetland on one side, ground falling west) the dock turn is now refused,
with 12,000 CY of earthwork forgone, said only in a test comment. That
stands; it is one of the five switched-off scenarios.

## After the fixes

The fixes were **not sent to a second review**. They are: two changes to
the length limits (F1, F2), one addition to the shortening loop (F5),
tests and documents. What was re-checked by the author on the final
code:

RESULTS_PLACEHOLDER
