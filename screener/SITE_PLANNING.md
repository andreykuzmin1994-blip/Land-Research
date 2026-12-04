# Site planning: how the test fits are drawn, and what is still open

Written 2026-11-16 for the Fulton land screen. This covers
`screener.siteplan` (the planner), its read-out (`siteplan_assess`, added
2026-11-17), `screener.builtcheck` (is it land today?) and the decisions
the operator still has to make. How to run the
tools is in `README.md` § "Site plans and the built check".

**A plan is a screening test fit from public data.** It is not a survey,
a civil design or a zoning determination. Every zoning value in it is a
DRAFT. Use a plan to compare sites and to see what to check first, not to
price a deal.

## Where the numbers come from

The planner is a port of the v4 prototype written in the session of
2026-11-16. Its design rests on:

- **A research spec.** Six topics (massing, doors and trailers, parking,
  fire access, driveways, detention, zoning), each researched and then
  fact-checked by a second agent. Every value carries its source and a
  confidence. Values the checker could not confirm were kept out of the
  defaults, with two kinds of exception named where they are used: the
  detention coefficients for soil groups A and D (the spec gives B and C;
  its D is marked extrapolated, A is not in it), and the draft zoning
  cells the spec is silent on (marked in the zoning table).
- **A critic's review of the spec.** It corrected the cross-sections
  (one explicit section per building type; the 60 ft door-free zone is on
  the wall, not added past it; the wall-side car aisle doubles as the
  aerial fire lane), widened truck roads to 40 ft for bends, and moved
  `FIRE_SECOND_ACCESS` from severity 1 to 2.
- **Two rounds of engineering review of drawn plans**, about 25 plans
  each. In version 2, 12 plans were not credible; in version 3, 9 were.
  The causes named (truck entries on the car side, unreachable drop
  yards counted as provided, routes outside the paving envelope,
  driveways swapped) are fixed in version 4.
- **A Tier 2 review of the port** (`reviews/37_screener_site_planner/`).
  It added fail-closed inputs, a declared feasibility rule, geometry
  checks on every plan, and owner-data guards. With
  `--prototype-behaviour` the port reproduces the prototype's numbers on
  its 33 reference plans (the draft labels, input states and budget rule
  it adds apply in both behaviours); the default carries the fixes, and
  each change from the prototype is to be listed in the review's
  decision note.

The research files were session notes and are not in git. The values
below, and the comments in `siteplan.py`, keep what the code uses and
why.

## Who owns what

- **Zoning values** live in `JUR_DRAFT` in `siteplan.py`, every entry
  marked `draft`. The root system's `zoning_rules.json` is the authority.
  Only a human edits it, between runs, and marking a jurisdiction
  verified is the operator's call. The planner neither reads nor writes
  it.
- **Building prototypes** are read, read-only, from
  `screener/sitefit.py` (`PROTOTYPES`, a copy of the operator's SiteFit
  prototypes). The planner never reads or edits the root's
  `building_prototypes.json`.
- The planner changes no score, grade or rank, and nothing in the run
  reads its output.

## What a plan contains

One explicit cross-section per building, placed on the parcel's open
ground inside the draft setbacks and buffers. The search uses
`sitefit.fit_lengths`, the rectangle search copied from the root site
fit.

### Cross-sections

- **Rear-load, cars along the office wall.** Across the depth: car rows,
  where the wall-side row's 26 ft aisle is also the aerial fire lane;
  then the building, depth D; then a 130 ft truck court; then an optional
  55 ft trailer row, sized to the trailer target. Along the length: a
  40 ft truck road at each end, with a curb between it and the car field.
- **Rear-load, cars at the office end.** A 31 ft fire lane along the
  office wall. The car field sits against the office end and a truck road
  runs at the far end. The court runs the full length, so trucks can
  enter it from either end.
- **Cross-dock.** Across the depth: trailer row, court, building, court,
  trailer row. A truck road joins the two courts at one end. The car
  field sits at the office end; the aerial lane goes on a short side.
- **Depths tried.** Rear-load 160, 195, 240, 260, 280 and 310 ft, and
  the operator's 260 ft prototype. Cross-dock 470 and 600 ft, and the
  operator's 520 ft prototype. Front-load is not drawn. Each depth is a
  structural grid (below).
- **Lengths.** For the market depths, length over depth from 2.0 to 4.5;
  buildings 195 ft deep or less may go down to 1.6. Never shorter than
  220 ft or longer than 1,600 ft. The operator's prototypes use their own
  range from `sitefit.PROTOTYPES` (`min_length_ft` to `L`: 400 to 640 ft
  rear-load, 600 to 1,000 ft cross-dock). A length is a whole number of
  bays (below), not a 20 ft step, so the ends of each range move to the
  nearest whole bays (the table below).

### The structural grid (2026-12-04, `reviews/46`)

A warehouse is built on a column grid, so the planner sizes on one
(default behaviour; `--prototype-behaviour` keeps the market depths 160,
190, 230, 270, 310 and 20 ft length steps).

- **Along the dock wall** the bays are of one width, 52, 54 or 56 ft
  (`BAYS_ALONG_FT`), and a length is a whole number of them: 416, 432,
  448, 468, 486, 504, 520 ft and so on. A designer picks the bay to suit
  the site, so any of the three may be used; the step between lengths
  tried is about 18 ft on average: 28 ft at most from 324 to 1,140 ft
  (36 ft between 224 and 260 ft, 32 ft between 280 and 312 ft), and up
  to 52 ft from there to 1,560 ft, where the multiples of the three
  widths fall together. Where two widths divide a
  length, the record names the wider for a building of 200,000 SF and up
  and the narrower below.
- **The shortest and longest of each depth.** The longest is the longest
  whole-bay length inside the limit above, so the largest sizes are up
  to 2.5% smaller than before. The shortest is the whole-bay length at
  or just under the old shortest, so no depth's smallest building grew:

  | Depth, ft | Before the grid | On the grid |
  |---|---|---|
  | 160 | 240 to 720 | 224 to 702 |
  | 195 (was 190) | 300 to 840 | 280 to 864 |
  | 240 (was 230) | 460 to 1,020 | 468 to 1,080 |
  | 260, market | none | 648 to 1,144 |
  | 280 (was 270) | 540 to 1,200 | 560 to 1,248 |
  | 310 | 620 to 1,380 | 616 to 1,352 |
  | 470 cross-dock | 940 to 1,600 | 936 to 1,568 |
  | 600 cross-dock | 1,200 to 1,600 | 1,196 to 1,568 |
  | 260, operator | 400 to 640 | 416 to 624 |
  | 520 cross-dock, operator | 600 to 1,000 | 616 to 988 |

  A market building 260 ft deep starts above the operator's longest:
  inside the operator's range a 260 ft building is the operator's
  prototype and carries its name. A parcel that held only the operator's
  400 ft rear-load or 600 ft cross-dock now holds no operator prototype
  (the shortest drawn are 416 and 616 ft).
- **Shortening.** A layout that fails a check is tried again 40 ft
  shorter, at the next whole-bay length at or below that: steps of 40 to
  68 ft (40 ft before the grid). Once a length passes, the one to three
  whole-bay lengths the last step passed over are tried, longest first,
  and the longest that passes is the plan (`reviews/46` F5: without
  this, 336 ft was drawn where 364 ft passes). Stepping one whole-bay
  length at a time from the start was tried in the review and not
  taken: the search allows ten tries a layout, and two sites lost 13%
  and 33%. A building 260 ft long is not shortened further (the next
  step is under the shortest whole-bay length), as a 260 ft building
  was not before.
- **Doors** stand between the columns, four to a bay at equal centres
  (13, 13.5 or 14 ft), none within 60 ft of an end of the wall. The door
  count is still one per 5,000 SF where the wall has the places.
- **The operator's prototypes** keep their depth (260 and 520 ft are on
  the grid) and their length range, and take the whole bays inside it:
  the longest rear-load drawn is 624 ft, not 640, and the longest
  cross-dock 988 ft, not 1,000 (operator decision 11).
