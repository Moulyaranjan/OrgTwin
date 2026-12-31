# V5
Command Centre, new dark theme, employee profile, and a 3D Digital Twin.

## How the twin works
`strategy.evaluate` returns the per-week schedule. `twin3d.simulate` turns it into frames: Baseline, Disruption, then weeks 1-26, using the same productivity ramp, so coverage matches the Strategy dashboard with the same inputs. `twin3d.figure` draws them as Plotly 3D animation frames.
States (priority order): Unavailable, Training, Newly hired, Overloaded, At risk (sole qualified holder), Healthy.
Positions are layout only: departments around the outer ring, projects and skills above. "Assignments" are solver allocations, not real rosters.

## Limits
Clicking a node does not open a panel; use the Inspect selector, which is separate from 3D playback. Filtering or changing speed redraws the chart and resets the view. Camera reset is in the chart toolbar. A trained skill is added to the graph when the person starts productive work. One hire skill per run.
