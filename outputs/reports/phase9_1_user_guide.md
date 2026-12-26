# Bay Shift | A first plan in four steps

Run `.venv\Scripts\python.exe -m uvicorn app.backend.main:api --port 8765` from the repository root with the existing environment and frozen products. Open [Bay Shift](http://127.0.0.1:8765).

1. Start with San Francisco on August 25, 2015. The balanced plan is precomputed. It recommends one vehicle, dispatches one and moves 48 bikes between stations. Six bikes are available at the depot. None are taken.
2. Choose **Customer service priority** in Objective. The previous plan stays visible. Press **Optimize redistribution** to request the new plan. A matching cached plan can return immediately.
3. Open **Results → Overview**. Compare missed rentals and blocked returns with and without opening moves. The percentage divides modeled daily benefit by that scenario’s cost without redistribution. Each objective prices failures differently. Compare failure counts across objectives instead of treating a higher dollar benefit as cash earned.
4. In **Routes**, choose a vehicle to see its stop order, loads and time remaining. **Technical details** shows applied settings, rates, assumptions and how much better an unknown solution might be.

## Explore the map

Search part of a station name and select a match. Top risk rings the five highest combined expected daily failures without redistribution, independent of the selected hour. A pink outline identifies the selected station. Zoom in to separate labels. Thin leaders point to station coordinates.

- **Redistribution** shows positive deliveries, negative collections and neutral stations. Check a vehicle to show its schematic stop sequence. D marks the hypothetical depot.
- **Inventory** compares projected bikes as a percentage of registered docks. Switch between with and without redistribution, then play or scrub through hour ends. All operator moves occur at day-start.
- **Service risk** compares expected missed rentals or blocked returns across a whole day. Changing hours in the station panel leaves daily risk unchanged.
- **Capacity** shows registered docks. More docks produce larger circles.

A station compares completed trips with forecast demand. Select an hour using the chart or hour buttons. Observed completions exclude requests that could not be served.

## Try another objective

From the original example, open Settings → Advanced → Route constraints. Select a 15-minute reserve. Keep the same inputs while trying the four objectives, pressing Optimize redistribution after each choice. This leaves 135 minutes per route. Balanced restores the default rates. Customer service raises failure penalties. Operating expenses reduces both flow penalties. Depot usage raises the charge for taking depot bikes. These are preferences, not guarantees.

Advanced also contains forecast selection, search budgets, costs and service penalties. The soft target needs a positive shortfall cost. Reset restores inputs. Optimize applies them. See [slider limits](phase9_ux_report.md).