- **The record and the sheet.** `building.grid` (and the second
  building's): bay width and count along the wall, bay depth and count,
  speed bays, door centres. `operator_decisions.structural_grid`. The
  sheet draws the column lines in the building, faintly, and has a
  "Column grid" row, for example "10 bays x 52 ft; 60 ft speed bay + 4 x
  50 ft".
- **Where the sizes come from.** A web search on 2026-12-04 of spec
  sheets and plans of about a dozen buildings, most in Georgia; several
  were seen only as search-result text, not as an opened page. Not a
  survey, and each point below is as strong as that:
  - *Along the dock wall, 52, 54 or 56 ft.* In every building whose plan
    could be checked this is the dimension along the dock wall, and no
    checkable building had 50 ft there; one listing's figures do not
    reconcile either way. It tends to grow with clear height (52 or 54
    at 32 ft, 54 or 56 at 36 ft, 56 at 40 ft), with 54 ft buildings at
    40 ft clear as exceptions.
  - *Speed bay 60 ft.* 62 and 70 ft on two very large cross-docks (one
    of 825,000 SF).
  - *Bays between, 40 to 55 ft,* most often 50.
  - *Whole bays.* The five plans with dimensions that were opened are
    exact multiples of the bay. Two more, known from search-result text
    only, are each 6 ft short of a whole multiple.
  - *Depths.* 260 ft (60 + 4 x 50) and 600 ft (120 + 10 x 48) are depths
    of buildings whose pages were opened. 240 (60 + 4 x 45) and 280 (60 +
    4 x 55) are from search-result text only. 160 is from search-result
    text of one small building whose location is unconfirmed and whose
    length is not whole 52 ft bays. 195, 310 and 470 are arithmetic with
    no building found. Depths that were seen and are not on the list:
    220 and 300 ft rear-load, 480 and 620 ft cross-dock.
  - *Four doors to a bay.* One trade article states it. The one building
    counted had about 3.3 to 3.4 doors installed per bay; the planner's
    door count is set by floor area (one per 5,000 SF), so four to a bay
    is where a door may stand, not how many there are.
- **The same floor area, with its trailer stalls.** On the grid two
  layouts of one depth often end at the same length: the one with a
  trailer row and the one without. The land pass ("Use the land") tried
  only layouts larger than the best plan, so where the pond turned the
  row layout down, the plan kept the building and lost every stall. On
  the grid the pass also tries a rejected layout of the best plan's own
  floor area when it has more trailer stalls (the ranking's tie-break).
  The Fairburn review lot keeps its 520 x 260 ft building and its 28
  stalls this way.
- **What it did to the plans.** It makes them buildable sizes; it does
  not make them better. On the 23 review sites, before and after
  (`reviews/46`):

  | | Real search angles | The tests' angles |
  |---|---|---|
  | Total floor area | +3.9% | +1.5% |
  | The same without the largest site | +0.4% | -0.7% |
  | Sites up / down / same | 11 / 7 / 4 | 9 / 8 / 5 |
  | Single sites | -12% to +16% | -12% to +9% |
  | Trailer stalls, all sites | 484 to 402 | 489 to 523 |
  | Sites meeting their trailer target | 15 to 11 | 15 to 15 |
  | Severity-2 flags, all sites | 100 to 107 | 94 to 102 |

  The whole net gain is one site (1,800 x 1,900 ft), where a longer
  cross-dock now fits. A different list of lengths and depths meets the
  pond, parking and route checks at different places, so single sites
  move either way: the same order as the dependence on how a parcel sits
  on the map ("Still out of scope"). With the real angles four sites
  lose every trailer stall: three for 10 to 16% more floor area (the
  ranking's rule: floor area first) and one that is not feasible either
  way. The plain 600 x 700 ft lot is the worst of them: a 480 x 260 ft
  building with a trailer row and 13 stalls became a 572 x 240 ft one,
  10% larger, with its docks facing the street, a 32 ft driveway throat
  and no stalls. New conditions with the real angles: docks facing the
  street and a short throat on three sites, loading facing homes on the
  largest. No site lost feasibility and none gained a severity-1 flag;
  the 350 x 1,500 ft lot, which had no plan, now has a feasible one of
  36,000 SF (the smallest building is shorter).
- **Not in this.** The office is not moved to face the street; no berm
  or wall is drawn along a residential edge; end bays are not shortened
  for a tight site; the clear height does not choose the bay; a 70 ft
  speed bay for the largest cross-docks is not tried.

### Doors, trailers and cars

- **Doors.** One per 5,000 SF, four to a structural bay (13 to 14 ft
  centres; 12 ft centres in the prototype behaviour), with no doors in
  the 60 ft at each end of a dock wall. Office is 2% of the floor area.
- **Trailer target.** Stalls per dock door: 0.5 below 250k SF, 1.0 below
  450k SF, 1.3 above. A shortfall goes to a drop-trailer yard near the
  court. The yard counts only when a truck route reaches it; otherwise the
  plan says `DROP_YARD_UNREACHABLE` or `TRAILER_SHORT`.
- **Cars.** The higher of the draft code minimum and the market ratio.
  The market ratio is 0.55 per 1,000 SF at 250k SF and up, 0.70 from
  100k, and 1.0 below 100k. The last row may be partial. Stalls are
  9 × 18 ft, or 10 × 18 ft in Fairburn. South Fulton, Fulton and
  Fairburn deduct for landscape islands. ADA stalls follow the standard table.

### Driveways and routes

- Driveways go on merged runs of GDOT frontage.
- The truck driveway needs about 190 ft of curb (a 40 ft opening with
  75 ft radius returns) and sits at least 110 ft from the end of a run,
  so only a frontage run of at least 220 ft can take it.
- The car driveway sits 250 ft from the truck driveway on local roads,
  300 ft on collectors and arterials (Fulton's driveway manual).
- Each driveway goes nearest its own target: the truck driveway nearest
  a court end, the car driveway nearest the car field.
- Truck and car routes are found by a grid search (20 ft cells, coarser
  on very large sites so the grid stays under 60,000 cells; the cell
  used is recorded as `inputs.route_grid_ft`) inside the paving
  envelope. They avoid wetlands with a 25 ft buffer, ponds,
  buildings and parking, and cost three times as much on steep ground
  (15% or more).
- The car route may not cross truck pavement. A plan with no truck route
  or no car route is not feasible, and its floor area is not counted.
- Every route is checked against its envelope after it is drawn. A route
  more than 5 ft outside it is flagged `ROUTE_OUTSIDE_ENVELOPE` and the
  plan is rejected. The two short joins from a driveway (or entry) point
  to the first grid cell are the throat, not part of the search: they are
  measured by how far they go into what they must not cross (a building,
  the car field for trucks, truck pavement for cars, a water buffer),
  not against the grid's walk area.

### Detention

- **Storage** (acre-feet) = 1.15 × (k_imp × impervious acres + k_perv ×
  disturbed pervious acres). For soil group B, k_imp = 0.30 and
  k_perv = 0.07. Group C 0.23 / 0.10 (from the spec). Group D 0.20 /
  0.10 is the spec's extrapolation and group A 0.30 / 0.05 is not in the
  spec (both unsourced: treat A and D plans as rougher still).
  Disturbed area is taken as 1.35 × impervious.
- This is the TR-55 shortcut applied to NOAA Atlas 14 rainfall. It is
  good to about ±30%. Georgia's stormwater manual sanctions the equation
  only for channel protection, so treat it as a screening number.
- The soil group comes from the run's SSURGO column. A dual group such
  as B/D is read as the letter that gives the larger pond
  (`DUAL_HSG_USE`): with these coefficients that is the drained letter
  (B), because the shortcut nets out the pre-development runoff, and D's
  higher pre-development runoff leaves about 27% less storage. Reading D
  would shrink the pond, which is not conservative. An assemblage whose
  members' groups differ uses the one that gives the larger pond, and
  says so (`HSG_ASSUMED`).
  With no group rated, no soil value, or a soil check that was not run
  (outside the soil screen's top parcels), B is assumed and the plan says
  `HSG_ASSUMED` with which it was. The detention basis names the letter
  used.
- **Pond geometry.** 6 ft deep, 4:1 side slopes, length twice the width,
  1 ft freeboard and a 15 ft rim. One pond up to 10 acre-feet, two up to
  20, three above that. In the room-for-the-pond pass (below), when no
  2:1 pond fits at the lidar samples, the same volume is tried with the
  bottom 1.5, 3 and 4 times as long as it is wide, then each (2:1 too)
  20 ft off the samples (`POND_FALLBACK_SHAPES`; never below 1.5:1, and a
  design manual's minimum length-to-width was not checked); the
  detention basis then names the proportions used. Not tried for a
  layout a route already fails.
- Ponds go on low lidar ground near the building, on its side of any
  mapped wetland, outside water buffers and transmission corridors.
- **Drainage (default behaviour; operator request of 2026-11-18,
  reviews/41).** A pond works only if the paving can drain to it. The
  pad is one plane at the module's mean ground, so the check is the
  pond's ground (the mean of the lidar samples on its footprint) against
  the pad: more than 3 ft above it (`POND_UPHILL_TOL_FT`) and the plan
  says `POND_UPHILL` (severity 2: a pond on the low side, a much deeper
  and larger pond, or pumping). Up to 3 ft above is taken as a pond dug
  that much deeper, and from 1 ft the plan says so (`POND_ABOVE_PAD`,
  information): at 4:1 slopes the deeper pond's footprint is roughly 15
  to 30% larger than drawn, more with the fall an inlet needs. A layout
  whose pond is inside the tolerance is not laid out again to get it
  lower, and outside the pass a pond is sited as before (low and near
  the building: a rule that first looked 3 ft below the pad moved one
  site's pond onto the ground of its second building and helped
  nowhere, review 41/03). The
  record carries `detention.ponds_over_pad_ft` (each pond against its
  own building's pad, building 1's first), `pond_over_pad_ft` (the
  highest) and `drains_by_gravity` (None where a pond was not measured:
  no pond, or no lidar under it). The sheet prints the pad elevation on
  the building and "GROUND n FT BELOW / ABOVE PAD" on each pond. It is
  a screening check on one level pad: it does not grade the paving,
  size a pipe or find the outfall. A second building's pond is measured
  and flagged (`SECOND_POND_UPHILL`), but its choice does not prefer a
  pond that drains and the pass below is for building 1 only. Reference site #25 falls 4% to the
  north-west, and the plan drawn before had its pond 9 ft above the pad.
- **Ranking.** Among layouts that pass, one whose pond drains ranks
  before a larger one whose pond does not (after the code truck spaces,
  before floor area): floor area drawn round a pond that cannot fill is
  not buildable as drawn. The read-out names the larger layout and the
  reason (`selection.upside`).
- The impervious area, and so the pond, is worked out again after the
  drop-yard links are drawn, and only placed yards count. The ponds are
  then re-sized to that volume, larger or smaller, so the storage
  reported, the pond count and the ponds drawn agree. (If smaller ponds
  do not fit where the larger ones did, the larger ones stay and the
  storage reported is the one they hold.)
- When no pond fits, the plan says `POND_DOES_NOT_FIT`: a smaller
  building or detention off site. Underground vaults are not offered in
  this market (operator decision 7); the prototype behaviour keeps the
  prototype's wording.

### Second building, grading and ranking

- **Second building.** Placed on land that building 1, its ponds, yards
  and routes leave free (at least 3.5 acres and 50,000 SF). It gets its
  own driveways when the frontage allows, its own routes, and its own
  detention.
- **Grading.** One balanced plane over the whole module, from USGS 1 m
  lidar sampled every 40 ft. Relief and the steep share are reported.
- **The stepped pad (default behaviour; reviews/42).** A dock building
  is not graded to one plane: the floor is at one level and the truck
  court 4 ft below it (`DOCK_DROP_FT`, a 48 in dock). `stepped_grading`
  works that out for each layout from the same lidar samples: building,
  car field and end roads at the floor, courts and trailer rows 4 ft
  lower, the floor set where cut equals fill. The record's
  `grading.stepped_pad` gives the floor and court elevations, the cut,
  fill and earth moved (cubic yards), how far the ground falls from the
  building to its court, and the court's side: `low` (the ground falls
  1 ft or more to the court and gives the dock its drop), `high` (it
  rises 1 ft or more: the court is cut into the hill), `level`, or
  `both` for a building with courts on two sides (a cross-dock has one
  on each side of any slope; `ground_fall_to_courts_ft` lists each). A
  single court with a rise of 3 ft or more (`DOCKS_UPHILL_FT`) is a
  note, `DOCKS_UPHILL` (information; `SECOND_DOCKS_UPHILL` on a second
  building), with what it costs in earthwork against the same footprint
  with its court on the other side, and, for the plan drawn, why that
  layout was not taken. Each layout compared carries its `stepped_cy`,
  printed on the sheet beside its floor area ("EARTH CY";
  `earthwork_cy` in the takeoff and the pipeline stays the one-plane
  figure). What the figure is not:
  - each lidar sample stands for an equal share of the module's area
    (as the one-plane figure does); no figure where the samples cover
    less than 80% of the module (`STEPPED_MIN_COVER`, partial lidar);
  - ground of the module beside a trailer row is graded at the floor,
    4 ft above the row next to it (up to a tenth of the module; at the
    court's level the figure moves by up to about 15%);
  - nothing outside the module: no pond excavation, drop yards or
    driveways;
  - no paving slopes, no walls or cut slopes at the pad's edge, no
    swell or shrink, no rock.

  The one-plane figures above are unchanged and still what the
  ranking's relief mark and the drainage check read (the sheet's
  "PAD EL" is that plane; the stepped floor stands a little above it
  and the court below). The ranking does not count earthwork (the
  operator's marks: steep ground and relief).
- **Docks downhill (default behaviour; reviews/42).** After the pass
  below, the best plan's footprint (one court) is considered with the
  court on the other side, the office at the same end first, then the
  other. A turn is laid out only when its stepped pad moves at least
  10% and 2,000 CY less (`DOCK_TURN_MIN_SAVING`, `DOCK_TURN_MIN_CY`),
  the building stays in the buildable area, and it does not newly turn
  the docks to the street (within 100 ft), put the loading between the
  building and the street at any distance (`loading_on_street_side`),
  or turn the loading to homes. Laid out and checked in full, it
  replaces the plan only when it passes, its pond drains where the
  plan's does, it has no fewer trailer stalls and no new severity-2
  flag, and the cars' way in is not much longer (over 1.5 times and
  200 ft more). It must also cost no second building: the plan it came
  from is searched for one too, and stands if its second building is
  larger. At most two layouts are tried, on their own count
  (`DOCK_TURN_TRIES`; the pass's allowance and record are untouched),
  in what is left of the pass's time. `inputs.dock_side` records the
  tries, the `outcome` (`turned`, `not_cheaper`, `refused`,
  `courts_on_both_sides`, `no_lidar`, `no_time`, `no_plan`), the
  earthwork saved, and for each turn refused why and what it would
  have saved. The turned plan is first in the layouts compared, marked
  `docks_turned`; the plan it came from is the next row with the same
  footprint.

  It applies seldom, and partly by the planner's own limits. Where the
  street is on the low side, the court on the low side is on the
  street side of the building: not taken, by the rule above (a
  judgement for the operator: on a 1600 x 1000 ft review site the turn
  would save about 40,000 CY with the court 280 ft off the street, the
  offices and cars behind the building and a car route of 2,300 ft).
  On tighter sites the same turn also fails its routes, because the
  module is fitted to the envelope with 10 to 16 ft beside and behind
  it, no drive round the building's end is modelled, and only the same
  footprint is tried, never a shorter building: a limit of this
  planner, not a finding about the site. Reference site #21 keeps its
  court on the high side (about 10,000 CY more: the other side faces
  the street and homes). It turned one of the 23 review sites (a
  wetland site, 11,000 CY less).
- **Use the land (default behaviour; reviews/44).** Measured on the 23
  review sites, the plans drawn covered 12 to 33% of their sites with
  building (floor-area ratio), with 12 to 60% of the buildable land left
  unused. Three things held the yield down, none of them the land:
  larger layouts the search rejected for want of a car route its rules
  could not see, larger layouts rejected because no rectangular pond
  fitted, and land behind the first building with no way in.

  **The pass.** After the search and the pond pass, the layouts the
  search rejected that are larger than its best plan (any of them where
  no plan passed; on the structural grid also one of the best plan's
  own floor area that has more trailer stalls, `reviews/46`) are
  finished once more, largest first, at most 10
  (`LAND_MAX_TRIES`), with what an engineer would add before giving the
  floor area up:
  - **a car drive over the layout's own open ground.** A cross-dock's
    car field stands at the building's end, behind the depth of its
    front court; the yard in front of it belongs to the layout and is
    open. The search's car route could not cross the layout's own
    module, so every such layout failed `CAR_ROUTE_NONE`. In the pass
    cars may cross that open ground, 16 ft off the layout's truck
    pavement and building;
  - **a pond shaped to the open ground** (`free_pond`) where no
    rectangle fits, in the planner's proportions or the pond pass's:
    the largest open piece that holds the volume (necks and strips
    under 60 ft left out), cut across its length to just that volume
    from the end whose ground is lower, on ground the pad drains to
    and on the layout's side of mapped water (the rectangle's own
    rules). It is one piece with no island in it; it may bend round a
    corner. Its storage is
    figured from its outline by the same rule as a rectangle's
    (`pond_capacity_acft`: up to 6 ft of water, 4:1 banks, a foot of
    freeboard, a 15 ft rim; the two agree to within half a percent on
    the planner's own rectangles, and the review's own integration
    agreed to 0.01 ac-ft on the 42 shaped ponds it drew. A strip under
    86 ft wide has no bottom at 6 ft and holds less). The plan says so:
    `POND_SHAPED_TO_SITE` (information);
  - **the truck road laid out first** (reviews/43), which also mends a
    grid route that strayed.

  Only what those can mend is tried (a route or the pond), and never a
  layout that newly turns docks to the street or loading to homes. A
  larger layout is not taken for a worse plan: not one whose truck road
  cannot be driven, nor one that newly leaves its parking short or has
  no stacking room (`LAND_NOT_FOR`; a condition the plan before the
  pass already has may stay), and not one with fewer trailer stalls than the plan
  before it unless it has 5% more floor area (`LAND_MIN_GAIN`). At most
  3 that pass go on (`LAND_KEEP`); the plan drawn is then the best of
  all by the usual ranking, so the pass only adds. A cross-dock on a
  lot it fills from side to side has a court on the street: it is not
  taken by the pass where the plan before it faced none.

  **A second building behind the first** (`SECOND_THROUGH_FIRST`).
  Where the first building stands across the lot, the land behind it
  has no frontage of its own and every second-building candidate failed
  for access. Those candidates are now tried again reached through the
  first building: from its truck driveway, over its end road and the
  outer part of its court, never the 60 ft strip in front of its dock
  doors. The second building's truck path goes on from where the first's
  comes onto its truck lane and is laid out before its pond (so the pond
  and the detention are sized round the road drawn, and building 1's
  pavement is not counted twice); a candidate with no path a WB-67 can
  drive is not taken. Its cars come by a drive of their own from
  building 1's car driveway where open ground leads there, and
  otherwise share the trucks' drive. Routes may pass beside building 1;
  ponds and yards still keep off it. The sheet draws the shared drive
  over building 1's pavement. It is a condition, with the distances:
  `SECOND_ACCESS_THROUGH_FIRST` (severity 2), and
  `SECOND_DEAD_END_ACCESS` where the way in is over 750 ft, which it
  usually is (955 to 3,447 ft on the review's sites).

  In the record: `inputs.land_pass` (tried, found, drawn); the pond's
  shape in `detention.basis`; `second_building.truck_path.from`.

  What it is not. One shaped pond per pond the volume calls for: the
  volume is not split over several small pieces. A shaped pond can be a
  long strip or bend round a corner; nothing checks that a mower or an
  excavator can reach it. Still two buildings at most: an 80 acre site
  has land for a third. A second building reached through the first is
  on a long dead end with trucks and cars sharing a drive through
  another building's court: a real site would get a drive of its own
  along one side, at the cost of some of building 1's length, which is
  not tried. The building is not moved to its setback lines beyond what
  the fit already does, parking is not clustered at the office end, and
  building depths are still the planner's market depths. The ranking
  gives trailer stalls no floor area (the operator's decision), so a
  larger layout the pass adds can have none when it gains 5% or more:
  two review sites lose all their trailer stalls for 35 to 40% more
  floor area, and the read-out names the layout that keeps them.
- **Design for the truck (default behaviour; reviews/43).** The search
  routes trucks as the shortest line on a 20 ft grid, with nothing that
  asks whether a tractor-trailer can steer it. `siteplan_truck` adds the
  design vehicle and two tools:
  - the vehicle: an AASHTO WB-67 (73.5 ft; 53 ft trailer; 8.5 ft wide);
  - `sweep`: the ground its body covers when its steer axle follows a
    line, each unit trailing the one ahead (on the published 41 ft
    centreline radius the model gives the published 44.8 ft at the outer
    front wheel and 1.4 to 1.8 ft inside on a 180 degree turn, against
    1.9 ft published);
  - `drive`: a path from the driveway onto the truck lane of the court
    that turns no tighter than 45 ft (`R_MIN`), by a search over
    positions and headings with straight moves and arcs of 45 and 90 ft,
    steered by the distance still to go round what is in the way; ground
    near an obstacle costs more, so the path keeps clear of corners
    where there is room. Where the body still cuts a corner the ground
    round it is made dear and the search run again (up to three times; a
    line more than a quarter longer is a different way round and is not
    taken).

  **Truck first, then the pond.** For the layout at the top of the
  ranking the plan is finished again with its truck road laid out first:
  from the driveway (square to the street) onto the truck lane of its
  court (30 ft beyond the court's middle, off the 60 ft strip in front
  of the dock doors, 100 ft short of each end), from whichever end is
  nearer, clear of the building, the parked cars and trailers, the
  setback strips and water. The car route, ponds and drop yards then go
  round that road, and its pavement (the 40 ft road widened to the swept
  path, inside the paving envelope but for the driveway's own opening)
  is what detention is sized for. The swept path is checked going in
  and coming back out; how far it strays (2 ft at most, or the path is
  not taken) is the route's measure in the plan's own checks.

  **The lead-in over the car field.** A truck driveway cannot stand
  nearer a frontage corner than 110 ft (its curb radii, `pick_driveways`),
  while a building's end road lies 20 ft inside the module's edge. Where
  the module fills the lot's width, the driveway stands in front of the
  car field and some 50 ft to one side of the end road. The search's own
  route there ran sideways along the street in a 10 ft strip. The path
  takes the corner of the car field instead: the stalls under its
  pavement, and those it cuts off from the rest of the field, are
  counted off the rows (`cars.row_capacity`, `car_stalls_taken`) and the
  plan says so (`TRUCK_LEAD_IN_OVER_PARKING`, information; or
  `PARKING_SHORT_FOR_LEAD_IN`, severity 2, where fewer stalls are left
  than required). Such an entrance is often an S-bend: two bends of 60
  degrees or more to opposite hands at the minimum radius, the first
  within a truck's length of the street. A WB-67 can make it at walking
  speed with the entrance to itself; it is not an entrance to build, so
  it is a condition (`TRUCK_ENTRANCE_S_BEND`, severity 2, before an
  offer), not a note. Figures for the review sites are in
  `reviews/43_site_plan_trucks/`.

  **A layout no truck can enter gives way** (`drivable`, a ranking tier
  after the pond that drains). Only the layouts that reach the top are
  judged (at most 8, `TRUCK_TIER_MAX`). Where the top layout has no way
  in, layouts are first added with the module kept out of the 90 ft
  strip beside each frontage corner, so an end road lines up with a
  driveway that can be built (`truck_first`; at most 48 fits and
  checks), never newly facing the street or homes. Each cross-section
  is tried at its longest fit only, so a shorter fit turned the other
  way is not found. A layout with a way in is drawn in place of the
  larger one only when it has at least 80% of its floor area
  (`TRUCK_TIER_MIN_SHARE`) and turns no docks to the street or loading
  to homes that the larger one did not; the larger layout stays in the
  layouts compared, marked, and the read-out says why it is not drawn.
  Otherwise the ranking stands and the plan drawn carries
  `TRUCK_PATH_NONE` (severity 2), naming the layout that has a way in.
  None of the 23 review sites needed this tier once the lead-in was
  allowed.

  **Sight-side backing.** A driver backs in seeing the trailer's path
  when the dock doors are on the left as the truck comes onto the truck
  lane. Where the best plan's trucks come in the other way, the layout
  is finished once more with its driveway and truck route sent to the
  sight-side end and the path made to come onto the lane that way; it
  takes the plan's place only when it passes in full, its pond drains,
  it has no fewer trailer stalls, no new severity-2 flag, no much
  longer way in for cars or trucks (over 1.5 times and 200 ft more), no
  loop (no bend over 135 degrees), and costs no second building.
  Otherwise `BLIND_SIDE_BACKING` (information) and
  `inputs.truck_side.why`.

  In the record: `access.truck_path` (the vehicle, length, throat,
  bends with their radii, reverse bends, how far the swept path strays,
  pavement against the grid route's, the backing side, stalls taken),
  `inputs.truck_side`, `inputs.truck_first`, `drivable` on the layouts
  judged. `SHORT_THROAT` and `DEAD_END_ACCESS` are measured on the
  path, from the street to the court. A second building's way in is
  laid out after it is placed, round what stands (its pond is not
  re-sited). An error in the truck design never costs a plan: the plan
  is then as the search left it, with the reason in
  `access.truck_path`.

  What it is not: a turning study. One vehicle, forward, at walking
  speed; no backing manoeuvre into a door, no opposing truck in a bend,
  no grades, no gate. The driveway is taken square to the street and
  the truck straight on it: the turn off the street itself is not
  modelled, and the throat's length counts the lead-in's bends as
  stacking room. Headings in 15 degree steps and two radii, so a path
  can be a little longer or tighter than the best, and a search that
  gives up after 200,000 poses reads as no path. Only the top layouts
  are judged: a layout further down may have no way in and not say so.
  Where a truck road runs beside the paving envelope's edge its
  pavement is clipped there and can be narrower than 40 ft. Drop-yard
  links stay the search's own lines. The wheelbase split (19.5 ft
  tractor, 45.5 ft kingpin to trailer axles) was not read from a page in
  this work; it reproduces the published turning radii.
- **Ranking of alternatives.** Plans that pass their own layout checks
  first (`geometry_ok`, below), then plans with a route, then plans that
  meet a draft code minimum of truck spaces where the rules have one
  (Fairburn), then by floor area. Floor area is marked down for steep
  ground and for relief over 25 ft. A trailer shortfall against the
  market target costs no floor area since 2026-11-17 (operator decision
  9) and only settles a tie; the prototype behaviour keeps its 2,000 SF
  per stall.
- **Turning a layout round.** Each fit is first turned so its courts
  face away from homes and the street. With homes or a farm behind, that
  puts the court on the street and the cars at the back, where no car
  route reaches them without crossing truck pavement, and every layout
  failed (`CAR_ROUTE_NONE`). Since 2026-11-17 the default behaviour
  tries the other ways round the same fit before giving it up
  (`Plan.flips`). A court that ends up within 150 ft of homes is flagged
  (`LOADING_FACES_RES`).
- **Comp band.** Georgia comps run 10,500 to 15,400 SF per gross acre. A
  plan below that says `BELOW_COMP_BAND`.

### When a plan counts as feasible

- `feasible` is true when no severity-1 flag stands, other than an
  entitlement gate. Gates (`USE_PERMIT_REQUIRED`) are listed in `gated`:
  the geometry can work while the use still needs a permit.
- `feasible` is null when an input could not be read. Each input
  (frontage, neighbours, transmission lines, map layers, lidar) carries a
  state: checked, none, not checked or partial. A missing input is never
  read as "nothing there"; a county neighbour record without a shape
  makes the neighbours partial (an unseen residential edge would lose its
  buffer).
- The one exception: when no building fits at all (`NO_FIT`), `feasible`
  is false even with an input missing. A missing input can only make the
  envelope larger (no layer or corridor cut, no residential buffer, a
  road edge read as an ordinary lot line), so it cannot hide a fit.
- A checked frontage with no usable run makes the plan `hypothetical`
  (`ACCESS_NONE`): what would fit if access were bought. When the
  frontage could not be checked, `hypothetical` is null.
- A flag that no other layout of the site can clear blocks the site but
  not the layout (`LENGTH_INDEPENDENT_FLAGS`): a draft height cap
  (`HEIGHT_CAP`; no shorter building would clear it) and a frontage too
  short for a truck driveway (`ACCESS_CONSTRAINED`). They do not shrink
  the building, and they stay out of the layout's own check, the ranking
  of layouts, the rescue below and the second-building search. The plan
  drawn and `total_sf_if_access` are then those of the same site without
  the flag (every College Park plan carries the draft 35 ft cap).
- When the pond or a route blocks every plan the search explored, it
  also tries shorter lengths of those variants and up to 12 of the fits
  it left out (shallower and shorter cross-sections). A larger parcel
  then no longer reads infeasible while a smaller parcel inside it reads
  feasible (the prototype read 700 × 700 ft infeasible next to a
  feasible 600 × 700 ft).
- **Pond first, building second (default behaviour; reviews/41).** The
  pass below begins the way a civil engineer does: the two lowest open
  spots a pond could use (`DRAIN_FIRST_SPOTS`) are reserved in turn, and
  every cross-section is fitted round the reserved pond, the ones that
  fit largest on the open parcel first, stopping when no cross-section
  left is expected to beat what is in hand (the open-parcel fit is
  nearly always the larger, not always: about 4% of fits round a pond
  came out longer in the review's runs, #21's among them, so the stop
  is a rule of thumb that saves tries, not a proof). Each fit is checked in full with its
  pond sited only on ground the pad drains to. It runs when the best
  plan's pond does not drain, or when a cross-section fitted the open
  parcel larger than the best plan. In the pass every pond is sited on
  ground the pad drains to, and no plan with an uphill pond is added.
  The pass also starts from layouts that passed with an uphill pond.
  Reference site #25: 67,000 SF with a pond that could not drain, now
  70,000 SF with the pond 24 ft below the pad, the largest such layout
  an exhaustive check found. Reference site #21: 84,000 to 91,000 SF.
  An L-shaped test site: 170,000 SF with every pond 9 ft above the pad,
  now 156,000 SF that drains (the 170,000 is named in the read-out).
- **Room for the pond (default behaviour; operator request of
  2026-11-17, reviews/40).** Each layout is fitted as long as it goes
  wherever it fits longest, and its pond is placed after; when the pond
  has no room, the search shortens the building where it stands. After
  the search and its rescue, a pass that only adds layouts takes the
  layouts the pond alone blocked (up to 6, largest first, only those
  that would rank above the best plan so far). Each is tried with the
  other pond shapes (above), then moved: each of the 6 lowest open spots
  a pond could use (`RELOCATE_SPOTS`) is reserved in turn, the same
  cross-section is fitted around it no longer than before, the reserved
  pond is re-sized for the building that fits and the fit tried again
  (up to 3 rounds), and each fit is checked in full. The plan drawn is
  then the best of everything by the usual ranking, so no site ranks
  worse than without the pass. A layout the pass adds is refused when
  its truck court or trailer row comes within 100 ft of the street (the
  `STREET_FACING_DOCKS` test) or within 150 ft of homes
  (`LOADING_FACES_RES`) and the best plan before the pass did not. Where
  that plan did, the pass first looks only for layouts that face
  neither, and takes one that is no smaller than that plan; only
  failing that does it add layouts that face the street or homes too
  (reviews/41). So it never turns docks to the street where the plan
  before did not, and never gives up floor area to turn them away where
  it did. At most three of its plans go into the results
  (`POND_ROOM_KEEP`). A layout is also refused when it has no more floor
  area than the best plan before it and fewer trailer stalls (a 1 ft relief difference alone
  does not trade the stalls away), unless that plan's pond does not
  drain and this one's does. The pass has 90 tries per site (`POND_ROOM_MAX_TRIES`: fits and full
  checks, a count) and half of the search time left after the main
  search (`POND_ROOM_TIME_SHARE`; the rest stays for the second
  building, which can therefore have less time than before); cut by the
  time, it keeps what it found and the plan is not flagged. It does not
  run at all when less than half the site's budget is left after the
  search (`POND_ROOM_MIN_LEFT`): a slow site plans exactly as before.
  Those two limits are wall-clock time, so a site close to either can
  plan differently on a slower machine; `inputs.pond_room.cut_short`
  and `skipped_for_time` say when it happened. Away from them, the same
  site gives the same plan. The record's
  `inputs.pond_room` gives the layouts, tries, plans found, whether the
  plan drawn came from the pass (also when its docks were then turned,
  `inputs.dock_side`), and whether it was cut short. The
  ranking gives trailer stalls no floor area (operator decision of
  2026-11-17), so a plan the pass adds may have fewer trailer stalls
  than the plan it replaces (`TRAILER_SHORT` says so); between two of
  its own plans of the same floor area, the one with more stalls is
  kept. Reference site #21: 68,000 SF before the pass existed, 84,000 SF
  with it (reviews/40), 91,000 SF pond first (reviews/41). Reference
  site #25: above.
- The alternatives' `geometry_ok` is the layout's own check (routes,
  pond, plan checks, coverage cap), not the site's feasibility.
- An assemblage is planned under its best-ranked member's draft rules.
  Members under other draft rules raise `ASSEMBLAGE_MIXED_RULES` at
  severity 1 (a person decides which code governs); a different zoning
  within one jurisdiction raises it at severity 2; a member not in
  `ranked.csv` raises `ASSEMBLAGE_MEMBER_NOT_RANKED`. Every member's
  entitlement gate applies.
- The search has a time budget per site (900 s by default). A search cut
  short is flagged `PLAN_BUDGET_EXCEEDED` and is not feasible, in both
  behaviours. Cut only in the second-building search, building 1 stands
  (`SECOND_BUILDING_NOT_SEARCHED`); cut only in the extra search for
  smaller layouts, the plan stays as found (`SMALLER_LAYOUTS_NOT_ALL_TRIED`).

## The read-out

Added 2026-11-17 (`siteplan_assess.py`, `reviews/38_site_plan_read_out/`).
A plan used to end in a list of flag names. The read-out says what the
plan means and what to do about it. It is worked out from the finished
plan and changes no layout, flag, feasibility or floor area.

- **Status.** One word per plan, from `feasible`, `gated` and
  `hypothetical`: fits, fits with conditions, gated, hypothetical,
  blocked, incomplete, no fit, not planned. Three flags stand on every
  plan (`ZONING_DRAFT`, `STREAMS_PIPELINES`, `POND_SITE_FROM_LIDAR`):
  they are the limits of the method, so a plan with only those reads
  "fits: standard checks only". A condition blocks the plan only when
  the record says the plan is not feasible, so the read-out agrees with
  the record in both behaviours.
- **Conditions.** Each flag becomes a condition with a workstream
  (zoning, access, fire, grading, stormwater, environmental, utilities,
  program, title, planner inputs), a stage (desk check, before an offer,
  due diligence), an action and what closes it. The table is `PLAYBOOK`.
  A test fails when the planner gains a flag with no entry. The actions
  are the usual next step, written once per flag. They are prompts for
  a person: none was checked against a code or a document.
- **Next steps.** What blocks the plan, then the gate, then the rest by
  stage. An incomplete plan has one step: run it again.
- **Where the land goes.** Gross acres; what the draft setbacks and
  buffers take; what mapped constraints and any test cut take; the net
  paving envelope; the building, truck paving, trailer and car parking
  and ponds; and what is left unused inside the envelope, with its
  largest piece (at least 40 ft wide). An area in two uses is counted
  once, in the order above, so the lines add up to the gross.
- **Draft zoning check.** The building and the module's paving are
  measured to each kind of lot line and set against the draft offsets,
  with the margin. The measure is the distance off the lot line itself,
  not past its ends (plain distance reads short at the end of a line,
  where a residential edge is read 20 ft past the corner; the planner's
  envelope is square at the ends too). A row marked building code is
  not zoning: the open yard round the building under the building
  code's unlimited-area rule (60 ft, or 40 ft with rated walls), which
  most buildings here would be built under. Height (clear height plus the 10 ft roof allowance
  the height cap already used), coverage, parking and use follow.
  Driveways and routes are left out of the paving rows: a driveway has
  to cross the road setback. Every row is against `JUR_DRAFT`.
- **Why this layout.** The search ranks finished layouts by floor area,
  marked down for steep ground under the pad (60% of the steep share)
  and for relief past 25 ft (400 SF per ft). Those numbers were in the
  code; they are now named (`RANKING`) and printed. Until 2026-11-17 a
  trailer stall short of the target also cost 2,000 SF; the operator
  took that out (decision 9 below), so the largest layout that passes is
  drawn and a shortfall is flagged (`TRAILER_SHORT`). When the plan
  drawn is short of its trailer target, the read-out names the largest
  layout tried that meets it and what it costs in floor area
  (`selection.with_trailers`). When a larger layout passed its checks
  but ranks lower, it names that one and the mark-downs it carries.
- **What the surface pond costs.** When a layout passes every layout
  check but the pond, the search shortens it until a pond fits, and the
  room-for-the-pond pass tries it moved and with other pond shapes
  (above). The
  read-out keeps the layout as first tried and reports it
  (`selection.without_pond`) when it is at least 5% larger than the plan
  drawn. What it says depends on the market (decision 7 below): here,
  that underground detention is not used and the plan drawn stands; in a
  market run with `--underground-detention`, to price a vault against
  the floor area. On reference site #21 the plan drawn is 84,000 SF and
  a 95,000 SF layout passed all but the pond.
- **Takeoff.** Heavy paving (truck courts, roads and routes, trailer
  stalls, drop yards), light paving (car parking and drives), earthwork
  for one level pad with its elevation and deepest cut and fill, the
  disturbed area, pond footprint and route lengths. No prices: unit
  costs are the operator's.
- **The pipeline table** (`plans.csv`). One row per site, for sorting
  and for a pipeline total. Count floor area only from rows whose
  status is `fits` or `fits_with_conditions`.

What the read-out is not: a second feasibility rule, a cost estimate, or
a zoning opinion. The read-out changed no search; the search was changed
later, on its own (room for the pond, reviews/40).

## Tightened draft values (2026-11-17)

The operator asked for every value that read looser than the codes to be
tightened (`reviews/38_site_plan_read_out/02_draft_offsets_check.md` has
the comparison and its sources; `03_operator_decisions.md` the change).
They are in `JUR_TIGHTENED` in `siteplan.py`, laid over the draft table
in the default behaviour only. `--prototype-behaviour` reads the draft
table as it was. **They are still draft**: several rest on a 2013 or a
2019 text, and none is verified against the adopted code. Each plan
lists its jurisdiction's tightened rules under `zoning.tightened` (the
whole set for that place, whether or not each one bit on this site).

- **The open yard.** The building stands 60 ft (`OPEN_YARD_RULE_FT`)
  from every lot line that is not a road: the building code's
  unlimited-area rule. It is cut out of the building envelope as one
  band round those lines, so an inside corner of the parcel is held
  too, and the zoning table keeps the codes' own numbers (a 30 ft rear
  yard reads 30 ft in the record and on the sheet; the open yard has
  its own row). Applied to every building, whatever its size. A smaller
  building may not need it, and 40 ft is allowed with 3-hour walls; set
  the constant to 40 to plan that way.
- **Rear lot lines.** A rear line that is not residential is its own
  kind (`OTHER_REAR`): a stretch of boundary further from the road than
  half the parcel's depth. Fairburn 30 ft, East Point 30 ft (2019 text).
  Fairburn's side stays at the draft 25 ft (the code says 20).
- **Commercial and institutional neighbours** (`COMM`: county tax class
  C or E; E is every tax-exempt parcel, so it takes in public vacant
  land as well as schools and churches, which errs on the safe side). East Point: the 50 ft landscaped strip toward any
  non-industrial parcel. Fairburn: the 50 ft buffer to other districts
  (the flag `DISTRICT_BUFFER_NOT_DRAWN` stays for the other lot lines,
  where the wording is unclear). Palmetto: 20 ft.
- **Agricultural neighbours** (tax class A, P, V, J or W) count as
  residential ones in South Fulton, unincorporated Fulton and Union
  City, where an agricultural district triggers the buffer.
- **Atlanta.** 31 ft from a residential line: the 20 ft transitional
  yard plus 11 ft for the 45-degree height plane at a 46 ft building.
- **Fairburn truck spaces.** One per 5,000 SF of warehouse is a floor
  under the trailer target; the check has a "Truck spaces" row. Among
  layouts that pass, one that meets this minimum is drawn before a
  larger one that does not (as every layout meets the code's car
  parking). This is the one place a trailer count still steers the
  choice: it is a code minimum, not the market target of decision 9. If
  the reading is wrong ("oversized (truck) space" may not mean a
  trailer stall), take `truck_space_sf` out of `JUR_TIGHTENED`.
- **East Point B-P.** Front yard 45 ft.
- **Palmetto corridor overlay.** 95 ft building and 35 ft paving at the
  road when the site fronts SR 14 (US 29) or SR 154, on any of its
  frontages. The other
  three overlay roads are county roads, which carry no name in the GDOT
  layer, so every other Palmetto plan carries `CORRIDOR_OVERLAY`: check
  the road.
- **College Park.** Nothing dimensional was found. A reported 2024
  moratorium on warehouse applications is flagged
  (`USE_RESTRICTION_REPORTED`).

Neighbours are told apart by county tax class, the only thing the county
record gives. It is a stand-in for their zoning: a farm taxed as
residential, or a shop on industrial land, reads by its tax class.

## Draft zoning values

Derived from the code mirrors in the research spec (§1.10), with the
prototype's own readings where the spec is silent or differs (marked *
below and listed after the table). Offsets are in feet. "Res side /
rear" is the setback toward residential land, buffer included. None of
these is verified against the adopted code.

| Rules | Building: road / res side / res rear / other | Paving: road / res side / res rear / other | Coverage cap | Height cap | Parking code (draft) |
|---|---|---|---|---|---|
| South Fulton, unincorporated Fulton, Fulton Industrial | 40 / 60 / 110 / 10 | 10 / 60 / 110 / 5 | none | 100 ft | warehouse 1/2,000 SF + office 3/1,000 |
| Fairburn | 40* / 50 / 50 / 25* | 25 / 50 / 50 / 5 | building 60% | 48 ft | Fairburn warehouse formula |
| Union City | 50 / 95 / 95 / 20 | 10 / 75 / 75 / 5 | building + parking 80% | 75 ft | SF / 2,500 (employee proxy) |
| Atlanta | 40 / 20 / 20 / 10 | 10 / 20 / 20 / 0 | none | none (a height plane) | 1/600 SF, not used by default (`ATL_PARKING_CODE`) |
| East Point | 40 / 50* / 50* / 8 | 10 / 50* / 50* / 5 | none* | 40 ft* | as South Fulton |
| College Park | 50 / 40* / 40* / 25 | 10 / 40* / 40* / 5 | impervious 70% | 35 ft | 10% of floor area / 330 |
| Palmetto | 50 / 50 / 50 / 20 | 10 / 50 / 50 / 5 | building 70% | 40 ft | floor area / 1,500 |

- Cells marked * are not the spec's: College Park's residential edge is
  "not found" in the spec (40 ft is the prototype's reading); East
  Point's spec row gives a 25 ft parking and a 50 ft loading strip but no
  residential buffer (50 ft used); the spec's East Point WH-I district
  (75 ft height, 70% impervious) is not told apart, every East Point
  parcel gets 40 ft and no cap; Fairburn's spec gives 35 ft (M-1) / 40 ft
  (M-2) at the road and 20 ft side / 30 ft rear, read here as 40 and 25.
- Paving on other lot lines keeps at least a 10 ft landscape strip
  (`OTHER_EDGE_MIN_PAVE_FT`).
- A jurisdiction with no entry gets South Fulton's rules and the flag
  `JURISDICTION_DEFAULTED`.
- A height cap lowers the clear height to the cap less 10 ft. Below
  28 ft clear the plan says `HEIGHT_CAP` at severity 1.
- East Point I-1/I-2 warehousing and anything in Chattahoochee Hills
  needs a use permit (`USE_PERMIT_REQUIRED`, a gate). The spec names
  I-1 only; gating I-2 too is the prototype's reading (it can only
  over-gate).
- Not drawn, only flagged: Fairburn's 50 ft buffer to all other
  districts (`DISTRICT_BUFFER_NOT_DRAWN` on a Fairburn plan with lot
  lines toward non-residential land), stream buffers
  (`STREAMS_PIPELINES`), and the 50 ft loading strip toward residential
  land (`LOADING_FACES_RES`, a court or trailer row within 150 ft of a
  residential edge).
- Neither drawn nor flagged: the loading strip toward other
  non-industrial land (commercial, institutional). The county land-use
  codes the planner reads tell residential from the rest, not industrial
  from commercial.

## Flags

Severity 1: likely killed or cut. Severity 2: needs checking. Severity 3:
information.

- **Severity 1.**
  - Access: `ACCESS_NONE` (hypothetical), `ACCESS_CONSTRAINED`,
    `ROUTE_INFEASIBLE`, `CAR_ROUTE_NONE`, `ROUTE_OUTSIDE_ENVELOPE`,
    `PLAN_GEOMETRY_CONFLICT`, `ASSEMBLAGE_NOT_CONTIGUOUS`.
  - Program and caps: `POND_DOES_NOT_FIT`, `COVERAGE_OVER_CAP`,
    `HEIGHT_CAP` (below 28 ft clear), `USE_PERMIT_REQUIRED` (a gate).
  - Inputs not read: `FRONTAGE_NOT_CHECKED`, `FRONTAGE_GEOMETRY`,
    `NEIGHBOURS_NOT_CHECKED`, `TRANSMISSION_NOT_CHECKED`,
    `LAYERS_NOT_CHECKED`, `DEM_NOT_CHECKED`, `DEM_PARTIAL`. These make
    `feasible` null.
  - Search: `NO_FIT`, `PLAN_BUDGET_EXCEEDED`, `NOT_FEASIBLE_REASON` (a
    check failed without a named flag; a guard that should not fire).
- **Severity 2.**
  - Access and fire: `FIRE_SECOND_ACCESS`, `DEAD_END_ACCESS`,
    `SHORT_THROAT`, `ACCESS_SHARED`.
  - Program and layout: `TRAILER_SHORT`, `DROP_YARD_UNREACHABLE`,
    `SECOND_DROP_YARD_UNREACHABLE`, `LOADING_FACES_RES`,
    `STREET_FACING_DOCKS`, `HEIGHT_CAP` (28 ft clear or more).
  - Ground: `GRADING_RISK`, `RELIEF`, `TRANSMISSION_EASEMENT_ASSUMED`,
    `RESIDENTIAL_EDGE`.
  - Code and data: `ZONING_DRAFT` (on every plan),
    `JURISDICTION_DEFAULTED`, `ATL_PARKING_CODE`, `COLLECTOR_FRONTAGE`
    and `DISTRICT_BUFFER_NOT_DRAWN` (Fairburn), `CORRIDOR_OVERLAY`
    (Palmetto), `USE_RESTRICTION_REPORTED` (College Park),
    `ACREAGE_MISMATCH`, `STREAMS_PIPELINES`.
  - Search: `SECOND_BUILDING_NOT_SEARCHED`,
    `SMALLER_LAYOUTS_NOT_ALL_TRIED`.
  - Second building: each of the second building's own flags appears
    as `SECOND_<flag>`, at severity 2 or 3 (it never blocks building 1),
    for example `SECOND_DROP_YARD_UNREACHABLE`.
- **Severity 3.** `BELOW_COMP_BAND`, `LD_OUT_OF_BAND`,
  `DOOR_DENSITY_HIGH`, `IMPERVIOUS_RATIO`, `TRUCK_ENTRY_OFFICE_SIDE`,
  `HSG_ASSUMED`, `VOLTAGE_ASSUMED` (a transmission line of unknown
  voltage gets an assumed corridor width), `POND_SITE_FROM_LIDAR`,
  `PARCEL_MULTIPART` (one county parcel in separate pieces, often split
  by a road: its ponds and drop yards are kept on the building's piece).

## Still out of scope

Not labelled item by item on each plan: every drawing carries the
disclaimer that it is a screening test fit, not a survey, civil design
or zoning determination, with draft zoning values and indicative routes,
fire access and grading.

- Zoning values are draft (above).
- Not modelled: stream centrelines and their buffers, petroleum
  pipelines, utility capacity, fire flow, sight distance, turn lanes,
  traffic studies, truck swept paths, terraces and retaining walls,
  outfalls, pond maintenance drives, tree replanting, airport height
  limits, costs.
- Residential edges come from county land-use codes, not zoning.
- The fit search places each building at its longest fit and checks
  four orientations. It can miss a layout that straddles a corridor.
- The building size is the best layout found, not the best there is, and
  it depends on how the parcel sits on the map: the pond and drop-yard
  angles include fixed map angles, the route grid is map-aligned, and the
  search keeps its first fits. The same parcel turned on the map has
  planned from about 87,000 to 115,000 SF (a 600 x 700 ft test
  rectangle), so read a yield as good to about ±30%, like detention, and
  compare close sites by drawing, not by `total_sf` alone.

## The built check

The planner does not check whether a parcel is built: it draws a
greenfield plan on any parcel it is given. Run `screener.builtcheck`
first and plan only parcels it reads as `raw_land` or `partly_usable`
(the viewer shows both side by side). The screen cannot see every
building (a building on a
separate improvements-only tax record, a paved yard, a quarry, a
landfill). `screener.builtcheck` reads three signals for the top
parcels:

- FEMA USA Structures footprints inside the parcel's outline, holes
  filled in. **Built** at 10,000 SF or more in the outline, or 2,500 SF
  or more inside a hole. **Check** from 2,500 SF in the outline, or when
  another tax record lies inside it.
- Other Fulton tax records lying 80% or more inside the outline. One
  with $250,000 or more of improvements makes the parcel built.
- The county's 2024 aerial photo, reviewed by a person or an agent who
  can see it (the screener has no image tooling). That gives
  `land_today`. Where the photo and the footprints disagree, a second
  look decides; until then the parcel is `unclear`. A check with any
  input missing (a failed footprint or records fetch) never gives
  `raw_land`, even when the other input found something.

The thresholds are named constants in `builtcheck.py` and are
placeholders for the operator to set. On the 2026-11-16 check of the top
250: 112 raw land, 80 partly usable, 54 not raw land, 4 unclear (re-run
it with that check's `visual.json` and `--second-looks-from` its
`land_today.json`: the visual file alone holds no second looks, and 73
parcels would read unclear). Most of
what the screen had missed was paved yards, outdoor storage, quarries,
landfills and houses with low improvement values.

## Operator decisions (open)

Decisions 1 to 4 are named constants in `siteplan.py`; parking, Atlanta
parking and the trailer target are also command-line options. Every plan
records them under `operator_decisions` (with the prototypes' W, L and
minimum length), so plans made with different choices are never mixed
(`--merge` refuses). Decision 6 is the draft paving offsets in
`JUR_DRAFT`, decision 8 the thresholds at the top of `builtcheck.py`
(`HOLE_BUILT_SF` and the others). Decision 7 has no switch yet: the
planner uses SSURGO soils (a dual group read by `DUAL_HSG_USE`, recorded
as `dual_hsg`), one storage shortcut and surface ponds only; the
questions stand for you to answer.

1. **Car parking ratio.** `PARKING_RULE = "max"`: the higher of the draft
   code minimum and the market ratio. `MARKET_PARKING_TIERS`: 0.55 per
   1,000 SF at 250k SF and up, 0.70 from 100k, 1.0 below. Option
   `--parking {max,code,market}`. Related: South Fulton staff have
   applied 1/1,000 SF (manufacturing) rather than 1/2,000 SF (warehouse),
   which doubles the cars. Which applies to your product?
2. **Atlanta's parking code.** `ATLANTA_PARKING = "market"`: Atlanta
   plans use the market ratio while the 1/600 SF code minimum is
   unverified after the city's parking reforms. Every Atlanta plan
   carries `ATL_PARKING_CODE`. Option `--atlanta-parking {market,code}`.
3. **Trailer target per dock door.** `TRAILER_TARGET_TIERS`: 0.5 below
   250k SF, 1.0 below 450k SF, 1.3 above. Option `--trailer-ratio`, one
   number or three. Is that right, or does your tenant run drop-heavy
   (2 or more per door)?
4. **Building prototypes.** `PLANNER_PROTOTYPES = ("rear", "cross")`,
   read from `sitefit.PROTOTYPES`. Your prototypes cover 104k to 166k SF
   (rear-load 260) and 312k to 520k SF (cross-dock 520); on the
   structural grid (decision 11) the planner draws them from 108k to
   162k SF and from 320k to 514k SF. They don't cover
   166k to 312k SF, the typical product on 12 to 25 acres.
   `MARKET_REAR_DEPTHS` and `MARKET_CROSS_DEPTHS` fill that gap with
   market depths, marked as not yours in every plan. Should prototypes
   be added? That is an edit to the root's `building_prototypes.json`,
   yours to make between runs. The screener's copy in `sitefit.py` would
   then need to match, which is a screener change and needs a new
   baseline.
5. **Draft zoning values.** Every value in the table above is a draft.
   Which jurisdictions should be verified first? South Fulton, Fairburn
   and Union City hold most 5 to 50 acre industrial parcels. Verified
   values go in `zoning_rules.json`, by a human, between runs.
6. **Paving in setbacks.** May truck courts, trailers and parking sit
   inside zoning setbacks, outside buffers? The draft paving offsets
   above allow it. This matters most on 5 to 15 acre parcels.
7. **Detention.** Soil group from SSURGO (the current default) or B
   everywhere? Full 100-year attenuation, or the 25-year storm with safe
   conveyance? **Underground detention: decided 2026-11-17.** Not in a
   market where land is cheap (Atlanta); yes where it is dear (infill
   Chicago, New Jersey). `UNDERGROUND_DETENTION = False` for this
   county; `--underground-detention` is for a market that uses it. The
   switch changes what the read-out says when the surface pond holds the
   building, and nothing in the layout: the planner draws surface ponds
   only. Counting floor area on a vault is not built; it belongs with
   the first market that needs it.
8. **What counts as built.** The built check's thresholds (10,000 SF in
   the outline, 2,500 SF in a hole, $250,000 of improvements) are
   placeholders. Should the built check become a screen? A screen change
   is in human-owned `screens.py` and needs a new baseline.

9. **How layouts are ranked. Decided 2026-11-17: a trailer stall is not
   worth floor area.** `RANKING` in `siteplan.py` is floor area, less
   60% of the steep share and 400 SF per ft of relief past 25 ft. The
   2,000 SF per missing trailer stall is gone from the default behaviour
   (the prototype behaviour keeps it, for parity). The largest layout
   that passes is drawn; a shortfall is flagged, and the read-out names
   the largest layout that meets the target. On reference site #21 the
   plan drawn went from 58,000 SF with 6 trailer stalls to 68,000 SF
   with none.
10. **The looser draft values. Decided 2026-11-17: tighten all of them.**
   See "Tightened draft values" above.

11. **The structural grid (2026-12-04, `reviews/46`).** The planner's
   bays are 52, 54 or 56 ft along the dock wall with a 60 ft speed bay
   and 45 to 55 ft bays between, from a small reading of Georgia
   buildings. Two things are yours: (a) your prototypes' longest lengths,
   640 and 1,000 ft, are not whole bays of these widths, so the planner
   draws 624 and 988 ft at most; nor are your shortest, 400 and 600 ft,
   so it draws 416 and 616 ft at least. If your buildings use another
   bay (640 = 16 x 40, 1,000 = 20 x 50), say which and `BAYS_ALONG_FT`
   changes.
   (b) Your prototypes carry dock doors at 12 ft centres (`doorSp`); the
   planner now stands doors four to a bay, at 13 to 14 ft. The door
   count rarely changes (one per 5,000 SF binds first). (c) The depth
   list. Three depths on it rest on no building found (195, 310, 470
   ft), and four depths that were found are not on it (220 and 300 ft
   rear-load, 480 and 620 ft cross-dock). Say which depths you build.
   (d) The smallest building drawn is 224 x 160 ft (35,840 SF; it was
   240 x 160, 38,400 SF), so a very small or narrow parcel may now show
   a plan where it had none. Say if there is a size below which a
   building is not worth drawing.

The research spec listed further questions (court depth, door ratio,
gated courts, fire assumptions, the number of buildings per parcel,
driveway spacing rules). The defaults above stand until you decide them.
