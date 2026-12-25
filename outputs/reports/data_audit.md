# Bay Area bike share | Phase 1 audit

Run `python src/01_data_audit.py` with requirements.txt installed. Allow several GB of temporary disk space. Full scans, no estimates. Counts exclude headers. Empty fields count as missing. Distinct counts exclude nulls. Duplicate counts are excess complete rows after type inference. Means, sample SD and percentages are rounded. Times are naive as supplied. Examples are the first two source rows, not a random sample.

## station.csv

5,647 bytes · 70 rows × 7 columns

| Column | Type | Missing | % | Distinct | Min | Max | Mean | SD | Example1 | Example2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| id | BIGINT | 0 | 0 | 70 | 2 | 84 | 43 | 24.166 | 2 | 3 |
| name | VARCHAR | 0 | 0 | 70 | — | — | — | — | San Jose Diridon Caltrain Station | San Jose Civic Center |
| lat | DOUBLE | 0 | 0 | 70 | 37.33 | 37.805 | 37.59 | 0.20347 | 37.33 | 37.331 |
| long | DOUBLE | 0 | 0 | 70 | -122.42 | -121.88 | -122.22 | 0.20945 | -121.9 | -121.89 |
| dock_count | BIGINT | 0 | 0 | 6 | 11 | 27 | 17.657 | 4.0104 | 27 | 15 |
| city | VARCHAR | 0 | 0 | 5 | — | — | — | — | San Jose | San Jose |
| installation_date | DATE | 0 | 0 | 17 | 2013-08-05 | 2014-04-09 | — | — | 2013-08-06 | 2013-08-05 |

Duplicate rows: 0.

## trip.csv

80,208,848 bytes · 669,959 rows × 11 columns

| Column | Type | Missing | % | Distinct | Min | Max | Mean | SD | Example1 | Example2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| id | BIGINT | 0 | 0 | 669959 | 4069 | 913460 | 4.6038e+05 | 2.6458e+05 | 4576 | 4607 |
| duration | BIGINT | 0 | 0 | 16129 | 60 | 17270400 | 1107.9 | 22255 | 63 | 70 |
| start_date | TIMESTAMP | 0 | 0 | 361559 | 2013-08-29 09:08:00 | 2015-08-31 23:26:00 | — | — | 2013-08-29 14:13:00 | 2013-08-29 14:42:00 |
| start_station_name | VARCHAR | 0 | 0 | 74 | — | — | — | — | South Van Ness at Market | San Jose City Hall |
| start_station_id | BIGINT | 0 | 0 | 70 | 2 | 84 | 57.852 | 17.112 | 66 | 10 |
| end_date | TIMESTAMP | 0 | 0 | 357757 | 2013-08-29 09:11:00 | 2015-08-31 23:39:00 | — | — | 2013-08-29 14:14:00 | 2013-08-29 14:43:00 |
| end_station_name | VARCHAR | 0 | 0 | 74 | — | — | — | — | South Van Ness at Market | San Jose City Hall |
| end_station_id | BIGINT | 0 | 0 | 70 | 2 | 84 | 57.837 | 17.2 | 66 | 10 |
| bike_id | BIGINT | 0 | 0 | 700 | 9 | 878 | 427.59 | 153.45 | 520 | 661 |
| subscription_type | VARCHAR | 0 | 0 | 2 | — | — | — | — | Subscriber | Subscriber |
| zip_code | VARCHAR | 6619 | 0.98797 | 7439 | — | — | — | — | 94127 | 95138 |

Duplicate rows: 0.

## weather.csv

438,063 bytes · 3,665 rows × 24 columns

