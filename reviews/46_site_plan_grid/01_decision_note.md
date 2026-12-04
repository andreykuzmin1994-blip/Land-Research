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
buildings in Georgia with published dimensions (leasing flyers and
plans), and one trade article on dock spacing. Not a survey.

| Question | Found |
|---|---|
| Bay along the dock wall | 52, 54 or 56 ft, wider with clear height; never 50 ft in this sample |
| Bay across the building | 40 to 55 ft, most often 50 ft |
| Speed bay at the dock wall | 60 ft; 62 to 70 ft on the largest cross-docks |
| Are real buildings whole bays? | The five plans with dimensions are exact multiples of the bay |
| Depths | 220, 240, 260, 280, 300 ft single-sided; 480, 590, 600, 620 ft cross-dock |
| Doors | four positions to a bay, from the one article |

Limits of that basis, said plainly: the operator's example (50 ft bays
along the wall) is not what the sample shows, so the planner uses 52, 54
and 56 ft along the wall and 50 ft where it can across. Of the planner's
own depths only 260 ft (and 620 ft, which it does not use) is confirmed
by a building in the sample; 160 ft is from a search snippet only; 195,
310 and 470 ft are arithmetic (a speed bay plus whole bays next to the
market depths 190, 310 and 470 the planner used before).

## What changed (default behaviour only)

- **Lengths** are whole bays of 52, 54 or 56 ft along the dock wall
  (`BAYS_ALONG_FT`), inside the same limits as before, in place of 20 ft
  steps. The step between two lengths tried is about 18 ft on average.
- **Depths** are a 60 ft speed bay at each dock wall plus whole equal
  bays (`GRID_REAR_DEPTHS` 160, 195, 240, 260, 280, 310;
  `GRID_CROSS_DEPTHS` 470, 600). Against the list before: 190 becomes
  195, 230 becomes 240, 270 becomes 260 and 280.
- **Doors** stand four to a bay, between the columns (13, 13.5 or 14 ft
  centres in place of 12 ft), none within 60 ft of a wall end as before.
- **Operator prototypes** (`sitefit.PROTOTYPES`, not edited) keep their
  depths (260 and 520 ft, both on the grid) and take whole bays inside
  their own length range: 416 to 624 ft of 400 to 640, and 616 to 988 ft
  of 600 to 1,000.
- **The record and the sheet.** `building.grid` and
  `second_building.grid` (bay sizes and counts, speed bay, door
  centres); `inputs.decisions.structural_grid`; the sheet draws the
  column lines and has a "Column grid" row and a legend entry.
- **A switch.** `STRUCTURAL_GRID = False` sizes as before this change.
  The 20 tests that failed with the grid all pass with it off.
- Docs: `screener/README.md`, `screener/SITE_PLANNING.md` (a section on
  the grid, operator decision 11).

## Existing assertions changed

Every one pinned an exact plan (a length, a floor area, a layout name).
Updated to the plan on the grid where the test's point still holds:

| Test (`test_siteplan` unless said) | Change |
|---|---|
| `Plans.test_trailer_ratio_is_consistent` | site 1000 x 1000 to 1000 x 1100 ft (the square site's best plan on the grid has no drop yard to test) |
| `PondRoom.test_a_slow_site_plans_as_before`, `test_a_cut_pass_is_not_a_flag` | 68,000 to 66,000 SF |
| `Drainage.test_the_pond_goes_where_the_water_leaves` | 70,000 to 71,000 SF, 195 ft deep, cars at the office end |
| `Drainage.test_a_draining_layout_ranks_before_a_larger_one_that_does_not` | 61,000 to 66,000 SF |
| `Drainage.test_the_pass_sites_no_pond_above_the_pad` | 67,200 to 66,560 SF |
| `Drainage.test_the_pond_does_not_take_the_second_buildings_ground`, `Grading.test_a_turn_never_costs_the_second_building`, `Trucks.test_a_second_building_has_its_own_way_in` | 543,000 to 531,000 SF |
| `Drainage.test_docks_face_the_street_only_where_they_did` | 170,000 to 175,000 and 156,000 to 137,000 SF |
| `Land.test_a_larger_layout_with_a_pond_shaped_to_the_site` | the plan before the pass, 114,000 to 125,000 SF |
| `Land.test_a_second_building_behind_the_first` | 450,000 to 444,000 and 115,000 to 109,000 SF |
| `Land.test_a_shaped_pond_stays_on_the_layouts_side_of_water` | 114,000 to 112,000 SF |
| `test_siteplan_assess`: `test_pond_limited_layout_is_reported_not_counted`, `test_reference_site_reports_the_other_layouts` | the reference site's plan on the grid (92,000 SF; 98,000 without a pond) and its flags |

Run with the switch off, because the situation the test builds no
longer arises with the grid's sizes on its site (the code path is
unchanged and still covered this way):

- `PondRoom.test_the_pond_goes_first_and_the_building_round_it`
- `PondRoom.test_no_stalls_traded_for_nothing`
- `Grading.test_docks_turn_downhill_where_the_site_allows`
- `Land.test_the_pass_takes_a_larger_layout_not_a_worse_plan`

That is a loss of coverage of those four situations on grid sizes, and
is said in `02_review.md`.

## Not in this change

- **The office facing the street at the car entry.** The office stays
  where the layout's cross-section puts it.
- **Screening along home edges** (a berm or a wall): nothing is drawn or
  costed.
- End bays are not shortened (some buildings have a shorter end bay).
- Clear height does not choose the bay: the widest bay that divides the
  length is recorded from 200,000 SF, the narrowest below.
- A 62 to 70 ft speed bay for the largest cross-docks was not tried.

## What was verified

In `02_review.md`: the review, what was done about it, and the figures
on the final code.
