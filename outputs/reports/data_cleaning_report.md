# Phase 2 cleaning and integration

## Executive summary

The historical grid contains **1,208,880 rows and 78 columns**. All source records contributed.
Zero records removed or quarantined. No imputation of readings or weather. The pipeline stops on invalid
keys, malformed times, repeated station timestamps, negative inventory or invalid trip ordering.
Run `python src/02_run_cleaning_pipeline.py` from the root with requirements.txt installed.
Stages rebuild in a temporary directory, run the validation suite and publish on success.
Repeat checks with `python tests/test_data_cleaning.py`. See [field definitions and null counts](data_dictionary.md).

## Source reconciliation

| Source | Rows | Columns | Result |
|---|---:|---:|---|
| station | 70 | 7 | 70 IDs, 1,236 static docks |
| trip | 669,959 | 11 | 669,959 retained, one event per endpoint |
| status | 71,984,434 | 4 | All readings summarized onto 1,208,880 eligible hours |
| weather | 3,665 | 24 | 3,665 unique ZIP-days |

### Stations

Trim and collapse whitespace, retain spelling, cast IDs and capacity to integers, check coordinates
and positive capacity, parse month/day/year. Installation date is a provisional lower bound.

| city | stations | docks |
| --- | --- | --- |
| Mountain View | 7 | 117 |
| Palo Alto | 5 | 75 |
| Redwood City | 7 | 115 |
| San Francisco | 35 | 665 |
| San Jose | 16 | 264 |

### Trips

Parse month/day/year and 24-hour hours and minutes. Keep both names alongside canonical station names,
subscription and original ZIP text. Group each endpoint independently by ID and its own truncated time,
then full join counts. No restriction to departure day. Duration is treated as seconds based on timestamp
agreement. Flag differences of at least 60 seconds given minute precision. Long means over 24 hours.
Flags overlap and round trips are legitimate observations.

| long_trips | discrepancies | round_trips | origin_aliases | destination_aliases | any_duration_or_name_flag | missing_zip |
| --- | --- | --- | --- | --- | --- | --- |
| 296 | 15 | 23981 | 11342 | 12524 | 23229 | 6619 |

### Clock and study boundaries

