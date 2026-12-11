# NH-65 hospital dataset and "nearest ED is not capable" fact (Day 2)

Run order (Python 3, standard library only; Overpass results and OSRM answers are cached in `cache/`, which is not meant for the report):

    python nh65_segment.py   # centreline, 1 km samples, OSM hospital candidates within 20 km
    python nh65_build.py     # merges nh65_curated.csv into ../../data/hospitals_nh65.csv, computes tier
    python nh65_gap.py       # OSRM table + headline numbers

## Segment
Start: NH-65 / Outer Ring Road junction at Pedda Amberpet, 17.3176 N 78.6568 E (km 0). End: km 150 at 17.0137 N 79.9310 E, about 5 km short of Kodad (Kodad is at about km 155.6 along the carriageway). Length 150 km (M = 150 sample points, km 0 to 149, one per km, on the Hyderabad to Vijayawada carriageway). Why: it ends where the 150 km upper bound of the brief is reached, and contains Choutuppal, Narketpally, Nakrekal (new trauma centre) and Suryapet. Geometry: OSM `highway=trunk`, `ref=NH 65`, one-way ways heading east, shortest path by Dijkstra, resampled every 1 km. OSM snapshot used: Overpass `timestamp_osm_base` 2026-12-11.

## Hospital list
- PM-JAY / Aarogyasri empanelled list: not obtained within the 20 minute time-box. The NHA locator is an interactive form (pmjay.gov.in returned 404/no response to scripted requests), the Aarogyasri site did not respond, and the Suryapet district page names only 5 hospitals for dialysis. Decision: use OpenStreetMap. `pmjay_empanelled` is `unknown` except two values taken from an aggregator extract (flagged in notes).
- OSM query: `amenity=hospital`, `healthcare=hospital`, and clinic/doctors/nursing_home with `emergency=yes`, inside a bounding box, then kept if within 20 km of the centreline (straight line). 496 candidates plus the new Nakrekal hospital (not in OSM) = 497 rows. Many are clinics, eye, dental or maternity units and some are duplicates; they are kept and marked unverified rather than filtered by guesswork.
- Capability fields come only from pages listed in `nh65_curated.csv` (8 hospitals researched). Everything else is `unverified`.

## Tier rule (docs/problem.md 2.3, T1 unused)
Computed in `nh65_build.py`, never hand-entered. T0 only if `ed_24x7=no`. T2 only if ED, surgeon, orthopaedic surgeon, anaesthetist, OT, CT and ICU with ventilator are all `yes` and blood is bank or storage. T3 needs ED yes, `t3_basics_24x7=yes` and a T2 field confirmed `no`. Otherwise `unverified`. A listed department is not treated as 24x7 cover.

## Headline computation
Per sample point, OSRM `table` (public demo server, car profile, free-flow, about 4 chunked requests) gives drive minutes from the point to each hospital with `ed_24x7=yes` plus Nakrekal. Nearest ED = least minutes. Gap = nearest ED is not T2+. Version B sets Nakrekal to ED yes and capable; the sensitivity counts every confirmed-ED hospital as capable.

## Assumptions and limits
- No traffic or ambulance speed correction; ETAs are optimistic free-flow car times (principle 2).
- Points sit on the eastbound carriageway and are snapped by OSRM to it; crashes on the westbound carriageway, and U-turn detours, are not modelled.
- Only hospitals with a confirmed 24x7 ED count as EDs, so the answer depends on audit coverage, not only on geography. Hospitals such as Narketpally KIMS probably have an ED but are not counted because no 24x7 source was read.
- OSM coverage is patchy on small facilities; the 20 km pool may miss hospitals (for example Apollo Miryalaguda was not in the OSM pool).
