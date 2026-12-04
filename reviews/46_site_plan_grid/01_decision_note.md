# 46 — Screener site planner: sized on a structural grid (Tier 1)

**Decision: committed on `claude/festive-archimedes-eyjbo6`; not merged, no
pull request.** After a merge a human runs
`python -m screener.autoresearch.evaluate --decide --new-baseline` on the
merge commit. The score should not change: the evaluator imports none of
the planner's modules.

Asked by the operator on 2026-12-04 ("go on"): the fifth of the five
priorities of "plan like a site planner, an architect, an engineer"
(`reviews/41`): "Size like an architect. Lengths and depths on a
structural grid (for example 50 ft bays with a 60 ft speed bay at the
docks) rather than 20 ft steps. Office facing the street at the car
entry, and screening (berm or wall) along home edges."

**Built: the structural grid. Not built: the office facing the street and
the screening along home edges** (see "Not in this change").

## Tier

Tier 1 (one independent reviewer), as `reviews/38` to `44`: a
screener-side change to the planner's default behaviour. No evaluator,
metric, credential or new external service; no new request.
`--prototype-behaviour` records are byte-identical (below).

## What was looked up first

A web search on 2026-12-04 of about a dozen speculative industrial
buildings with published dimensions (leasing flyers and plans), most in
Georgia, and trade articles on dock spacing. Several of the buildings
were seen only as search-result text, not as an opened page. Not a
survey.

| Question | Found |
|---|---|
| Bay along the dock wall | 52, 54 or 56 ft, tending wider with clear height (54 ft exceptions at 40 ft clear). No building that could be checked had 50 ft there; one listing does not reconcile |
| Bay across the building | 40 to 55 ft, most often 50 ft |
| Speed bay at the dock wall | 60 ft; 62 and 70 ft on two very large cross-docks |
| Are real buildings whole bays? | The five plans opened are exact multiples of the bay; two more, from search text only, are each 6 ft short |
| Depths | 220, 240, 260, 280, 300 ft single-sided; 480, 590, 600, 620 ft cross-dock (240 and 280 from search text only) |
| Doors | four positions to a bay, from one article; the one building counted had 3.3 to 3.4 doors installed per bay |

Limits of that basis, said plainly: the operator's example (50 ft bays
along the wall) is not what the sample shows, so the planner uses 52, 54
and 56 ft along the wall and 50 ft where it can across. Of the planner's
own depths, 260 and 600 ft are depths of buildings whose pages were
opened; 240 and 280 ft are from search-result text; 160 ft is from
search-result text of one small building whose location is unconfirmed;
195, 310 and 470 ft are arithmetic (a speed bay plus whole bays, next to
the market depths 190, 310 and 470 the planner used before). Depths that
were found and are not on the list: 220 and 300 ft rear-load, 480 and
620 ft cross-dock (operator decision 11c in `SITE_PLANNING.md`).

## What changed (default behaviour only)

- **Lengths** are whole bays of 52, 54 or 56 ft along the dock wall
  (`BAYS_ALONG_FT`) in place of 20 ft steps. The step between two
  lengths tried is about 18 ft on average. The longest of each depth is
  the longest whole-bay length inside the old limit (up to 2.5% less);
  the shortest is the whole-bay length at or just under the old
  shortest (after the review: F2). The table is in `SITE_PLANNING.md`.
- **Depths** are a 60 ft speed bay at each dock wall plus whole equal
  bays (`GRID_REAR_DEPTHS` 160, 195, 240, 260, 280, 310;
  `GRID_CROSS_DEPTHS` 470, 600). Against the list before: 190 becomes
  195, 230 becomes 240, 270 becomes 280, and a market 260 is added for
  lengths above the operator prototype's (648 ft and up; after the
  review: F1).
- **Doors** stand four to a bay, between the columns (13, 13.5 or 14 ft
  centres in place of 12 ft), none within 60 ft of a wall end as before.
- **Operator prototypes** (`sitefit.PROTOTYPES`, not edited) keep their
  depths (260 and 520 ft, both on the grid) and take whole bays inside
  their own length range: 416 to 624 ft of 400 to 640, and 616 to 988 ft
  of 600 to 1,000.
- **The record and the sheet.** `building.grid` and
  `second_building.grid` (bay sizes and counts, speed bay, door
  centres); `operator_decisions.structural_grid`; the sheet draws the
  column lines and has a "Column grid" row and a legend entry. The
  viewer's page does not show the grid (its record whitelist is
  unchanged).
- **A switch.** `STRUCTURAL_GRID = False` sizes as before this change.
  The 20 tests that failed with the grid all pass with it off.
