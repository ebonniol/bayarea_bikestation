# Bay Area bike share | Exploratory data analysis

[Interactive figures](eda_dashboard.html)

## Executive summary and network overview

[Figures and tables](eda_dashboard.html#overview)

669,959 recorded trips across 70 stations generated 1,339,918 endpoints from 2013-08-29 09:00:00 through 2015-08-31 23:00:00. 811,285 of 1,208,880 eligible station-hours (67.1%) had no recorded activity. 819 of 4,046 hours without telemetry still had trips. Neither source establishes latent demand.

The 78-column Phase 2 grid supplies installed station-hours including partial edges and silent periods. Rates divide endpoint counts by eligible labels. Inbound and outbound mean arrivals and departures per station-hour. The dashboard contains expanded tables. Charts and maps require internet access for libraries and tiles.

Weekdays averaged 1.36 endpoints per station-hour, 2.8 times the weekend rate. San Francisco contributed 90.1% of recorded activity. Empty and full polls accounted for 0.73% and 0.45%. Evaluate peak periods and smaller cities separately so network averages do not hide local constraints.

## Temporal demand

[Figures and tables](eda_dashboard.html#time)

### Day of week

| period | hours | arrivals | departures | inbound | outbound | activity | p50 | sd | p95 | zero share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 173,232 | 115,925 | 115,873 | 0.6692 | 0.6689 | 1.338 | 0 | 3.258 | 7 | 0.6336 |
| 2 | 171,624 | 122,291 | 122,259 | 0.7126 | 0.7124 | 1.425 | 0 | 3.319 | 7 | 0.6165 |
| 3 | 171,672 | 120,218 | 120,201 | 0.7003 | 0.7002 | 1.4 | 0 | 3.274 | 7 | 0.6175 |
| 4 | 172,656 | 119,076 | 119,089 | 0.6897 | 0.6897 | 1.379 | 0 | 3.166 | 7 | 0.621 |
| 5 | 173,232 | 109,189 | 109,361 | 0.6303 | 0.6313 | 1.262 | 0 | 2.888 | 6 | 0.6355 |
| 6 | 173,232 | 44,746 | 44,785 | 0.2583 | 0.2585 | 0.5168 | 0 | 1.398 | 3 | 0.7754 |
| 7 | 173,232 | 38,514 | 38,391 | 0.2223 | 0.2216 | 0.4439 | 0 | 1.243 | 3 | 0.7971 |

### Day type

| period | hours | arrivals | departures | inbound | outbound | activity | p50 | sd | p95 | zero share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Weekday | 862,416 | 586,699 | 586,783 | 0.6803 | 0.6804 | 1.361 | 0 | 3.185 | 7 | 0.6248 |
| Weekend | 346,464 | 83,260 | 83,176 | 0.2403 | 0.2401 | 0.4804 | 0 | 1.323 | 3 | 0.7862 |

### Season

| period | hours | arrivals | departures | inbound | outbound | activity | p50 | sd | p95 | zero share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Autumn | 292,656 | 169,990 | 169,985 | 0.5809 | 0.5808 | 1.162 | 0 | 2.812 | 6 | 0.6566 |
| Spring | 308,184 | 171,840 | 171,845 | 0.5576 | 0.5576 | 1.115 | 0 | 2.82 | 6 | 0.6702 |
| Summer | 313,152 | 190,862 | 190,865 | 0.6095 | 0.6095 | 1.219 | 0 | 3.071 | 6 | 0.6591 |
| Winter | 294,888 | 137,267 | 137,264 | 0.4655 | 0.4655 | 0.931 | 0 | 2.48 | 5 | 0.6992 |

### Year

| period | hours | arrivals | departures | inbound | outbound | activity | p50 | sd | p95 | zero share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2,013 | 191,496 | 100,559 | 100,563 | 0.5251 | 0.5251 | 1.05 | 0 | 2.277 | 5 | 0.6551 |
| 2,014 | 609,144 | 326,342 | 326,339 | 0.5357 | 0.5357 | 1.071 | 0 | 2.742 | 5 | 0.6765 |
| 2,015 | 408,240 | 243,058 | 243,057 | 0.5954 | 0.5954 | 1.191 | 0 | 3.118 | 6 | 0.6705 |

### US holidays including observed dates

| period | hours | arrivals | departures | inbound | outbound | activity | p50 | sd | p95 | zero share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Weekday holiday | 32,688 | 10,837 | 10,839 | 0.3315 | 0.3316 | 0.6631 | 0 | 1.907 | 4 | 0.7626 |
| Weekday other | 829,728 | 575,862 | 575,944 | 0.694 | 0.6941 | 1.388 | 0 | 3.222 | 7 | 0.6194 |
| Weekend holiday | 1,680 | 445 | 449 | 0.2649 | 0.2673 | 0.5321 | 0 | 1.594 | 3 | 0.8077 |
| Weekend other | 344,784 | 82,815 | 82,727 | 0.2402 | 0.2399 | 0.4801 | 0 | 1.322 | 3 | 0.7861 |

Peak activity occurs at 17:00 with 3.32 endpoints per station-hour. Monday is day 1. Seasons start in December, March, June and September. Federal holidays are calendar proxies for work schedules.

### Rider groups

| subscription type | trips | median minutes |
| --- | --- | --- |
| Customer | 103,213 | 18.6 |
| Subscriber | 566,746 | 7.933 |

### Possible clock transitions

| clock status | hours | readings | arrivals | departures | rate |
| --- | --- | --- | --- | --- | --- |
| ordinary | 1,208,607 | 71,976,458 | 669,949 | 669,950 | 1.109 |
| gap | 139 | 0 | 0 | 0 | 0 |
| fold | 134 | 7,976 | 10 | 9 | 0.1418 |

Excluding possible spring gaps and autumn folds changes the mean from 1.108396 to 1.108631. Main profiles retain local labels. Offsets and repeated physical hours cannot be recovered.

### Quietest complete network days

| local date | endpoints | readings | stations |
| --- | --- | --- | --- |
| 2014-02-09 | 164 | 97,920 | 68 |
| 2014-02-08 | 186 | 97,920 | 68 |
| 2014-12-11 | 215 | 100,800 | 70 |
| 2014-03-29 | 234 | 51,888 | 69 |
| 2014-11-30 | 243 | 100,800 | 70 |
| 2014-02-02 | 256 | 97,920 | 68 |

### Longest station silences and closest station activity

| station id | since | until day | days idle | readings | neighbor | nearby ends |
| --- | --- | --- | --- | --- | --- | --- |
| 83 | 2014-11-26 | 2014-12-21 | 26 | 37,427 | 22 | 42 |
| 21 | 2014-11-29 | 2014-12-22 | 24 | 34,547 | 24 | 13 |
| 24 | 2014-07-31 | 2014-08-20 | 21 | 30,240 | 21 | 9 |
| 24 | 2015-07-22 | 2015-08-08 | 18 | 25,862 | 21 | 10 |
| 26 | 2014-07-02 | 2014-07-18 | 17 | 24,469 | 24 | 9 |
| 24 | 2014-04-22 | 2014-05-08 | 17 | 24,477 | 21 | 11 |
| 21 | 2015-04-25 | 2015-05-09 | 15 | 21,591 | 24 | 11 |
| 21 | 2015-02-20 | 2015-03-06 | 15 | 21,600 | 24 | 9 |

### Longest network-wide zero runs

| first label | last label | labels | readings | eligible hours |
| --- | --- | --- | --- | --- |
| 2014-02-09 23:00:00 | 2014-02-10 04:00:00 | 6 | 24,480 | 408 |
| 2014-12-25 23:00:00 | 2014-12-26 04:00:00 | 6 | 25,200 | 420 |
| 2013-09-16 00:00:00 | 2013-09-16 04:00:00 | 5 | 18,816 | 320 |
| 2013-12-27 00:00:00 | 2013-12-27 04:00:00 | 5 | 19,200 | 320 |
| 2014-04-21 00:00:00 | 2014-04-21 04:00:00 | 5 | 21,000 | 350 |

Network totals include partial first and last months. Compare rates for changes in station exposure. Station 83 recorded no endpoints for 26 days while its neighbor recorded 42. Continued polling alone cannot confirm service.

Silence runs use complete 24-label days and approximate nearest neighbors with longitude scaled by 0.79. Active neighbors or continued polling warrant feed and closure checks before labeling these periods as true zeros.

## Weather sensitivity

[Figures and tables](eda_dashboard.html#weather)

Each complete 24-label ZIP-day receives equal weight after dividing trips by eligible station-hours. The city-to-ZIP crosswalk is provisional. Weather describes whole days, including in hourly profiles. Trace assumes T denotes trace. Blank events remain unknown. No causal inference or significance tests.

### Precipitation groups

| rain | zip days | arrivals | departures | ends per hour | reporting only |
| --- | --- | --- | --- | --- | --- |
| Dry | 3,226 | 0.2635 | 0.2635 | 0.527 | 0.5271 |
| Trace | 143 | 0.5923 | 0.5925 | 1.185 | 1.192 |
| Unknown | 1 | 0.1167 | 0.1167 | 0.2333 | 0.2333 |
| Wet | 290 | 0.2677 | 0.2679 | 0.5356 | 0.5367 |

### Precipitation by city

| city | rain | zip days | arrivals | departures | ends per hour | reporting only |
| --- | --- | --- | --- | --- | --- | --- |
| Mountain View | Dry | 619 | 0.1557 | 0.1554 | 0.3111 | 0.3112 |
| Mountain View | Trace | 30 | 0.1861 | 0.1875 | 0.3736 | 0.3736 |
| Mountain View | Wet | 83 | 0.1217 | 0.1221 | 0.2437 | 0.2485 |
| Palo Alto | Dry | 702 | 0.07812 | 0.07784 | 0.156 | 0.1558 |
| Palo Alto | Trace | 4 | 0.06667 | 0.06875 | 0.1354 | 0.1354 |
| Palo Alto | Unknown | 1 | 0.1167 | 0.1167 | 0.2333 | 0.2333 |
| Palo Alto | Wet | 25 | 0.04733 | 0.04867 | 0.096 | 0.096 |
| Redwood City | Dry | 706 | 0.02897 | 0.02934 | 0.05831 | 0.05851 |
| Redwood City | Wet | 26 | 0.01587 | 0.01587 | 0.03175 | 0.03175 |
| San Francisco | Dry | 585 | 1.009 | 1.009 | 2.019 | 2.019 |
| San Francisco | Trace | 70 | 1.046 | 1.045 | 2.091 | 2.106 |
| San Francisco | Wet | 77 | 0.7525 | 0.7526 | 1.505 | 1.504 |
| San Jose | Dry | 614 | 0.1432 | 0.1432 | 0.2863 | 0.2865 |
| San Jose | Trace | 39 | 0.145 | 0.1452 | 0.2902 | 0.2902 |
| San Jose | Wet | 79 | 0.1013 | 0.1011 | 0.2024 | 0.2026 |

### Matched calendar comparisons

| rain | strata | zip days | observed | dry reference |
| --- | --- | --- | --- | --- |
| Trace | 83 | 143 | 1.185 | 1.224 |
| Wet | 108 | 290 | 0.5356 | 0.6387 |

Trace days averaged 1.185 versus 1.224 endpoints per station-hour on dry days (-0.039, -3.2%) across 143 matched ZIP-days. Dry means use the same city, year-month and day type, weighted by comparison-day counts. Unmatched strata are excluded.

Wet days averaged 0.536 versus 0.639 endpoints per station-hour on dry days (-0.103, -16.1%) across 290 matched ZIP-days. Dry means use the same city, year-month and day type, weighted by comparison-day counts. Unmatched strata are excluded.

Bin tables show ZIP-day counts. Individual bins omit missing measurements. The first positive rain bin excludes zero. Sparse extremes can be unstable.

### Pearson correlations within city, year-month and day type

| measure name | zip days | pooled | centered |
| --- | --- | --- | --- |
| mean_temperature_f | 3,646 | 0.01982 | 0.1104 |
| mean_wind_speed_mph | 3,649 | 0.3084 | -0.1023 |
| mean_humidity | 3,596 | 0.009765 | -0.06573 |
| max_gust_speed_mph | 2,740 | 0.09341 | -0.0581 |
| mean_visibility_miles | 3,637 | -0.05982 | 0.06908 |
| cloud_cover | 3,649 | 0.1741 | -0.07419 |

mean temperature f shows a pooled correlation of 0.020 versus 0.110 after subtracting group means from both variables (3,646 ZIP-days, groups of at least two).

mean wind speed mph shows a pooled correlation of 0.308 versus -0.102 after subtracting group means from both variables (3,649 ZIP-days, groups of at least two).

Missing gusts cluster in 94063 and 94301. Dropping incomplete days would change the geographic mix. Use a missingness indicator and compare models with and without gust forecasts if available.

### Weather quality by ZIP

| weather zip | zip days | blank events | missing gust | trace days | missing rain | invalid direction | warnings |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 94041 | 733 | 639 | 9 | 30 | 0 | 0 | 2 |
| 94063 | 733 | 639 | 412 | 0 | 0 | 1 | 0 |
| 94107 | 733 | 574 | 13 | 70 | 0 | 0 | 0 |
| 94301 | 733 | 653 | 453 | 4 | 1 | 0 | 0 |
| 95113 | 733 | 638 | 12 | 39 | 0 | 0 | 0 |

## Geographic demand

[Figures and tables](eda_dashboard.html#space)

### City exposure and flows

| city | hours | arrivals | departures | inbound | outbound | activity | pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| San Francisco | 611,910 | 603,718 | 603,708 | 0.9866 | 0.9866 | 1.973 | 90.11 |
| Mountain View | 117,147 | 18,185 | 18,167 | 0.1552 | 0.1551 | 0.3103 | 2.713 |
| San Jose | 273,018 | 37,875 | 37,878 | 0.1387 | 0.1387 | 0.2775 | 5.654 |
| Palo Alto | 87,915 | 6,791 | 6,773 | 0.07725 | 0.07704 | 0.1543 | 1.012 |
| Redwood City | 118,890 | 3,390 | 3,433 | 0.02851 | 0.02888 | 0.05739 | 0.5092 |

San Francisco accounts for 90.1% of endpoints. The busiest ten stations account for 44.9%. Net customer bicycle flow equals arrivals minus departures. Positive means accumulation and negative means depletion. Morning covers 07–09 and evening 16–18 inclusive. Turnover counts endpoints per listed dock per hour.

### Strongest cumulative imbalances

| station name | balance | gain days | loss days | am net | pm net | turnover |
| --- | --- | --- | --- | --- | --- | --- |
| San Francisco Caltrain (Townsend at 4th) | 14,087 | 623 | 87 | -11,632 | 23,364 | 0.3361 |
| Grant Avenue at Columbus Avenue | -7,098 | 69 | 641 | -6,271 | 904 | 0.09674 |
| 2nd at Folsom | -6,286 | 49 | 642 | -5 | -4,075 | 0.07661 |
| Powell at Post (Union Square) | -3,890 | 118 | 586 | -3,185 | 647 | 0.06317 |
| Market at Sansome | 3,861 | 510 | 184 | 3,966 | -640 | 0.11 |
| Beale at Market | -3,536 | 97 | 587 | -864 | -1,056 | 0.08346 |
| Embarcadero at Sansome | 3,083 | 575 | 130 | 3,041 | -1,818 | 0.2218 |
| Temporary Transbay Terminal (Howard at Beale) | -3,009 | 164 | 518 | -6,256 | 2,992 | 0.1216 |
| Townsend at 7th | 2,913 | 509 | 160 | 6,267 | -4,234 | 0.1909 |
| 2nd at Townsend | 2,692 | 502 | 191 | 3,861 | -2,414 | 0.1145 |

San Francisco Caltrain (Townsend at 4th) gained 14,087 bikes in cumulative customer flows, yet the morning balance was -11,632 and the evening balance was +23,364. A daily total hides the reversal and cannot specify a transfer schedule.

[Station demand](station_demand_map.html)

## Origin and destination

[Figures and tables](eda_dashboard.html#routes)

1,042 trips crossed city boundaries and 23,981 returned to their origin. The trip-weighted mean great-circle separation was 1.33 km including loops (Earth radius 6,371 km). These lines show endpoint geography only. Actual routes and distances are unknown. Periods follow departure time.

### City movements

| src | dst | trips |
| --- | --- | --- |
| San Francisco | San Francisco | 603,693 |
| San Jose | San Jose | 37,856 |
| Mountain View | Mountain View | 17,746 |
| Palo Alto | Palo Alto | 6,293 |
| Redwood City | Redwood City | 3,329 |
| Palo Alto | Mountain View | 420 |
| Mountain View | Palo Alto | 393 |
| Redwood City | Palo Alto | 97 |
| Palo Alto | Redwood City | 51 |
| Mountain View | San Jose | 15 |
| San Jose | Mountain View | 14 |
| Palo Alto | San Francisco | 9 |
| Mountain View | San Francisco | 9 |
| San Francisco | Redwood City | 6 |
| San Jose | San Francisco | 4 |
| San Francisco | Palo Alto | 4 |
| Mountain View | Redwood City | 4 |
| San Jose | Palo Alto | 4 |
| San Francisco | San Jose | 3 |
| Redwood City | Mountain View | 3 |
| Redwood City | San Francisco | 3 |
| San Francisco | Mountain View | 2 |
| Redwood City | San Jose | 1 |

### Movement patterns

| kind | period | trips | within city | loops | mean km |
| --- | --- | --- | --- | --- | --- |
| Weekday | Evening | 181,498 | 181,316 | 3,107 | 1.392 |
| Weekday | Morning | 184,881 | 184,782 | 1,644 | 1.416 |
| Weekday | Other | 220,404 | 219,955 | 10,023 | 1.248 |
| Weekend | Evening | 17,958 | 17,890 | 1,810 | 1.268 |
| Weekend | Morning | 7,819 | 7,790 | 815 | 1.273 |
| Weekend | Other | 57,399 | 57,184 | 6,582 | 1.243 |

### Trip duration including flagged records

| subscription type | median min | p95 min | p99 min | max hrs | over day | flagged |
| --- | --- | --- | --- | --- | --- | --- |
| Customer | 18.6 | 241.2 | 672.4 | 4,797 | 248 | 10 |
| Subscriber | 7.933 | 17.07 | 26.32 | 514.6 | 48 | 5 |

### Leading directed pairs

| route | trips | morning | evening | weekend | km |
| --- | --- | --- | --- | --- | --- |
| San Francisco Caltrain 2 (330 Townsend) → Townsend at 7th | 6,216 | 2,397 | 1,344 | 365 | 0.8863 |
| Harry Bridges Plaza (Ferry Building) → Embarcadero at Sansome | 6,164 | 1,796 | 1,219 | 1,550 | 1.31 |
| Townsend at 7th → San Francisco Caltrain (Townsend at 4th) | 5,041 | 1,057 | 2,112 | 323 | 0.9009 |
| 2nd at Townsend → Harry Bridges Plaza (Ferry Building) | 4,839 | 652 | 2,637 | 415 | 1.688 |
| Harry Bridges Plaza (Ferry Building) → 2nd at Townsend | 4,357 | 2,776 | 468 | 401 | 1.688 |
| Embarcadero at Sansome → Steuart at Market | 4,269 | 661 | 2,458 | 311 | 1.413 |
| Embarcadero at Folsom → San Francisco Caltrain (Townsend at 4th) | 3,967 | 375 | 2,654 | 118 | 1.692 |
| Steuart at Market → 2nd at Townsend | 3,903 | 2,438 | 590 | 164 | 1.557 |
| 2nd at South Park → Market at Sansome | 3,627 | 480 | 2,082 | 96 | 1.084 |
| San Francisco Caltrain (Townsend at 4th) → Harry Bridges Plaza (Ferry Building) | 3,622 | 1,622 | 1,116 | 408 | 2.09 |
| Temporary Transbay Terminal (Howard at Beale) → San Francisco Caltrain (Townsend at 4th) | 3,526 | 700 | 2,112 | 23 | 1.462 |
| San Francisco Caltrain (Townsend at 4th) → Temporary Transbay Terminal (Howard at Beale) | 3,510 | 2,289 | 357 | 29 | 1.462 |

[Directed station flows](origin_destination_map.html)

## Inventory and service availability

[Figures and tables](eda_dashboard.html#stock)

71,984,434 polls averaged 8.39 bikes and 9.28 available docks. 0.735% showed no bikes and 0.454% no docks. Effective slots differed from listed capacity in 4.73% of readings. Utilization divides summed bikes by summed effective slots. Exposure is poll-weighted and cannot identify lost trips.

### City exposure

| city | readings | empty pct | full pct | mismatch pct | bikes | docks | utilization |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Mountain View | 6,980,322 | 0.3472 | 0.1164 | 1.392 | 8 | 8.886 | 47.38 |
| Palo Alto | 5,235,701 | 0.1046 | 0.2908 | 1.605 | 7.486 | 7.49 | 49.99 |
| Redwood City | 7,081,522 | 0.09007 | 0.02211 | 14.75 | 7.745 | 9.011 | 46.22 |
| San Francisco | 36,424,134 | 1.247 | 0.7311 | 5.181 | 8.834 | 10.08 | 46.7 |
| San Jose | 16,262,755 | 0.2373 | 0.2182 | 1.788 | 8.157 | 8.368 | 49.36 |

### Capacity and coverage

| below hours | above hours | changing hours | silent | stale | median age s | unavailable |
| --- | --- | --- | --- | --- | --- | --- |
| 45,970 | 17,044 | 11,347 | 4,046 | 5,044 | 58 | 5,766 |

Commercial at Montgomery ranks first for empty pct (2.788).

Embarcadero at Bryant ranks first for full pct (2.878).

Adobe on Almaden ranks first for readings (1,047,142.000).

### Balance sensitivity

| changed | max age | paired | opening | closing mean | mean abs | nonzero share |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 61–120 s | 16,603 | 8.593 | 8.589 | 0.2211 | 0.1171 |
| 0 | ≤60 s | 1,175,840 | 8.387 | 8.386 | 0.3309 | 0.16 |
| 1 | 61–120 s | 5 | 4.8 | 4.6 | 0 | 0 |
| 1 | ≤60 s | 9,219 | 8.823 | 8.991 | 2.337 | 0.798 |

197,456 of 1,201,667 adjacent usable opening pairs (16.4%) had a nonzero residual. For [t,t+1), use next opening minus current opening minus net flow. Both snapshots must be ordinary and ≤120 seconds old. Missing boundaries exclude the hour. Minute-rounded trips, polling offsets, capacity changes, maintenance, unlogged moves and operator transfers may all contribute. Transfers cannot be isolated.

### Repeated exposure and hypothetical one-unit buffer

| nearly sampled empty hours | nearly sampled full hours | add one cases | remove one cases |
| --- | --- | --- | --- |
| 2,714 | 1,903 | 8,849 | 5,312 |

### Longest consecutive labels with ≥55 polls all at the limit

| state label | labels |
| --- | --- |
| Empty | 19 |
| Full | 18 |

Consecutive heavily sampled hours indicate persistence without proving continuous duration. The hypothetical buffer adds one bike at empty usable openings or frees one dock at full openings with positive capacity. Each case is independent. Repeated states can double count needs. Neither this screen nor customer balance defines an optimal move.

[Inventory exposure](station_inventory_map.html)

## Statistical relationships

[Figures and tables](eda_dashboard.html#stats)

### Station-hour counts

| metric | mean count | p50 | sd | p90 | p99 | peak | skew | zero share | poisson zero | dispersion |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Arrivals | 0.5542 | 0 | 1.645 | 2 | 7 | 56 | 7.859 | 0.7693 | 0.5745 | 4.881 |
| Departures | 0.5542 | 0 | 1.558 | 2 | 7 | 52 | 6.866 | 0.7645 | 0.5745 | 4.377 |
| Endpoints | 1.108 | 0 | 2.81 | 3 | 13 | 68 | 6.163 | 0.6711 | 0.3301 | 7.124 |

Arrival and departure variance-to-mean ratios are 4.88 and 4.38. The pooled Poisson benchmark uses exp(−mean). Heterogeneity can create apparent excess zeros. Check conditional dispersion within stations and schedules before considering hurdle models.

### Extreme counts retained for review

| station id | hour start | arrivals | departures | readings |
| --- | --- | --- | --- | --- |
| 70 | 2015-01-14 08:00:00 | 25 | 43 | 60 |
| 70 | 2015-01-28 08:00:00 | 15 | 52 | 60 |
| 70 | 2014-11-14 08:00:00 | 24 | 42 | 60 |
| 70 | 2015-01-07 08:00:00 | 21 | 45 | 60 |
| 69 | 2015-08-12 17:00:00 | 56 | 9 | 60 |
| 70 | 2014-11-05 08:00:00 | 24 | 40 | 60 |
| 69 | 2015-06-29 17:00:00 | 53 | 10 | 60 |
| 69 | 2015-07-13 17:00:00 | 56 | 6 | 60 |

### Quarterly distribution shifts

| quarter start | eligible | arrivals | departures | zero share | p95 |
| --- | --- | --- | --- | --- | --- |
| 2013-07-01 | 50,112 | 0.5455 | 0.5457 | 0.6452 | 5 |
| 2013-10-01 | 141,384 | 0.5179 | 0.5179 | 0.6587 | 5 |
| 2014-01-01 | 147,336 | 0.4619 | 0.4618 | 0.688 | 5 |
| 2014-04-01 | 152,688 | 0.5548 | 0.5548 | 0.6598 | 6 |
| 2014-07-01 | 154,560 | 0.6093 | 0.6093 | 0.6592 | 6 |
| 2014-10-01 | 154,560 | 0.5138 | 0.5138 | 0.6996 | 5 |
| 2015-01-01 | 151,200 | 0.5679 | 0.5679 | 0.6782 | 6 |
| 2015-04-01 | 152,880 | 0.6071 | 0.6071 | 0.6683 | 6 |
| 2015-07-01 | 104,160 | 0.6181 | 0.6181 | 0.6625 | 6 |

### Within-station lag pairs · centered columns subtract station means

| lag hours | paired | arrivals | departures | arrivals centered | departures centered |
| --- | --- | --- | --- | --- | --- |
| 1 | 1,208,810 | 0.5975 | 0.5585 | 0.5271 | 0.4894 |
| 2 | 1,208,740 | 0.3458 | 0.3199 | 0.2315 | 0.2134 |
| 24 | 1,207,200 | 0.6397 | 0.6151 | 0.5767 | 0.5548 |
| 48 | 1,205,520 | 0.4923 | 0.4672 | 0.4034 | 0.3836 |
| 168 | 1,197,120 | 0.7379 | 0.7153 | 0.692 | 0.6707 |

At a one-week lag the station-centered correlations reach 0.692 for arrivals and 0.671 for departures. These descriptive correlations retain shared calendar cycles. Full-history centering is for diagnosis only.

### Station-hours · pairwise complete, average ranks

| field name | compared with | paired | pearson | spearman |
| --- | --- | --- | --- | --- |
| d | a | 1,208,880 | 0.5398 | 0.5067 |
| hr | a | 1,208,880 | 0.08788 | 0.1499 |
| dow | a | 1,208,880 | -0.1008 | -0.119 |

### ZIP-day correlations · pairwise complete

| field name | compared with | paired | pearson | spearman |
| --- | --- | --- | --- | --- |
| cloud_cover | activity | 3,659 | 0.1745 | 0.09171 |
| max_gust_speed_mph | activity | 2,761 | 0.0931 | 0.1439 |
| mean_dew_point_f | activity | 3,606 | 0.05092 | 0.06558 |
| mean_dew_point_f | max_dew_point_f | 3,606 | 0.9418 | 0.9368 |
| mean_humidity | activity | 3,606 | 0.009869 | -0.1529 |
| mean_humidity | max_humidity | 3,606 | 0.7888 | 0.7003 |
| mean_sea_level_pressure_inches | activity | 3,659 | -0.04006 | -0.07343 |
| mean_sea_level_pressure_inches | max_sea_level_pressure_inches | 3,659 | 0.9796 | 0.9778 |
| mean_temperature_f | activity | 3,656 | 0.01912 | 0.1107 |
| mean_temperature_f | max_temperature_f | 3,656 | 0.911 | 0.9119 |
| mean_visibility_miles | activity | 3,647 | -0.05981 | 0.0134 |
| mean_visibility_miles | max_visibility_miles | 3,647 | 0.6436 | 0.5332 |
| mean_wind_speed_mph | activity | 3,659 | 0.3092 | 0.32 |
| mean_wind_speed_mph | max_wind_speed_mph | 3,659 | 0.5603 | 0.7721 |
| precipitation_inches | activity | 3,516 | -0.009753 | 0.01074 |

Hour and weekday are cyclic, so pooled linear coefficients miss peaks. Weather correlations mix cities and seasons. Numeric precipitation omits traces. Strongly correlated daily summaries should compete in chronological validation.

## Data quality and limitations

[Figures and tables](eda_dashboard.html#quality)

Phase 2 left service dates, trip feed continuity, clock conventions and weather sites unresolved. Validate long zero runs against operations logs, check trip aliases by ID and review extreme durations before filtering. Preserve unknown event codes and investigate gust missingness by ZIP before any fold-specific imputation. Raw wind direction and range warnings need provider review. No synthetic observations or forecasts are included.

[Phase 2 definitions](data_dictionary.md)

[Phase 2 reconciliation](data_cleaning_report.md)

## Implications for forecasting and redistribution

[Figures and tables](eda_dashboard.html#next)

### Preliminary feature assessment · missing counts at source grain

| field name | classification | relevance | evidence | missing | redundancy | availability | leakage | treatment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| station_id | Candidate forecasting feature | Local baseline | Top ten concentrate activity | 0 | City and coordinates | Registry | Low if dated | Pool sparse stations |
| hour_of_day, local_date | Candidate forecasting feature | Commute timing | 17 h peak | 0 | Day and season | Calendar | Low | Test cyclic terms and interactions |
| arrivals, departures | Prediction target | Trip endpoints | Overdispersed | 0 | Sum defines activity | After hour | High | Forecast separately |
| opening_bikes, opening_docks | Inventory simulation input | Initial state | Boundary gaps | 5,766 | Effective capacity | At boundary | High day ahead | Verify freshness |
| dock_count | Optimization input | Slot constraint | 4.73% poll mismatch | 0 | Effective capacity | Registry | Revision risk | Validate dated bounds |
| empty_share, full_share | Evaluation-only variable | Service exposure | Rare limits | 4,046 | Poll counts | After hour | High | Compare simulation to observed shares |
| precipitation_inches | Potential leakage variable | Weather context | Lower wet activity | 144 | Trace flag | After day | High | Use archived forecasts only |
| max_gust_speed_mph | Potentially redundant or low-value variable | Wind extremes | Uneven coverage | 899 | Wind speed | After day | High | Check forecast coverage |
| mean_temperature_f | Potential leakage variable | Seasonal context | See ZIP-day correlations | 4 | Daily maximum | After day | High | Use forecast analog |
| avg_bikes, last_bikes | Potential leakage variable | Realized stock | Tracks available supply | 4,046 | Opening inventory | After hour | High | Exclude from advance inputs |

For Phase 4, agree on a local day-ahead cutoff and rolling chronological folds with a final untouched period. Compare station-hour-of-week baselines, Poisson or negative binomial counts and nonlinear boosted trees. Test station × hour × day type, holiday flags, cutoff-safe weekly lags and past-only rolling means. Score MAE, count deviance and peak errors by station and city. Compare weather-free forecasts to archived issue-time forecasts only. Exclude same-hour stock, realized rider mix, future reporting flags and realized weather. Correlation alone cannot select inputs.

Before redistribution planning, validate dated capacities, initial stocks, travel times and operator logs. Simulate bounded inventory and within-hour ordering under uncertainty before specifying vehicles or costs. Confirm forecast cutoff, closure handling and weather archive availability before Phase 4.

Reproduce with requirements.txt installed in a virtual environment and run python src/03_run_eda.py. EDA_TOP_N controls mapped links per city and period (default 8).
