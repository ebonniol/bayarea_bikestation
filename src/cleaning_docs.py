"""Generate schema-linked documentation from the validated build."""
import duckdb


def metadata(name):
    # definition, unit, source, null semantics, advance availability, potential role
    static = {
        "station_id": ("Original integer ID", "ID"),
        "station_name": ("Whitespace standardized name", "text"),
        "city": ("Whitespace standardized city", "text"),
        "latitude": ("Station latitude", "degrees north"),
        "longitude": ("Station longitude", "degrees east"),
        "dock_count": ("Static listed capacity", "docks"),
        "installation_date": ("Parsed installation day", "date"),
        "installation_day": ("Local date equals installation date", "flag"),
        "weather_zip": ("City lookup ZIP", "ZIP string"),
        "provisional_mapping": ("Weather assignment is provisional", "flag"),
        "hour_start": ("Inclusive wall-clock hour boundary", "local time"),
        "local_date": ("Calendar date of boundary", "date"),
        "hour_of_day": ("Hour extracted from boundary", "0–23"),
        "clock_status": ("Pacific clock candidate fold, gap or ordinary", "category"),
    }
    if name in static:
        source = ("crosswalk" if name in ("weather_zip","provisional_mapping") else
                  "grid" if name in ("hour_start","local_date","hour_of_day","clock_status") else "station")
        return *static[name], source, "unexpected", "Yes¹", "key or context"
    if name in ("arrivals","departures"):
        event = "destination and arrival" if name=="arrivals" else "origin and departure"
        return f"Recorded count by {event} hour, absent count becomes 0", "trips","trip","unexpected","No","observed target"
    if name in ("has_trip_records","trip_coverage_unknown","study_edge"):
        desc = {"has_trip_records":"At least one endpoint recorded",
                "trip_coverage_unknown":"No independent completeness log, always true",
                "study_edge":"First or last grid hour across network"}[name]
        return desc,"flag","trip/grid","unexpected","No","coverage review"
    snapshots = {
        "snapshot_at": ("Latest candidate at or before boundary","local time"),
        "snapshot_age_s": ("Boundary minus candidate time","seconds"),
        "snapshot_usable": ("Candidate within 120 s and both clocks ordinary","flag"),
        "opening_bikes": ("Bikes from usable candidate","bikes"),
        "opening_docks": ("Available docks from usable candidate","docks")
    }
    if name in snapshots:
        missing = ("unexpected" if name=="snapshot_usable" else
                   "unusable candidate" if name.startswith("opening") else "no prior reading")
        return *snapshots[name],"status",missing,"Boundary only²","initial state or quality"
    status = {
        "observations": ("Readings in hour, including zero count","readings"),
        "status_missing": ("No readings in hour","flag"),
        "reporting_ratio": ("Observations divided by nominal 60","ratio"),
        "gaps_over_120s": ("Intervals over 120 s ending in hour","intervals"),
        "max_gap_s": ("Longest consecutive interval ending in hour","seconds"),
        "first_at": ("Earliest reading within hour","local time"),
        "last_at": ("Latest reading within hour","local time"),
        "empty_count": ("Readings with zero bikes","readings"),
        "full_count": ("Readings with zero docks","readings"),
        "empty_share": ("Empty count divided by observations","fraction"),
        "full_share": ("Full count divided by observations","fraction"),
        "mismatch_count": ("Readings with effective capacity different from static","readings"),
        "capacity_mismatch": ("At least one mismatch in hour","flag")
    }
    for measure, label, unit in [("bikes","available bikes","bikes"),("docks","available docks","docks"),
                                 ("capacity","bikes plus available docks","slots")]:
        for op in ("first","last","min","max","avg"):
            status[op+"_"+measure] = (f"Hourly {op} of {label}",unit)
    if name in status:
        missing = ("unexpected" if name in ("observations","reporting_ratio","status_missing")
                   else "no interval" if name=="max_gap_s" else "no readings")
        return *status[name],"status",missing,"No","inventory outcome or quality"
    weather = {
        "events": ("Reported event text","text"), "cloud_cover": ("Reported cloud cover","0–8 scale"),
        "precipitation_raw": ("Original precipitation token","text"),
        "precipitation_inches": ("Parsed precipitation excluding T","inches"),
        "trace_precipitation": ("Raw token equals T","flag"),
        "wind_raw": ("Original wind direction","degrees"),
        "wind_dir_degrees": ("Direction retained in [0,360]","degrees"),
        "invalid_direction": ("Direction outside [0,360]","flag"),
        "range_warning": ("Other numeric bounds or ordering violation","flag"),
        "weather_row_missing": ("ZIP and date lookup failed","flag")
    }
    for measure, unit in [("temperature_f","°F"),("dew_point_f","°F"),("humidity","% assumed"),
                          ("sea_level_pressure_inches","inches Hg assumed"),("visibility_miles","miles"),
                          ("wind_speed_mph","mph"),("gust_speed_mph","mph")]:
        for op in ("min","mean","max"):
            weather[op+"_"+measure] = (op+" "+measure.replace("_"," "),unit)
    missing = {"precipitation_inches":"trace or missing", "wind_dir_degrees":"invalid or missing",
               "weather_row_missing":"unexpected", "range_warning":"unmatched day"}.get(name,"unreported or unmatched")
    label, unit = weather[name]
    return "Daily ZIP lookup · "+label,unit,"weather",missing,"No","retrospective context or quality"