No offset or timezone field establishes the recording convention. Use naive wall labels and flag
possible Pacific transitions under [US rules](https://www.nist.gov/pml/time-and-frequency-division/popular-links/daylight-saving-time-dst).
Keep spring 02 and fall 01 labels, including any events. A fall bin may pool two physical hours.
No duplicate station instants were found. This cannot identify the fold or prove continuous service.
No UTC conversion or artificial second hour. Inspect actual transition evidence below.
Grid runs from the first observed trip endpoint or status hour through the last inclusive,
starting later for installations. No padding outside those hours. Boundary and installation-day
coverage can be partial. Do not infer retirement from a reporting gap.

| hour_start | clock_status | stations | readings | arrivals | departures |
| --- | --- | --- | --- | --- | --- |
| 2013-11-03 01:00:00 | fold | 64 | 3776 | 4 | 4 |
| 2014-03-09 02:00:00 | gap | 69 | 0 | 0 | 0 |
| 2014-11-02 01:00:00 | fold | 70 | 4200 | 6 | 5 |
| 2015-03-08 02:00:00 | gap | 70 | 0 | 0 | 0 |

### Inventory and reporting

Normalize slash and hyphen separators, sort by station and instant in bounded station batches.
First and last are readings inside the hour. Opening uses an exact boundary reading or the most
recent earlier reading, up to 120 seconds old (two nominal cycles). Withhold values if either
clock label is ambiguous or skipped. Retain stale timestamps for review. Gap lengths use wall time
and belong to the hour of the later observation. Coverage ratio assumes 60 polls and is uncapped.
Means and shares weight readings equally. Empty and full shares cannot measure lost demand.
Redistribution, maintenance and outages may change inventory or effective capacity independently of trips.
Preserve bikes plus docks even where static capacity differs.

| readings | mismatches | affected_hours | gaps | silent_hours | no_candidate | stale | unavailable_opening |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 71984434 | 3403916.0 | 63008 | 25904.0 | 4046 | 315 | 5044 | 5766 |

### Daily weather

The [California ZIP directory](https://www.unitedstateszipcodes.org/ca/) supports these city associations.
No instrument coordinates or historical site assignments were verified. Each station inherits its
city's provisional ZIP. Never use trip ZIP. Repeat the daily record as context only.
The [NWS convention](https://www.weather.gov/media/aly/COCORAHS/SettingUpYourGauge.pdf) supports interpreting
T as trace, without provider confirmation. Keep T and a flag with null numeric amount. Keep blank events unknown.
Retain raw direction and null values outside 0–360 degrees. Check min/mean/max ordering, humidity 0–100,
positive pressure, cloud scale 0–8 and nonnegative speeds, visibility and precipitation. Other warnings retain values.
Units follow headers with assumed scales identified in the dictionary.

| city | weather_zip | stations |
| --- | --- | --- |
| Mountain View | 94041 | 7 |
| Palo Alto | 94301 | 5 |
| Redwood City | 94063 | 7 |
| San Francisco | 94107 | 35 |
| San Jose | 95113 | 16 |

| traces | invalid_direction | max_raw_degrees | other_warnings | unknown_events | absent_precipitation |
| --- | --- | --- | --- | --- | --- |
| 143 | 1 | 2772.0 | 2 | 3143 | 1 |

## Integration and coverage

Unique station-hour status grid → station ID (many to one) → flows on ID and hour (one to zero or one)
→ mapping by ID (many to one) → daily observations by mapped ZIP and local date (many to one).
Right keys checked before joining. Each left join preserved 1,208,880 rows. The validation suite
recomputed every endpoint count and checked opening inventory against adjacent hours.
Zero counts mean no matching recorded event. Trip feed completeness is unknown throughout.
Status silence is independent evidence of telemetry coverage only.

| first_hour | last_hour | arrivals | departures | no_events | events_without_status | unmatched_weather |
| --- | --- | --- | --- | --- | --- | --- |
| 2013-08-29 09:00:00 | 2015-08-31 23:00:00 | 669959 | 669959 | 811285 | 819 | 0 |

## Processing time and output sizes

Elapsed seconds per stage exclude checks in the separate validation suite and document generation.
The status step also constructs the eligible grid.

| Step | Seconds |
| --- | --- |
| 02a_clean_stations | 0.31 |
| 02b_clean_trips | 1.8 |
| 02c_clean_status | 25.44 |
| 02d_clean_weather | 0.63 |
| 02e_build_station_hour_dataset | 2.98 |

| File | Rows | Columns | Bytes |
| --- | --- | --- | --- |
| hourly_station_status.parquet | 1208880 | 33 | 19667354 |
| hourly_trip_flows.parquet | 397595 | 4 | 1188450 |
| station_hour.parquet | 1208880 | 78 | 20654428 |
| station_weather_crosswalk.csv | 70 | 4 | 1893 |
| stations_clean.parquet | 70 | 7 | 3635 |
| trips_clean.parquet | 669959 | 20 | 11123315 |
| weather_clean.parquet | 3665 | 29 | 75208 |

## Phase 3 recommendations

Confirm feed conventions, weather provenance and operational dates. Review gaps and capacity changes
before interpreting recorded zeros. Evaluate sensitivity to snapshot tolerance and ambiguous hours.
Keep observed daily summaries and within-hour inventory out of advance prediction inputs.

## Station coverage

First and last readings bound observed telemetry only. Silent hours count eligible labels without a reading.

| station_id | first_reading | last_reading | eligible_hours | silent_hours | missing_openings |
| --- | --- | --- | --- | --- | --- |
| 2 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 56 | 82 |
| 3 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 4 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 5 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 6 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 7 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 8 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 61 | 88 |
| 9 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 10 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 11 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 12 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 13 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 14 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 16 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 21 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 22 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 23 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 24 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 55 | 81 |
| 25 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 26 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 27 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 28 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 29 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 30 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 31 | 2013-12-31 08:48:02 | 2015-08-31 23:59:02 | 14616 | 58 | 76 |
| 32 | 2013-12-31 06:21:03 | 2015-08-31 23:59:02 | 14616 | 56 | 74 |
| 33 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 34 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 35 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 36 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 37 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 38 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 39 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 55 | 81 |
| 41 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 42 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 45 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 46 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 47 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 48 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 49 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 50 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 55 | 81 |
| 51 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 99 | 125 |
| 54 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 55 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 69 | 95 |
| 56 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 57 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 58 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 87 | 113 |
| 59 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 60 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 61 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 62 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 86 | 112 |
| 63 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 131 | 159 |
| 64 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 65 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 66 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 67 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 68 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 69 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 70 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 71 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 72 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 73 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 158 | 185 |
| 74 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 75 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 76 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 77 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | 17583 | 53 | 78 |
| 80 | 2013-12-31 10:29:03 | 2015-08-31 23:59:02 | 14616 | 60 | 78 |
| 82 | 2014-01-22 05:21:02 | 2015-08-31 23:59:02 | 14088 | 55 | 73 |
| 83 | 2014-02-20 12:24:02 | 2015-08-31 23:59:02 | 13392 | 62 | 80 |
| 84 | 2014-04-09 12:33:03 | 2015-08-31 23:59:02 | 12240 | 34 | 49 |
