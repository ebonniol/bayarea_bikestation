# Mathematical formulation

This summary describes the monetary planner in [economic_planner.py](../src/economic_planner.py). The [original routing objective](../outputs/reports/redistribution_math_formulation.md) uses normalized weights. The [economic extension](../outputs/reports/economic_math_formulation.md) uses daily USD.

## Station service

For station $i$, let $K_i$ be registered capacity, $b_i$ the observed eligible opening, and $q_i$ the chosen opening. For departures $d$ and arrivals $a$, the chart's departure-first transition from stock $x$ is

$$r=(d-x)^+,\quad y=(x-d)^+,\quad t=(y+a-K_i)^+,\quad x'=\min(K_i,y+a).$$

Here $r$ and $t$ count unmet rentals and blocked returns. The stochastic engine evaluates daily demand draws under its configured event order. Let $R_{iq}$ and $T_{iq}$ be mean daily losses and $s^r_{iq},s^t_{iq}$ the stored service rates. For fractional goal $\tau$,

$$P_{iq}=(\tau-s^r_{iq})^++(\tau-s^t_{iq})^+.$$

Binary $z_{iq}$ selects one candidate from $q=0,\ldots,K_i$. Require $\sum_q z_{iq}=1$ and $q_i=\sum_q qz_{iq}$. For any candidate statistic $g$, define $G=\sum_{i,q}g_{iq}z_{iq}$. This yields total $R,T,P$. Positive shortfall cost activates a preference. Physical feasibility does not require satisfaction of the goal.

## Route and bicycle accounting

For each fixed available count $N$, index trucks by $k$. Binary $u_k$ denotes dispatch, $x_{ijk}$ a directed arc from node $i$ to $j$, and $v_{ik}$ a visit. Separate depot start and end nodes are $o,e$. Only valid arcs exist.

$$\sum_j x_{ojk}=\sum_i x_{iek}=u_k,\qquad
\sum_j x_{jik}=\sum_j x_{ijk}=v_{ik},\qquad \sum_k v_{ik}\le1.$$

Require depot connectivity and exclude isolated cycles. Equivalently, on every used station-to-station arc require increasing visit order. Nonnegative integer bike loads $f_{ijk}$ obey $f_{ijk}\le Qx_{ijk}$. For a station, incoming load minus outgoing load is the net delivery.

$$q_i-b_i=\sum_{j,k}(f_{jik}-f_{ijk}),\qquad H=\sum_i|q_i-b_i|.$$

Let $S=\sum_{j,k}f_{ojk}$ be bikes issued at opening, $E=\sum_{i,k}f_{iek}$ returned, and $B$ reserve stock. Require $S\le B$ and $0\le B'=B-S+E\le40$. End returns cannot fund simultaneous starting loads. Summing the balance gives $\sum_i q_i+B'=\sum_i b_i+B$. This is operator conservation. Customer forecasts can drift.

Per vehicle, $\sum_{ij}d_{ij}x_{ijk}\le28$ km. Modeled time $M_k$ includes travel, stop time, loading and unloading, with $M_k\le150-h$ minutes for reserve $h\in\{0,10,15\}$. The [configuration](../config/optimization.json) gives three minutes per station, half a minute per station bike and 0.4 minutes per depot bike. The [validator](../src/optimization_validation.py) reconstructs ordered paths and checks the extracted solution independently.

## Fleet economics and evidence

Let $U=\sum_k u_k$, $D=\sum_{ijk}d_{ij}x_{ijk}$ and $M=\sum_k M_k$. Minimize

$$C_N=c_fN+c_uU+c_dD+c_m M/60+c_hH+c_sS+c_rR+c_tT+c_pP.$$

Central rates in that order are 40, 8, 0.55, 25, 0, 2, 6, 4 and 0 USD per corresponding unit. $c_f$ applies even to idle vehicles. The planner compares feasible costs over eligible $N$, breaking ties toward smaller fleets. It retains the zero-fleet baseline $C_0$ even if the minimum is positive. Modeled benefit is $C_0-C_N$, with percentage $100(C_0-C_N)/C_0$ only for $C_0>0$.

Let $U^*$ denote the chosen feasible cost and $L_n$ each fleet's valid lower bound. The overall reported relative gap is

$$\frac{\max(0,U^*-\min_n L_n)}{\max(10^{-5},U^*)}.$$

A competing fleet whose bound is below the incumbent may still win. Excluding all such competitors can establish fleet size while leaving the selected route unproven. Bounds apply to the assumed planning objective, never to future realized losses.