def table(headers, rows):
    return "\n".join("| " + " | ".join(map(str,row)) + " |" for row in
                     [headers, ["---"]*len(headers), *rows])


def document(folder, timings):
    reports = folder.parent / "reports"
    reports.mkdir(exist_ok=True)
    db = duckdb.connect()
    db.execute("set threads=3;set memory_limit='1400MB'")
    files = []
    for path in sorted(folder.iterdir()):
        rel = db.read_parquet(str(path)) if path.suffix==".parquet" else db.read_csv(str(path))
        rel.create_view(path.stem)
        files.append([path.name,rel.count("*").fetchone()[0],len(rel.columns),path.stat().st_size])
    db.execute("create view d as select * from station_hour")
    schema = db.execute("describe d").fetchall()
    missing = db.execute("select "+",".join(f'count(*)-count("{r[0]}")' for r in schema)+" from d").fetchone()
    columns = [[name,typ,*metadata(name),nulls] for (name,typ,*_), nulls in zip(schema,missing)]
    (reports/"data_dictionary.md").write_text("""# Station-hour dictionary

One row per station and supplied clock label. All within-hour windows include the start and exclude the next boundary.
¹ Calendar and reference fields assume the station registry and mapping were available as of prediction. Historical revisions are unknown.
² No live ingestion timestamps exist. Boundary values require immediate delivery and are unavailable for earlier forecasts.
All other outcomes, coverage checks and daily weather are retrospective. Missing event text has unknown meaning.

""" + table(["Column","DuckDB type","Definition and method","Unit","Source","Null meaning",
             "Before hour?","Possible use","Null rows"],columns)+"\n", encoding="utf-8")
    def summary(query):
        result = db.execute(query)
        return table([x[0] for x in result.description], result.fetchall())

    n = db.execute("select count(*) from d").fetchone()[0]
    report = [f"""# Phase 2 cleaning and integration

## Executive summary

The historical grid contains **{n:,} rows and {len(schema)} columns**. All source records contributed.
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
| status | 71,984,434 | 4 | All readings summarized onto {n:,} eligible hours |
| weather | 3,665 | 24 | 3,665 unique ZIP-days |

### Stations

Trim and collapse whitespace, retain spelling, cast IDs and capacity to integers, check coordinates
and positive capacity, parse month/day/year. Installation date is a provisional lower bound.""",
    summary("select city,count(*) stations,sum(dock_count) docks from stations_clean group by city order by city"),
    """### Trips

Parse month/day/year and 24-hour hours and minutes. Keep both names alongside canonical station names,
subscription and original ZIP text. Group each endpoint independently by ID and its own truncated time,
then full join counts. No restriction to departure day. Duration is treated as seconds based on timestamp
agreement. Flag differences of at least 60 seconds given minute precision. Long means over 24 hours.
Flags overlap and round trips are legitimate observations.""",
    summary("""select countif(long_trip) long_trips,countif(duration_mismatch) discrepancies,
    countif(round_trip) round_trips,countif(origin_alias) origin_aliases,countif(destination_alias) destination_aliases,
    countif(long_trip or duration_mismatch or origin_alias or destination_alias) any_duration_or_name_flag,
    countif(zip_code is null) missing_zip from trips_clean"""),
    """### Clock and study boundaries

No offset or timezone field establishes the recording convention. Use naive wall labels and flag
possible Pacific transitions under [US rules](https://www.nist.gov/pml/time-and-frequency-division/popular-links/daylight-saving-time-dst).
Keep spring 02 and fall 01 labels, including any events. A fall bin may pool two physical hours.
No duplicate station instants were found. This cannot identify the fold or prove continuous service.
No UTC conversion or artificial second hour. Inspect actual transition evidence below.
Grid runs from the first observed trip endpoint or status hour through the last inclusive,
starting later for installations. No padding outside those hours. Boundary and installation-day
coverage can be partial. Do not infer retirement from a reporting gap.""",
    summary("""select hour_start,clock_status,count(*) stations,sum(observations) readings,
    sum(arrivals) arrivals,sum(departures) departures from d where clock_status<>'ordinary'
    group by 1,2 order by 1"""),
    """### Inventory and reporting

Normalize slash and hyphen separators, sort by station and instant in bounded station batches.
First and last are readings inside the hour. Opening uses an exact boundary reading or the most
recent earlier reading, up to 120 seconds old (two nominal cycles). Withhold values if either
clock label is ambiguous or skipped. Retain stale timestamps for review. Gap lengths use wall time
and belong to the hour of the later observation. Coverage ratio assumes 60 polls and is uncapped.
Means and shares weight readings equally. Empty and full shares cannot measure lost demand.
Redistribution, maintenance and outages may change inventory or effective capacity independently of trips.
Preserve bikes plus docks even where static capacity differs.""",
    summary("""select sum(observations) readings,sum(mismatch_count) mismatches,countif(capacity_mismatch) affected_hours,
    sum(gaps_over_120s) gaps,countif(status_missing) silent_hours,countif(snapshot_at is null) no_candidate,
    countif(snapshot_age_s>120) stale,countif(not snapshot_usable) unavailable_opening from d"""),
    """### Daily weather

The [California ZIP directory](https://www.unitedstateszipcodes.org/ca/) supports these city associations.
No instrument coordinates or historical site assignments were verified. Each station inherits its
city's provisional ZIP. Never use trip ZIP. Repeat the daily record as context only.
The [NWS convention](https://www.weather.gov/media/aly/COCORAHS/SettingUpYourGauge.pdf) supports interpreting
T as trace, without provider confirmation. Keep T and a flag with null numeric amount. Keep blank events unknown.
Retain raw direction and null values outside 0–360 degrees. Check min/mean/max ordering, humidity 0–100,
positive pressure, cloud scale 0–8 and nonnegative speeds, visibility and precipitation. Other warnings retain values.
Units follow headers with assumed scales identified in the dictionary.""",
    summary("select city,weather_zip,count(*) stations from station_weather_crosswalk group by 1,2 order by 1"),
    summary("""select countif(trace_precipitation) traces,countif(invalid_direction) invalid_direction,
    max(wind_raw) max_raw_degrees,countif(range_warning) other_warnings,countif(events is null) unknown_events,
    countif(precipitation_raw is null) absent_precipitation from weather_clean"""),
    f"""## Integration and coverage

Unique station-hour status grid → station ID (many to one) → flows on ID and hour (one to zero or one)
→ mapping by ID (many to one) → daily observations by mapped ZIP and local date (many to one).
Right keys checked before joining. Each left join preserved {n:,} rows. The validation suite
recomputed every endpoint count and checked opening inventory against adjacent hours.
Zero counts mean no matching recorded event. Trip feed completeness is unknown throughout.
Status silence is independent evidence of telemetry coverage only.""",
    summary("""select min(hour_start) first_hour,max(hour_start) last_hour,sum(arrivals) arrivals,
    sum(departures) departures,countif(not has_trip_records) no_events,
    countif(status_missing and has_trip_records) events_without_status,
    countif(weather_row_missing) unmatched_weather from d"""),
    """## Processing time and output sizes

Elapsed seconds per stage exclude checks in the separate validation suite and document generation.
The status step also constructs the eligible grid.""",
    table(["Step","Seconds"],timings.items()),table(["File","Rows","Columns","Bytes"],files),
    """## Phase 3 recommendations

Confirm feed conventions, weather provenance and operational dates. Review gaps and capacity changes
before interpreting recorded zeros. Evaluate sensitivity to snapshot tolerance and ambiguous hours.
Keep observed daily summaries and within-hour inventory out of advance prediction inputs.

## Station coverage

First and last readings bound observed telemetry only. Silent hours count eligible labels without a reading.""",
    summary("""select station_id,min(first_at) first_reading,max(last_at) last_reading,
    count(*) eligible_hours,countif(status_missing) silent_hours,countif(not snapshot_usable) missing_openings
    from d group by station_id order by station_id""")]
    (reports/"data_cleaning_report.md").write_text("\n\n".join(report)+"\n",encoding="utf-8")
    db.close()
