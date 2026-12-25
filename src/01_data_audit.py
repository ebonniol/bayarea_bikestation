"""Read-only Phase 1 audit. Run from any directory."""
from pathlib import Path
import tempfile
import atexit
import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
scratch = tempfile.TemporaryDirectory(dir=OUT)
db = duckdb.connect(str(Path(scratch.name) / "audit.db"))
atexit.register(db.close)
db.execute("set threads=4; set memory_limit='1500MB'; set preserve_insertion_order=false")
report = ["# Bay Area bike share | Phase 1 audit",
          "Run `python src/01_data_audit.py` with requirements.txt installed. Allow several GB of temporary disk space. "
          "Full scans, no estimates. Counts exclude headers. Empty fields count as missing. "
          "Distinct counts exclude nulls. Duplicate counts are excess complete rows after type inference. "
          "Means, sample SD and percentages are rounded. Times are naive as supplied. "
          "Examples are the first two source rows, not a random sample."]

def query(sql):
    return db.execute(sql).fetchall()

def table(headers, rows):
    def fmt(x):
        if isinstance(x, float):
            return f"{x:.5g}"
        return str(x).replace("|", "&#124;") if x is not None else "—"
    report.append("\n".join("| " + " | ".join(map(fmt, row)) + " |"
                            for row in [headers, ["---"] * len(headers), *rows]))

def check(title, sql):
    result = db.execute(sql)
    report.append("### " + title)
    table([c[0] for c in result.description], result.fetchall())

def profile(name, date_format):
    print(name, flush=True)
    file = ROOT / "dataset" / (name + ".csv")
    source = f"""read_csv(?, header=true, sample_size=100000,
        dateformat='%m/%d/%Y', timestampformat='{date_format}')"""
    if name == "status":
        source = """(select * replace (cast(replace(time, '/', '-') as timestamp) as time), time[5] as separator
                     from read_csv(?, header=true, types={'time': 'VARCHAR'}))"""
    sample = db.execute(f"select * from {source} limit 2", [str(file)]).fetchall()
    db.execute(f"create table {name} as select * from {source}", [str(file)])
    schema = query(f"describe {name}")
    n = query(f"select count(*) from {name}")[0][0]
    report.append(f"## {file.name}\n\n{file.stat().st_size:,} bytes · {n:,} rows × {len(schema)} columns")
    if name == "status":
        report[-1] = report[-1].replace("5 columns", "4 columns")
        schema = schema[:-1]
        check("Raw time separators before strict timestamp conversion",
              "select separator,count(*) as observations from status group by 1 order by 1")
    stats = []
    for i, (col, typ, *_) in enumerate(schema):
        x = f'"{col}"'
        numerical = typ in ("BIGINT", "DOUBLE")
        moments = f"avg({x}), stddev_samp({x})" if numerical else "null,null"
        low_high = f"min({x}),max({x})" if typ != "VARCHAR" else "null,null"
        missing, *values = query(f"""select count(*)-count({x}),count(distinct {x}),
            {low_high},{moments} from {name}""")[0]
        stats.append([col, typ, missing, missing*100/n, *values, sample[0][i], sample[1][i]])
    table("Column Type Missing % Distinct Min Max Mean SD Example1 Example2".split(), stats)
    if name != "status":
        repeats = query(f"select count(*)-count(distinct t) from {name} t")[0][0]
        report.append(f"Duplicate rows: {repeats:,}.")

profile("station", "%m/%d/%Y")
profile("trip", "%m/%d/%Y %H:%M")
profile("weather", "%m/%d/%Y")
profile("status", "%Y/%m/%d %H:%M:%S")
print("intervals", flush=True)
check("Successive observations within station, ordered by time and inventory", """
    with gaps as (
      select epoch(time-lag(time) over w) as seconds,
             (bikes_available,docks_available) is not distinct from
             lag((bikes_available,docks_available)) over w as same_stock
      from status window w as (partition by station_id order by time,bikes_available,docks_available))
    select countif(seconds=0 and same_stock) as duplicate_rows,
           countif(seconds=0) as repeated_station_times, count(seconds) as intervals,
           countif(seconds=60) as exactly_60s, countif(seconds between 55 and 65) as within_5s,
           countif(seconds>120) as over_2min, max(seconds) as longest_s from gaps""")


