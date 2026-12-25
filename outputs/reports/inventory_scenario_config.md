# Simulation assumptions

The JSON below records the effective settings. Use python src/05_run_inventory_pipeline.py --help for selection options. Default full output is outputs/inventory and outputs/reports. Smoke and selected runs are isolated. Pass --config with a copy of config/inventory.json for alternate assumptions. A chosen --date or --start and --end may be combined with repeated --city, --station or --model flags. --seed and --simulations change the common random draws. Use dedicated --output roots.

All uplifts, reduced capacities, alternative openings and thresholds are hypothetical. Rental and return settings are fractional increments applied to expected counts before residual addition. Hours are inclusive labels. Stations and cities restrict demand changes. Cuts are dock counts after floor of proportional reduction. Outages use [start, exclusive end, docks]. An excess opening is infeasible, and the required removal is reported. The separate closure_empty scenario assumes the station already cleared. No physical pickup is implied. During outages, unavailable bikes are held in place until the next capacity change. Uniform and earlier-valid-midnight-average modes round to nearest even. Manual overrides replace only supplied stations.

Threshold pairs give separate rental and return no-failure probabilities. The first pair drives policy comparisons. Choose nearest feasible start, then smaller expected total misses and lower count. Without a feasible set prefer least hold risk, fewest misses, shortest adjustment and lower count. For internal allocation, adjust the ideal choices toward conserved supply in station ID order within intervals, then toward original openings if necessary. Outside-set counts expose unresolved service requirements. City bounds are max(0, sum of lower bounds minus stock) and max(0, stock minus sum of upper bounds). No stock is borrowed to make internal assignments balance.

Scenario names distinguish random baseline, ordering controls and stress tests. Residual block overrides must match day type and precede the evaluated day. Historical runs apply stress on listed dates. Selected and smoke runs attempt them on the selection. Missing blocks, clock days and invalid starts are explicit exclusions.


```json
{
  "seed": 5105,
  "simulations": 128,
  "thresholds": [
    [
      0.9,
      0.9
    ],
    [
      0.95,
      0.95
    ],
    [
      0.99,
      0.99
    ]
  ],
  "minimum_blocks": 7,
  "stress_dates": [
    "2015-07-01",
    "2015-07-04",
    "2015-08-03",
    "2015-08-09"
  ],
  "scenarios": [
    {
      "name": "baseline"
    },
    {
      "name": "rentals_20",
      "rentals": 0.2
    },
    {
      "name": "returns_20",
      "returns": 0.2
    },
    {
      "name": "peak_30",
      "hours": [
        7,
        8,
        9,
        16,
        17,
        18
      ],
      "returns": 0.3,
      "rentals": 0.3
    },
    {
      "name": "station_stress",
      "stations": [
        70
      ],
      "returns": 0.25,
      "rentals": 0.25
    },
    {
      "name": "city_stress",
      "cities": [
        "San Jose"
      ],
      "rentals": 0.25
    },
    {
      "name": "reduced",
      "reduction": 0.1
    },
    {
      "name": "outage",
      "cuts": {
        "70": 3
      },
      "outages": {
        "50": [
          7,
          11,
          6
        ]
      }
    },
    {
      "name": "closure",
      "closed": [
        70
      ]
    },
    {
      "name": "closure_empty",
      "closed": [
        70
      ],
      "init": "manual",
      "overrides": {
        "70": 0
      }
    },
    {
      "name": "half",
      "init": "uniform",
      "fill": 0.5
    },
    {
      "name": "past_average",
      "init": "average"
    },
    {
      "name": "manual",
      "init": "manual",
      "overrides": {
        "70": 8
      }
    },
    {
      "name": "rentals_first",
      "order": "departures"
    },
    {
      "name": "returns_first",
      "order": "arrivals"
    },
    {
      "name": "adverse_block",
      "block": "2015-06-03"
    }
  ]
}
```
