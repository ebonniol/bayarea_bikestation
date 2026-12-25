"""Run with python tests/test_data_cleaning.py against staged or published data."""
import os
from pathlib import Path
import unittest
import duckdb

ROOT = Path(__file__).resolve().parents[1]
folder = Path(os.environ.get("BIKE_STAGE", ROOT / "outputs/processed"))
db = duckdb.connect()
db.execute("set threads=3;set memory_limit='1400MB'")
for name, alias in zip("stations_clean trips_clean hourly_trip_flows hourly_station_status weather_clean station_hour".split(),
                       "s t f h w d".split()):
    db.read_parquet(str(folder / (name + ".parquet"))).create_view(alias)
db.read_csv(str(folder / "station_weather_crosswalk.csv"), dtype={"weather_zip":"VARCHAR"}).create_view("x")


class Validation(unittest.TestCase):
    def verify(self, query):
        self.assertIs(db.execute(query).fetchone()[0], True, query)

    def test_keys(self):
        for table, key in [('s','station_id'),('t','trip_id'),('x','station_id'),
                           ('w','weather_zip,local_date'), *[(a,'station_id,hour_start') for a in 'fhd']]:
            self.verify(f"select count(*)=count(distinct ({key})) from {table}")
        self.verify("""select count(*)=70 and sum(dock_count)=1236 and
         countif(abs(latitude)<=90 and abs(longitude)<=180 and dock_count>0)=70 from s""")

    def test_flows(self):
        for key, ts, field in [('origin','departed_at','departures'),('destination','arrived_at','arrivals')]:
            self.verify(f"""with expected as (select {key} station_id,date_trunc('hour',{ts}) hour_start,
             count(*) n from t group by 1,2) select count(*)=0 from expected full join d
             using(station_id,hour_start) where coalesce(n,0) is distinct from {field}""")
            self.verify(f"select sum({field})=(select count(*) from t) from f")

    def test_grid(self):
        self.verify("""select count(*)=(select count(*) from h) and countif(local_date>=installation_date
         and station_id in (select station_id from s))=count(*) and count(*)=(select
         sum(date_diff('hour',greatest(installation_date::timestamp,lo),hi)+1) from s cross join
         (select min(hour_start) lo,max(hour_start) hi from h)) from d""")
        self.verify("""select count(*)=0 from d where has_trip_records<>(arrivals+departures>0)
         or not trip_coverage_unknown or status_missing<>(observations=0)
         or status_missing<>(first_bikes is null) or status_missing<>(empty_share is null)""")

    def test_weather(self):
        self.verify("""select count(*)=(select count(*) from d) from d join x using(station_id,weather_zip,city)
        join w using(weather_zip,local_date)""")
        self.verify("""select countif(trace_precipitation and precipitation_inches is null)=143
         and countif(invalid_direction and wind_dir_degrees is null)=1 from w""")

    def test_inventory(self):
        self.verify("""select sum(observations)=71984434 and sum(mismatch_count)=3403916
         and min(min_bikes)>=0 and min(min_docks)>=0 and sum(gaps_over_120s)=25904
         and countif(capacity_mismatch<>(min_capacity<>dock_count or max_capacity<>dock_count))=0 from d""")
        self.verify("""select count(*)=0 from d where first_at<hour_start or last_at>=hour_start+interval 1 hour
         or snapshot_at>hour_start or snapshot_usable<>(opening_bikes is not null)
         or snapshot_usable<>(opening_docks is not null) or (snapshot_age_s>120 and snapshot_usable)
         or (snapshot_at is null and snapshot_usable)""")
        self.verify("""select count(*)=0 from d a left join h b on a.station_id=b.station_id
         and b.hour_start=a.hour_start-interval 1 hour where a.clock_status='ordinary'
         and coalesce(b.clock_status,'ordinary')='ordinary' and
         (a.opening_bikes,a.opening_docks) is distinct from
         case when a.first_at=a.hour_start then (a.first_bikes,a.first_docks)
         when b.last_at>=a.hour_start-interval 120 second then (b.last_bikes,b.last_docks)
         else (null::smallint,null::smallint) end""")


if __name__ == "__main__":
    unittest.main(verbosity=2)