report.append("## Within-file checks")
check("Station footprint and installed docks", """
    select city,count(*) as stations,min(lat) as south,max(lat) as north,
    min("long") as west,max("long") as east,min(dock_count) as smallest,
    max(dock_count) as largest,sum(dock_count) as docks,
    countif(abs(lat)>90 or abs("long")>180 or dock_count<=0) as invalid
    from station group by city order by city""")
check("Trip duration tested as seconds against minute-resolution times", """
    select countif(duration<=0) as nonpositive,countif(duration>86400) as over_day,
    median(duration) as median_s,countif(end_date<start_date) as reversed,
    countif(end_date=start_date) as same_minute,
    countif(abs(epoch(end_date-start_date)-duration)>=60) as discrepancy_ge_60s,
    countif(start_station_id=end_station_id) as round_trips from trip""")
check("Weather cadence by ZIP", """
    select zip_code,min(date) as first_day,max(date) as last_day,count(*) as observations,
    count(*)-count(distinct date) as extra_dates,
    max(date)-min(date)+1-count(distinct date) as missing_days
    from weather group by 1 order by 1""")
check("Non-numeric precipitation tokens", """
    select precipitation_inches as token,count(*) as occurrences from weather
    where precipitation_inches is not null and try_cast(precipitation_inches as double) is null
    group by 1 order by 1""")
check("Weather range flags", """
    select countif(min_temperature_f>mean_temperature_f or mean_temperature_f>max_temperature_f)
    as unordered_temp,countif(min_humidity<0 or max_humidity>100) as humidity_outside_0_100,
    countif(wind_dir_degrees not between 0 and 360) as invalid_direction from weather""")
report.append("Headers indicate °F, inches for pressure and precipitation, miles for visibility, "
              "mph for wind and degrees for direction. Confirm humidity scale, cloud scale, "
              "whether T means trace and whether blank events mean no event. "
              "Numeric ZIP codes are identifiers. Preserve formatting in future imports.")

report.append("## Relationship checks")
assert query("select count(*)=count(distinct id) from station")[0][0]
check("Status versus static station capacity", """
    select countif(id is null) as unmatched,countif(bikes_available<0 or docks_available<0) as negative,
    countif(time::date<installation_date) as before_install,
    countif(stock<dock_count) as below,countif(stock=dock_count) as equal_capacity,
    countif(stock>dock_count) as above,count(distinct id) filter(stock<>dock_count) as affected_stations,
    countif(bikes_available=0) as empty,countif(docks_available=0) as no_docks
    from (select *, bikes_available+docks_available as stock from status) s
    left join station on station_id=id""")
for side in ("start", "end"):
    check(f"Trip {side} versus station and status coverage", f"""
        with bounds as (select station_id,min(time) as lo,max(time) as hi from status group by 1)
        select countif(s.id is null) as unmatched_station,
        countif(t.{side}_station_name<>s.name) as different_name,
        countif(t.{side}_date::date<s.installation_date) as before_install,
        countif(b.station_id is null or t.{side}_date not between lo and hi) as outside_status_span,
        countif(t.{side}_date::date not in (select date from weather)) as no_weather_day
        from trip t left join station s on t.{side}_station_id=s.id
        left join bounds b on t.{side}_station_id=b.station_id""")
check("Weather join diagnostics for departures", """
    with days as (select date,count(*) as copies from weather group by date),
    keys as (select distinct date,zip_code::varchar as zip from weather)
    select count(*) as trips,sum(coalesce(copies,1)) as date_only_left_rows,
    countif(zip is null) as unmatched_date_and_trip_zip
    from trip left join days on start_date::date=days.date
    left join keys on start_date::date=keys.date and trip.zip_code=zip""")
report.append("""## Integration proposal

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
""")
destination = OUT / "reports" / "data_audit.md"
destination.parent.mkdir(exist_ok=True)
destination.write_text("\n\n".join(report), encoding="utf-8")
db.close()
scratch.cleanup()
from check_file_accessibility import validate
validate([destination])
print(destination)
