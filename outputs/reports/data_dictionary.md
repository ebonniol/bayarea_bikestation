# Station-hour dictionary

One row per station and supplied clock label. All within-hour windows include the start and exclude the next boundary.
¹ Calendar and reference fields assume the station registry and mapping were available as of prediction. Historical revisions are unknown.
² No live ingestion timestamps exist. Boundary values require immediate delivery and are unavailable for earlier forecasts.
All other outcomes, coverage checks and daily weather are retrospective. Missing event text has unknown meaning.

| Column | DuckDB type | Definition and method | Unit | Source | Null meaning | Before hour? | Possible use | Null rows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| station_id | INTEGER | Original integer ID | ID | station | unexpected | Yes¹ | key or context | 0 |
| hour_start | TIMESTAMP | Inclusive wall-clock hour boundary | local time | grid | unexpected | Yes¹ | key or context | 0 |
| gaps_over_120s | DOUBLE | Intervals over 120 s ending in hour | intervals | status | no readings | No | inventory outcome or quality | 4046 |
| max_gap_s | BIGINT | Longest consecutive interval ending in hour | seconds | status | no interval | No | inventory outcome or quality | 4046 |
| first_at | TIMESTAMP | Earliest reading within hour | local time | status | no readings | No | inventory outcome or quality | 4046 |
| last_at | TIMESTAMP | Latest reading within hour | local time | status | no readings | No | inventory outcome or quality | 4046 |
| first_bikes | SMALLINT | Hourly first of available bikes | bikes | status | no readings | No | inventory outcome or quality | 4046 |
| last_bikes | SMALLINT | Hourly last of available bikes | bikes | status | no readings | No | inventory outcome or quality | 4046 |
| first_docks | SMALLINT | Hourly first of available docks | docks | status | no readings | No | inventory outcome or quality | 4046 |
| last_docks | SMALLINT | Hourly last of available docks | docks | status | no readings | No | inventory outcome or quality | 4046 |
| min_bikes | SMALLINT | Hourly min of available bikes | bikes | status | no readings | No | inventory outcome or quality | 4046 |
| max_bikes | SMALLINT | Hourly max of available bikes | bikes | status | no readings | No | inventory outcome or quality | 4046 |
| avg_bikes | DOUBLE | Hourly avg of available bikes | bikes | status | no readings | No | inventory outcome or quality | 4046 |
| min_docks | SMALLINT | Hourly min of available docks | docks | status | no readings | No | inventory outcome or quality | 4046 |
| max_docks | SMALLINT | Hourly max of available docks | docks | status | no readings | No | inventory outcome or quality | 4046 |
| avg_docks | DOUBLE | Hourly avg of available docks | docks | status | no readings | No | inventory outcome or quality | 4046 |
| min_capacity | SMALLINT | Hourly min of bikes plus available docks | slots | status | no readings | No | inventory outcome or quality | 4046 |
| max_capacity | SMALLINT | Hourly max of bikes plus available docks | slots | status | no readings | No | inventory outcome or quality | 4046 |
| avg_capacity | DOUBLE | Hourly avg of bikes plus available docks | slots | status | no readings | No | inventory outcome or quality | 4046 |
| empty_count | DOUBLE | Readings with zero bikes | readings | status | no readings | No | inventory outcome or quality | 4046 |
| full_count | DOUBLE | Readings with zero docks | readings | status | no readings | No | inventory outcome or quality | 4046 |
| mismatch_count | DOUBLE | Readings with effective capacity different from static | readings | status | no readings | No | inventory outcome or quality | 4046 |
| observations | BIGINT | Readings in hour, including zero count | readings | status | unexpected | No | inventory outcome or quality | 0 |
| snapshot_at | TIMESTAMP | Latest candidate at or before boundary | local time | status | no prior reading | Boundary only² | initial state or quality | 315 |
| snapshot_age_s | BIGINT | Boundary minus candidate time | seconds | status | no prior reading | Boundary only² | initial state or quality | 315 |
| clock_status | VARCHAR | Pacific clock candidate fold, gap or ordinary | category | grid | unexpected | Yes¹ | key or context | 0 |
| snapshot_usable | BOOLEAN | Candidate within 120 s and both clocks ordinary | flag | status | unexpected | Boundary only² | initial state or quality | 0 |
| opening_bikes | SMALLINT | Bikes from usable candidate | bikes | status | unusable candidate | Boundary only² | initial state or quality | 5766 |
| opening_docks | SMALLINT | Available docks from usable candidate | docks | status | unusable candidate | Boundary only² | initial state or quality | 5766 |
| empty_share | DOUBLE | Empty count divided by observations | fraction | status | no readings | No | inventory outcome or quality | 4046 |
| full_share | DOUBLE | Full count divided by observations | fraction | status | no readings | No | inventory outcome or quality | 4046 |
| capacity_mismatch | BOOLEAN | At least one mismatch in hour | flag | status | no readings | No | inventory outcome or quality | 4046 |
| reporting_ratio | DOUBLE | Observations divided by nominal 60 | ratio | status | unexpected | No | inventory outcome or quality | 0 |
| local_date | DATE | Calendar date of boundary | date | grid | unexpected | Yes¹ | key or context | 0 |
| hour_of_day | BIGINT | Hour extracted from boundary | 0–23 | grid | unexpected | Yes¹ | key or context | 0 |
| study_edge | BOOLEAN | First or last grid hour across network | flag | trip/grid | unexpected | No | coverage review | 0 |
| station_name | VARCHAR | Whitespace standardized name | text | station | unexpected | Yes¹ | key or context | 0 |
| city | VARCHAR | Whitespace standardized city | text | station | unexpected | Yes¹ | key or context | 0 |
| latitude | DOUBLE | Station latitude | degrees north | station | unexpected | Yes¹ | key or context | 0 |
| longitude | DOUBLE | Station longitude | degrees east | station | unexpected | Yes¹ | key or context | 0 |
| dock_count | INTEGER | Static listed capacity | docks | station | unexpected | Yes¹ | key or context | 0 |
| installation_date | DATE | Parsed installation day | date | station | unexpected | Yes¹ | key or context | 0 |
| arrivals | BIGINT | Recorded count by destination and arrival hour, absent count becomes 0 | trips | trip | unexpected | No | observed target | 0 |
| departures | BIGINT | Recorded count by origin and departure hour, absent count becomes 0 | trips | trip | unexpected | No | observed target | 0 |
| weather_zip | VARCHAR | City lookup ZIP | ZIP string | crosswalk | unexpected | Yes¹ | key or context | 0 |
| provisional_mapping | BOOLEAN | Weather assignment is provisional | flag | crosswalk | unexpected | Yes¹ | key or context | 0 |
| max_temperature_f | DOUBLE | Daily ZIP lookup · max temperature f | °F | weather | unreported or unmatched | No | retrospective context or quality | 624 |
| mean_temperature_f | DOUBLE | Daily ZIP lookup · mean temperature f | °F | weather | unreported or unmatched | No | retrospective context or quality | 624 |
| min_temperature_f | DOUBLE | Daily ZIP lookup · min temperature f | °F | weather | unreported or unmatched | No | retrospective context or quality | 624 |
| max_dew_point_f | DOUBLE | Daily ZIP lookup · max dew point f | °F | weather | unreported or unmatched | No | retrospective context or quality | 6624 |
| mean_dew_point_f | DOUBLE | Daily ZIP lookup · mean dew point f | °F | weather | unreported or unmatched | No | retrospective context or quality | 6624 |
| min_dew_point_f | DOUBLE | Daily ZIP lookup · min dew point f | °F | weather | unreported or unmatched | No | retrospective context or quality | 6624 |
| max_humidity | DOUBLE | Daily ZIP lookup · max humidity | % assumed | weather | unreported or unmatched | No | retrospective context or quality | 6624 |
| mean_humidity | DOUBLE | Daily ZIP lookup · mean humidity | % assumed | weather | unreported or unmatched | No | retrospective context or quality | 6624 |
| min_humidity | DOUBLE | Daily ZIP lookup · min humidity | % assumed | weather | unreported or unmatched | No | retrospective context or quality | 6624 |
| max_sea_level_pressure_inches | DOUBLE | Daily ZIP lookup · max sea level pressure inches | inches Hg assumed | weather | unreported or unmatched | No | retrospective context or quality | 120 |
| mean_sea_level_pressure_inches | DOUBLE | Daily ZIP lookup · mean sea level pressure inches | inches Hg assumed | weather | unreported or unmatched | No | retrospective context or quality | 120 |
| min_sea_level_pressure_inches | DOUBLE | Daily ZIP lookup · min sea level pressure inches | inches Hg assumed | weather | unreported or unmatched | No | retrospective context or quality | 120 |
| max_visibility_miles | DOUBLE | Daily ZIP lookup · max visibility miles | miles | weather | unreported or unmatched | No | retrospective context or quality | 1560 |
| mean_visibility_miles | DOUBLE | Daily ZIP lookup · mean visibility miles | miles | weather | unreported or unmatched | No | retrospective context or quality | 1560 |
| min_visibility_miles | DOUBLE | Daily ZIP lookup · min visibility miles | miles | weather | unreported or unmatched | No | retrospective context or quality | 1560 |
| max_wind_speed_mph | DOUBLE | Daily ZIP lookup · max wind speed mph | mph | weather | unreported or unmatched | No | retrospective context or quality | 120 |
| mean_wind_speed_mph | DOUBLE | Daily ZIP lookup · mean wind speed mph | mph | weather | unreported or unmatched | No | retrospective context or quality | 120 |
| max_gust_speed_mph | DOUBLE | Daily ZIP lookup · max gust speed mph | mph | weather | unreported or unmatched | No | retrospective context or quality | 137352 |
| cloud_cover | DOUBLE | Daily ZIP lookup · Reported cloud cover | 0–8 scale | weather | unreported or unmatched | No | retrospective context or quality | 120 |
| events | VARCHAR | Daily ZIP lookup · Reported event text | text | weather | unreported or unmatched | No | retrospective context or quality | 1000176 |
| precipitation_raw | VARCHAR | Daily ZIP lookup · Original precipitation token | text | weather | unreported or unmatched | No | retrospective context or quality | 120 |
| wind_raw | DOUBLE | Daily ZIP lookup · Original wind direction | degrees | weather | unreported or unmatched | No | retrospective context or quality | 120 |
| trace_precipitation | BOOLEAN | Daily ZIP lookup · Raw token equals T | flag | weather | unreported or unmatched | No | retrospective context or quality | 120 |
| precipitation_inches | DOUBLE | Daily ZIP lookup · Parsed precipitation excluding T | inches | weather | trace or missing | No | retrospective context or quality | 78984 |
| invalid_direction | BOOLEAN | Daily ZIP lookup · Direction outside [0,360] | flag | weather | unreported or unmatched | No | retrospective context or quality | 120 |
| wind_dir_degrees | DOUBLE | Daily ZIP lookup · Direction retained in [0,360] | degrees | weather | invalid or missing | No | retrospective context or quality | 264 |
| range_warning | BOOLEAN | Daily ZIP lookup · Other numeric bounds or ordering violation | flag | weather | unmatched day | No | retrospective context or quality | 0 |
| has_trip_records | BOOLEAN | At least one endpoint recorded | flag | trip/grid | unexpected | No | coverage review | 0 |
| status_missing | BOOLEAN | No readings in hour | flag | status | unexpected | No | inventory outcome or quality | 0 |
| weather_row_missing | BOOLEAN | Daily ZIP lookup · ZIP and date lookup failed | flag | weather | unexpected | No | retrospective context or quality | 0 |
| installation_day | BOOLEAN | Local date equals installation date | flag | station | unexpected | Yes¹ | key or context | 0 |
| trip_coverage_unknown | BOOLEAN | No independent completeness log, always true | flag | trip/grid | unexpected | No | coverage review | 0 |