- **Two changes to the search that came with the review's fixes**, both
  only with the grid on: a shortened layout tries the whole-bay lengths
  its last step passed over (F5), and the land pass also tries a
  rejected layout of the best plan's own floor area when it has more
  trailer stalls (`02_review.md`, "After the fixes").
- Docs: `screener/README.md`, `screener/SITE_PLANNING.md` (a section on
  the grid, operator decision 11).

## Existing assertions changed

Every one pinned an exact plan (a length, a floor area, a layout name).
Updated to the plan on the grid where the test's point still holds:

| Test (`test_siteplan` unless said) | Change |
|---|---|
| `Plans.test_trailer_ratio_is_consistent` | site 1000 x 1000 to 1000 x 1100 ft (the square site's best plan on the grid has no drop yard to test) |
| `PondRoom.test_a_slow_site_plans_as_before`, `test_a_cut_pass_is_not_a_flag` | 68,000 to 66,000 SF |
| `Drainage.test_the_pond_goes_where_the_water_leaves` | 70,000 to 71,000 SF, 195 ft deep, cars at the office end; the layout is now the search's own, not the pond-first pass's (`pond_room.drawn` true to false) |
| `Drainage.test_the_pass_sites_no_pond_above_the_pad` | 67,200 to 66,560 SF |
| `Drainage.test_the_pond_does_not_take_the_second_buildings_ground`, `Grading.test_a_turn_never_costs_the_second_building`, `Trucks.test_a_second_building_has_its_own_way_in` | 543,000 to 531,000 SF |
| `Drainage.test_docks_face_the_street_only_where_they_did` | 170,000 to 175,000 and 156,000 to 137,000 SF |
| `Land.test_a_larger_layout_with_a_pond_shaped_to_the_site` | the plan before the pass is 135,000 SF with no trailer row (114,000 before); the pass's plan is the same floor area with the row and its 28 stalls. The old figures are asserted with the switch off |
| `Land.test_a_second_building_behind_the_first` | 450,000 to 444,000 and 115,000 to 109,000 SF |
| `Land.test_a_shaped_pond_stays_on_the_layouts_side_of_water` | 114,000 to 137,000 SF; the pond still on the layout's side of the band |
| `Land.test_the_pass_takes_a_larger_layout_not_a_worse_plan`, closing loop | "no `LAND_NOT_FOR` condition" became "no new one against the plan before the pass", which is the code's rule: on the grid the 600 x 700 ft lot's plan already has a short throat before the pass. Both sites must now be plans of the pass |
| `DetentionAndSoils.test_reported_storage_is_what_the_ponds_hold` | the site's plan is now the land pass's layout with a trailer row and a shaped pond (49 stalls where it had none); a shaped pond is checked by what it holds, a rectangle by its dimensions as before |
| `test_siteplan_assess`: `test_pond_limited_layout_is_reported_not_counted`, `test_reference_site_reports_the_other_layouts` | the reference site's plan on the grid (92,000 SF; 98,000 without a pond) and its flags |

Run with the switch off, because the situation the test builds no
longer arises with the grid's sizes on its site (the code path is
unchanged and still covered this way):

- `PondRoom.test_the_pond_goes_first_and_the_building_round_it`
- `PondRoom.test_no_stalls_traded_for_nothing`
- `Grading.test_docks_turn_downhill_where_the_site_allows`
- `Land.test_the_pass_takes_a_larger_layout_not_a_worse_plan` (its
  560 x 600 ft part only; its closing loop runs on the grid: F6)
- `Land.test_a_plan_of_the_pass_whose_docks_were_then_turned_is_still_the_passes`
  (found by the review, F3: on the grid it had skipped itself; its skip
  is now a failure)
- `Drainage.test_a_draining_layout_ranks_before_a_larger_one_that_does_not`
  (after the review's fixes the search reaches a draining layout larger
  than the one that does not drain, so there is no such choice on this
  site; the grid plan is asserted beside it)

That is a loss of coverage of those six situations on grid sizes.

## Not in this change

- **The office facing the street at the car entry.** The office stays
  where the layout's cross-section puts it.
- **Screening along home edges** (a berm or a wall): nothing is drawn or
  costed.
- End bays are not shortened (some buildings have a shorter end bay).
- Clear height does not choose the bay: the widest bay that divides the
  length is recorded from 200,000 SF, the narrowest below.
- A 62 to 70 ft speed bay for the largest cross-docks was not tried.
- The viewer's page and the pipeline row do not show the grid.

## What was verified

In `02_review.md`: the review, what was done about it, and the figures
on the final code.
