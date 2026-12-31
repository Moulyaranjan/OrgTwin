# Version 2 methodology
All results are simulations from these assumptions, not predictions.

**States.** A: original, with the V1 optimiser's assignments as the existing plan. B: after disruption; leavers' assignments are dropped and others scaled to their free hours. C: B plus selected recommendations. Existing assignments are never moved, which limits reassignment.

**Disruption work.** A leaver's workload becomes a priority 2 handover needing their strongest skill (up to level 3). Added surge overload becomes a priority 2 relief item per department, using its most common skill at level 2.

**Allocation (SciPy MILP).** Variables: hours x(person, need) and binary y. Maximise Σ (W[priority] − level gap)·x − Σ (5 + 20·gap)·y, with W = 10, 30, 100 for priority 1, 2, 3. Constraints: Σ x per person ≤ free hours; Σ x per need ≤ open hours; x ≤ min(free, open)·y. 15 s time limit; the UI says if optimality was not proven.

**Training.** Eligible staff, gap of at most 2 levels, holding the skill or a level 3+ skill used by that department. Assumed 10 h per level.

**Metrics.** Coverage = covered / required hours. Skill coverage = requirements with at least one qualified person. Utilisation = workload plus assignments / capacity. Single-holder = skills held by one person. Resilience = 40% coverage + 30% requirements with 3+ qualified + 30% staff within capacity. A has no handover or relief work, B and C do. The Overview page shows V1's best-case figures, so it can differ.

**Factor risk.** 100 × (.30 scarcity + .25 low availability + .20 departure impact + .15 workload concentration + .10 department dependency) × (0.5 + 0.5·priority/3). Scarcity = 1/(1+holders). Departure impact = share of hours lost if the freest holder leaves. Critical ≥60, High ≥45, Moderate ≥30.

## V3 training timeline
Training hours = level gap x hours per level (slider, default 40). Weekly training = min(limit, free time after immediate assignments); weeks = ceil(hours / weekly). Under 1 h free per week means it cannot be done. Immediate work starts week 1. Trained work starts the week after completion at 50%, rising linearly to 100% over the ramp period. Allocation is chosen once, not re-optimised weekly. The older Recovery workflow still assumes instant training.

## V4 strategies and scoring
A keeps existing assignments and fills gaps. B adds training. C adds simulated hires (SIM-H..), productive after recruitment + onboarding, then ramping from 50% to 100%. D releases priority 1 assignments and reallocates (their demand still counts). E is B + C + D. Allocation is solved once, not weekly.

**Cost (₹, editable assumptions):** training hours x (course 800 + lost productivity 500) + cost per hire + 5000 per new or released assignment + sum over weeks of open hours x priority x 300. Salaries are excluded.
**Recovery weeks:** first week reaching the strategy's own final coverage. A low value can mean little was recovered.
**Workload balance:** 100 - standard deviation of utilisation in percentage points.
**Ranking:** min-max scale six criteria across the strategies (cost and weeks reversed), weighted sum with weights normalised to 1. Scaling magnifies small differences, so read the raw figures. Feasible means meeting the critical coverage floor and budget.
**Risk:** requirement score = 100 x weighted factors (weights normalised) x (0.5 + 0.5 x priority/3). Project, department and organisation scores are unweighted means. Recovery difficulty = 100 x (0.5 open share + 0.3 scarcity + 0.2 no qualified holder). Not validated predictions.
