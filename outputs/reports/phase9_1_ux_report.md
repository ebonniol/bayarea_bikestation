# Bay Shift | Phase 9.1 usability decisions

[Desktop](phase9_1_desktop.png) · [Mobile](phase9_1_mobile.png) · [Guide](phase9_1_user_guide.md)

The first screen states the planning problem, loads the frozen balanced example and puts the objective and Optimize redistribution within reach. Desktop opens Overview. Smaller screens show a tappable benefit and failed-request summary to keep stations visible. Settings starts closed. Basic covers network, day, objective, fleet, truck capacity and depot reserve. Advanced adds the forecast, operating assumptions, soft service target, route constraints and solver budget.

The objective selector reuses the existing economic presets. Selecting an objective replaces rates while preserving other parameters. Edited values do not trigger optimization. The pending banner identifies the previous plan. Each successful response binds its submitted settings to Technical details. Abort and generation checks prevent late responses from overwriting results. See [unchanged ranges, defaults and increments](phase9_ux_report.md).

## Reading the map

The toolbar switches between daily moves, hourly fill, daily service risk and registered capacity. High-risk highlighting ranks the sum of expected missed rentals and blocked returns without moves. This fixed reference makes it possible to track the same five stations across views. Selected and high-risk stations receive placement priority. Zoom redraws the layout and short leaders anchor displaced symbols. At low zoom, leaders can still cross.

With and without controls change only the displayed scenario. Inventory and station inspection expose the clock. The day-start decision stays fixed. Completed trips, predicted flows and simulated inventory remain separate. The station panel provides its own hourly controls for narrow screens.

## Interpreting improvements

Overview divides modeled cost reduction by the no-move baseline when positive. It shows both types of service failures before and after. Display rounding can create differences of 0.01. Routes shows the load after each stop, capacity and time use. Technical details retains the gap and competing fleets. The best plan found can still be improved.

FastAPI, frozen inputs, the worker, cache and HiGHS planner are unchanged. The frontend remains static HTML, CSS, JavaScript, Leaflet and SVG. No new tile service, model or generated route geometry was introduced. Review attribution, privacy, accessible interaction on devices, embed sizing, hosting and authentication before public integration.