| Column | Type | Missing | % | Distinct | Min | Max | Mean | SD | Example1 | Example2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| date | DATE | 0 | 0 | 733 | 2013-08-29 | 2015-08-31 | — | — | 2013-08-29 | 2013-08-30 |
| max_temperature_f | DOUBLE | 4 | 0.10914 | 55 | 44 | 102 | 70.581 | 8.3856 | 74 | 78 |
| mean_temperature_f | DOUBLE | 4 | 0.10914 | 46 | 38 | 84 | 61.349 | 7.2344 | 68 | 69 |
| min_temperature_f | DOUBLE | 4 | 0.10914 | 45 | 25 | 75 | 51.947 | 7.4414 | 61 | 60 |
| max_dew_point_f | DOUBLE | 54 | 1.4734 | 45 | 20 | 68 | 53.15 | 6.8854 | 61 | 61 |
| mean_dew_point_f | DOUBLE | 54 | 1.4734 | 51 | 13 | 65 | 48.795 | 7.8223 | 58 | 58 |
| min_dew_point_f | DOUBLE | 54 | 1.4734 | 56 | 2 | 63 | 44.307 | 9.3554 | 56 | 56 |
| max_humidity | DOUBLE | 54 | 1.4734 | 60 | 24 | 100 | 85.447 | 9.227 | 93 | 90 |
| mean_humidity | DOUBLE | 54 | 1.4734 | 72 | 24 | 96 | 67.257 | 10.946 | 75 | 70 |
| min_humidity | DOUBLE | 54 | 1.4734 | 77 | 4 | 93 | 46.458 | 14.435 | 57 | 50 |
| max_sea_level_pressure_inches | DOUBLE | 1 | 0.027285 | 82 | 29.5 | 30.65 | 30.075 | 0.13449 | 30.07 | 30.05 |
| mean_sea_level_pressure_inches | DOUBLE | 1 | 0.027285 | 80 | 29.43 | 30.41 | 30.022 | 0.1308 | 30.02 | 30 |
| min_sea_level_pressure_inches | DOUBLE | 1 | 0.027285 | 89 | 28.98 | 30.37 | 29.966 | 0.13348 | 29.97 | 29.93 |
| max_visibility_miles | DOUBLE | 13 | 0.35471 | 11 | 5 | 20 | 10.555 | 2.1938 | 10 | 10 |
| mean_visibility_miles | DOUBLE | 13 | 0.35471 | 17 | 4 | 20 | 9.822 | 1.4699 | 10 | 10 |
| min_visibility_miles | DOUBLE | 13 | 0.35471 | 13 | 0 | 20 | 8.2297 | 2.8621 | 10 | 7 |
| max_wind_Speed_mph | DOUBLE | 1 | 0.027285 | 49 | 0 | 128 | 16.398 | 7.7876 | 23 | 29 |
| mean_wind_speed_mph | DOUBLE | 1 | 0.027285 | 24 | 0 | 23 | 5.9621 | 3.3406 | 11 | 13 |
| max_gust_speed_mph | DOUBLE | 899 | 24.529 | 45 | 6 | 114 | 22.299 | 9.6188 | 28 | 35 |
| precipitation_inches | VARCHAR | 1 | 0.027285 | 85 | — | — | — | — | 0 | 0 |
| cloud_cover | DOUBLE | 1 | 0.027285 | 9 | 0 | 8 | 2.7844 | 2.2764 | 4 | 2 |
| events | VARCHAR | 3143 | 85.757 | 5 | — | — | — | — | — | — |
| wind_dir_degrees | DOUBLE | 1 | 0.027285 | 330 | 0 | 2772 | 266.61 | 102.05 | 286 | 291 |
| zip_code | BIGINT | 0 | 0 | 5 | 94041 | 95113 | 94325 | 404.62 | 94107 | 94107 |

Duplicate rows: 0.

## status.csv

1,989,696,383 bytes · 71,984,434 rows × 4 columns

### Raw time separators before strict timestamp conversion

| separator | observations |
| --- | --- |
| - | 54989832 |
| / | 16994602 |

| Column | Type | Missing | % | Distinct | Min | Max | Mean | SD | Example1 | Example2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| station_id | BIGINT | 0 | 0 | 70 | 2 | 84 | 42.531 | 23.761 | 2 | 2 |
| bikes_available | BIGINT | 0 | 0 | 28 | 0 | 27 | 8.3948 | 3.9936 | 2 | 2 |
| docks_available | BIGINT | 0 | 0 | 28 | 0 | 27 | 9.2847 | 4.1754 | 25 | 25 |
| time | TIMESTAMP | 0 | 0 | 1047143 | 2013-08-29 12:06:01 | 2015-08-31 23:59:02 | — | — | 2013-08-29 12:06:01 | 2013-08-29 12:07:01 |

### Successive observations within station, ordered by time and inventory

| duplicate_rows | repeated_station_times | intervals | exactly_60s | within_5s | over_2min | longest_s |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | 71984364 | 40426120 | 71703663 | 25904 | 2.061e+05 |

## Within-file checks

### Station footprint and installed docks

| city | stations | south | north | west | east | smallest | largest | docks | invalid |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mountain View | 7 | 37.386 | 37.407 | -122.11 | -122.07 | 11 | 23 | 117 | 0 |
| Palo Alto | 5 | 37.426 | 37.449 | -122.16 | -122.14 | 11 | 23 | 75 | 0 |
| Redwood City | 7 | 37.482 | 37.491 | -122.24 | -122.2 | 15 | 25 | 115 | 0 |
| San Francisco | 35 | 37.771 | 37.805 | -122.42 | -122.39 | 15 | 27 | 665 | 0 |
| San Jose | 16 | 37.33 | 37.353 | -121.91 | -121.88 | 11 | 27 | 264 | 0 |

### Trip duration tested as seconds against minute-resolution times

| nonpositive | over_day | median_s | reversed | same_minute | discrepancy_ge_60s | round_trips |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 296 | 517 | 0 | 0 | 15 | 23981 |

