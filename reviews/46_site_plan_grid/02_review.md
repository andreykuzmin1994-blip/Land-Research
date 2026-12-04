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

The fixes were **not sent to a second review.** They changed the code
in four places, all only with the grid on: the length limits (F1, F2),
the lengths tried after a shortening step (F5), and one more that the
re-run showed was needed:

**The land pass tries an equal-size layout for its trailer stalls.**
After F1 the Fairburn review lot (real angles) kept its 520 x 260 ft
operator building and lost all 28 trailer stalls. The search now reached
the layout without a trailer row at that length; the layout with the row
had been turned down by the pond; and the land pass, which mends such a
layout with a shaped pond, tried only layouts *larger* than the best
plan. On the grid the pass also tries a rejected layout of the best
plan's own floor area when it has more trailer stalls (the ranking's
tie-break). Effect on the 46 default records: two change, both the same
building with its stalls back (Fairburn, real angles, 0 to 28; the tight
560 x 600 ft lot, tests' angles, 0 to 8, and its drop-yard and
trailer-short conditions gone). One test site moved the same way (an
800 x 800 ft lot with a 5-per-door trailer target: 49 stalls where the
plan had none, with a shaped pond).

What the author re-checked on the final code:

| Check | Result |
|---|---|
| Prototype behaviour, 23 sites x 2 angle modes | 46 of 46 records byte-identical to the state before the change |
| Switch off, default behaviour, 23 sites x 2 angle modes against the state before the change (`0030295`) | 46 of 46 records identical |
| Every building and second building on the grid, 46 default records | all; no budget flag |
| The reviewer's 11 surviving planted faults | all 11 found by the tests as they now stand (9 at the first re-run, the other two after a test was added for each) |
| Five faults planted in the fixes themselves | 4 found (no lengths tried between; the land pass never trying an equal-size layout; the market 260 overlapping the operator's; the shortest length above the old one). **Not found:** the land pass trying *every* equal-size layout, not only those with more trailer stalls. That rule saves tries and no test holds it |
| Tests | `screener.tests.test_siteplan` + `test_siteplan_assess`: 272 OK, none skipped (about 19 minutes). The other 18 screener test modules: 792 OK. Root suite (`python -m unittest discover tests`, no root file touched): 1,889 OK |

The 23 review sites, default behaviour, before the change against the
final code:

| | Real search angles | The tests' angles |
|---|---|---|
| Total floor area | 4,296,000 to 4,465,000 SF (+3.9%) | 4,201,000 to 4,264,000 SF (+1.5%) |
| The same without the largest site | +0.4% | -0.7% |
| Sites up / down / same | 11 / 7 / 4 | 9 / 8 / 5 |
| Single sites | -12.2% to +16.5% | -12.2% to +9.0% |
| Trailer stalls, all sites | 484 to 402 | 489 to 523 |
| Sites meeting their trailer target | 15 to 11 | 15 to 15 |
| Severity-2 flags, all sites | 100 to 107 | 94 to 102 |
| Severity-1 flags, all sites | 3 to 2 | 3 to 2 |
| Feasibility lost | none | none |
| Run time, 23 sites (machine under other load) | 234 to about 280 s | 115 to about 107 s |

The 350 x 1,500 ft lot is outside those totals: no plan before, a
feasible 224 x 160 ft building (36,000 SF) now (F2). The severity-1 flag
that went is a truck route outside its paving on the 450 x 520 ft lot,
which is not feasible either way.

Sites that moved more than 5%, real angles:

| Site | Before | After | |
|---|---|---|---|
| 1,800 x 1,900 | 1,000 x 520 + 1,380 x 310 | 1,458 x 470 + 1,352 x 310 | +16.5%; loading now faces homes (condition) |
| tight 560 x 600 | 440 x 160, 7 stalls | 416 x 195, no stalls | +15.7% |
| sloping 800 x 900 | 680 x 310, 21 stalls | 756 x 310, no stalls | +10.9%; docks face the street, short throat |
| flat 600 x 700 | 480 x 260, 13 stalls | 572 x 240, no stalls | +9.6%; docks face the street, 32 ft throat |
| wetland 700 x 700 | 560 x 230 | 572 x 240 | +6.2% |
| L-shape | 680 x 230 | 702 x 195 | -12.2% |
| Atlanta 600 x 700 | 480 x 260 | 448 x 260 | -7.2% |
| flat 520 x 640 | 400 x 190 | 364 x 195 | -6.6% |
| sloping 1,000 x 600 | 640 x 270 | 624 x 260 | -6.4% |

**For the operator.** The grid makes the sizes buildable; it does not
make the plans better, and on some sites they are worse by a planner's
eye. The plainest case is the flat 600 x 700 ft lot above: 10% more
floor area for docks on the street, a short throat and no trailer
stalls. That is the ranking's rule (floor area first; those three are
conditions, not failures), which this change did not touch. If a plan
with its trailer stalls and its docks off the street should rank before
a larger one without, that is a ranking decision to make (it would also
change plans drawn before this change).

Reference sites: #21 91,000 to 92,000 SF (572 x 160 ft, 11 bays of
52 ft); #25 70,000 to 71,000 SF (364 x 195 ft, 7 bays of 52 ft). Both
feasible, both ponds draining by gravity, neither with docks on the
street.