### Weather cadence by ZIP

| zip_code | first_day | last_day | observations | extra_dates | missing_days |
| --- | --- | --- | --- | --- | --- |
| 94041 | 2013-08-29 | 2015-08-31 | 733 | 0 | 0 |
| 94063 | 2013-08-29 | 2015-08-31 | 733 | 0 | 0 |
| 94107 | 2013-08-29 | 2015-08-31 | 733 | 0 | 0 |
| 94301 | 2013-08-29 | 2015-08-31 | 733 | 0 | 0 |
| 95113 | 2013-08-29 | 2015-08-31 | 733 | 0 | 0 |

### Non-numeric precipitation tokens

| token | occurrences |
| --- | --- |
| T | 143 |

### Weather range flags

| unordered_temp | humidity_outside_0_100 | invalid_direction |
| --- | --- | --- |
| 0 | 0 | 1 |

Headers indicate °F, inches for pressure and precipitation, miles for visibility, mph for wind and degrees for direction. Confirm humidity scale, cloud scale, whether T means trace and whether blank events mean no event. Numeric ZIP codes are identifiers. Preserve formatting in future imports.

## Relationship checks

### Status versus static station capacity

| unmatched | negative | before_install | below | equal_capacity | above | affected_stations | empty | no_docks |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | 0 | 2386349 | 68580518 | 1017567 | 70 | 529004 | 326679 |

### Trip start versus station and status coverage

| unmatched_station | different_name | before_install | outside_status_span | no_weather_day |
| --- | --- | --- | --- | --- |
| 0 | 11342 | 0 | 85 | 0 |

### Trip end versus station and status coverage

| unmatched_station | different_name | before_install | outside_status_span | no_weather_day |
| --- | --- | --- | --- | --- |
| 0 | 12524 | 0 | 57 | 0 |

### Weather join diagnostics for departures

| trips | date_only_left_rows | unmatched_date_and_trip_zip |
| --- | --- | --- |
| 669959 | 3349795 | 574660 |

## Integration proposal

Use station.id as the dimension key. Reference it many-to-one from status.station_id and
both trip endpoints separately. Prefer IDs over names and investigate aliases. Test trip.id
as the event key and (station_id, time) as the snapshot key before aggregation. Inspect any
repeated local times for daylight saving or conflicting observations. Installation dates
are provisional service boundaries. Inventory discrepancies could reflect disabled docks
or changing capacity. Do not force totals to match static capacity.

Count departures by origin and start hour and arrivals by destination and end hour.
Reconcile each total to all trips, including arrivals beyond the departure window.
Build a service-aware station-hour grid only after resolving coverage. Distinguish zero
trips from missing reporting. Attach one as-of inventory snapshot per station-hour with
a freshness flag. Span checks above do not establish continuous coverage. Joining raw
events to snapshots within an hour multiplies records, as does pairing individual
arrivals and departures. Require one-to-one hourly joins and check row counts.

Station has coordinates and city but no ZIP. Weather has ZIP but no coordinates.
Validate a station-to-weather crosswalk using documented observation locations and
station geography. Trip ZIP meaning is unverified. Neither equal counts of cities and
ZIPs nor trip ZIP matches establish proximity. Require one weather row per mapped ZIP
and local date for a many-to-one join. Verify time zone and daylight saving conventions.
Daily observations cannot represent hourly variation or forecasts available in advance.

## Historical notebook review

Static review of notebook source only. No cells were run.

- data_clean.ipynb derives departure day, coerces both ZIP fields to nullable integers
  and left joins on day and ZIP. Coercion can erase formatting or invalid tokens.
- sfbayarea.ipynb selects first hourly status, attaches station metadata, joins weather
  by departure date alone and applies duration IQR fences for exploration. The modeling
  section loads a separate station-weather-count CSV and drops incomplete rows.
  Its construction needs independent verification.
- Separate num_in and num_out regressions use station indicators, weekday, month,
  hour and retained weather fields. Models include linear regression, random forest,
  histogram gradient boosting and a neural network (MLP). Shuffled 80/20 splits mix
  past and future. Use chronological evaluation and forecast-time inputs in a later phase.
- The hourly simulation starts each station at six bikes, adds predicted arrivals,
  subtracts departures, records negative balance as need and carries forward inventory
  floored at zero. It omits upper capacity and can hide within-hour shortages.
  Reuse the separate flow targets and hourly carry-forward concept after validating
  initial inventory, timing and full-station behavior.

## Geographic visualization

[Open the historical station network map](station_network_map.html) to explore the 2013–2015 network. Select a city name to zoom in or use the checkboxes to compare service areas. Circle area represents static docking capacity from station.csv, not bicycle availability. The map uses online basemaps and libraries.
