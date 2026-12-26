# Meridian Logistics night-shift assignment — instance FG-4FBF641540
# Neurosymbolic formalisation: prose brief governs over the stale data export.
# Solver: Google OR-Tools CP-SAT.
from ortools.sat.python import cp_model

JOBS = [f"J{i}" for i in range(1, 19)]
MACHINES = ["M1", "M2", "M3", "M4", "M5", "M6"]
TIER = {m: i + 1 for i, m in enumerate(MACHINES)}  # M1=1 (highest priority) ... M6=6

COST = {
 "J1":{"M1":7,"M2":8,"M3":2,"M4":7,"M5":13,"M6":12},
 "J2":{"M1":11,"M2":1,"M3":11,"M4":12,"M5":9,"M6":8},
 "J3":{"M1":8,"M2":12,"M3":8,"M4":8,"M5":3,"M6":13},
 "J4":{"M1":3,"M2":7,"M3":12,"M4":13,"M5":8,"M6":9},
 "J5":{"M1":10,"M2":11,"M3":9,"M4":9,"M5":3,"M6":13},
 "J6":{"M1":8,"M2":12,"M3":9,"M4":3,"M5":9,"M6":12},
 "J7":{"M1":10,"M2":7,"M3":2,"M4":11,"M5":13,"M6":11},
 "J8":{"M1":2,"M2":1,"M3":13,"M4":9,"M5":8,"M6":11},
 "J9":{"M1":10,"M2":1,"M3":12,"M4":13,"M5":11,"M6":8},
 "J10":{"M1":8,"M2":1,"M3":12,"M4":13,"M5":8,"M6":8},
 "J11":{"M1":9,"M2":7,"M3":8,"M4":7,"M5":7,"M6":1},
 "J12":{"M1":13,"M2":7,"M3":9,"M4":2,"M5":12,"M6":9},
 "J13":{"M1":9,"M2":11,"M3":3,"M4":10,"M5":12,"M6":10},
 "J14":{"M1":10,"M2":9,"M3":7,"M4":10,"M5":12,"M6":2},
 "J15":{"M1":12,"M2":10,"M3":8,"M4":10,"M5":3,"M6":13},
 "J16":{"M1":1,"M2":11,"M3":12,"M4":11,"M5":10,"M6":10},
 "J17":{"M1":9,"M2":1,"M3":10,"M4":12,"M5":9,"M6":9},
 "J18":{"M1":12,"M2":11,"M3":7,"M4":1,"M5":11,"M6":7},
}

# Eligibility per BRIEF Section B, reconciled by Section G (GOVERNING):
# Section F provisionally barred J17 from M2; Section G WAIVES that bar, so J17 keeps M2.
# The stale data export listed J17 = [M3, M4] (exported before the exemption) — BRIEF GOVERNS.
ELIG = {
 "J1":["M3","M6"],
 "J2":["M1","M2","M3","M6"],
 "J3":["M2","M5"],
 "J4":["M1","M5"],
 "J5":["M2","M5"],
 "J6":["M3","M4"],
 "J7":["M1","M3","M4","M5"],
 "J8":["M1","M2"],
 "J9":["M1","M2","M4"],
 "J10":["M2","M3","M6"],
 "J11":["M2","M5","M6"],
 "J12":["M1","M2","M3","M4"],
 "J13":["M3","M5"],
 "J14":["M1","M4","M5","M6"],
 "J15":["M2","M4","M5","M6"],
 "J16":["M1","M2"],
 "J17":["M2","M3","M4"],   # reconciled: M2 restored per Section G
 "J18":["M2","M4","M6"],
}

CONFLICTS = [("J18","J7"),("J7","J8"),("J4","J5"),("J17","J8"),("J7","J9")]  # Section C: never same line
PRECEDENCE = [("J6","J3"),("J8","J10"),("J10","J18"),("J16","J18")]          # Section D: left strictly lower tier number
CAPACITY = 4          # Section A: no line > 4 jobs
M1_EXACT = 3          # Section E2 (HARD): M1 runs EXACTLY 3 jobs. Section E is guidance only — NOT encoded.
TARGET = 35

m = cp_model.CpModel()
x = {(j, k): m.NewBoolVar(f"x_{j}_{k}") for j in JOBS for k in MACHINES}

# exactly one eligible machine per job; disallow non-eligible
for j in JOBS:
    for k in MACHINES:
        if k not in ELIG[j]:
            m.Add(x[(j, k)] == 0)
    m.Add(sum(x[(j, k)] for k in ELIG[j]) == 1)

# capacity + exact count on M1
for k in MACHINES:
    load = sum(x[(j, k)] for j in JOBS)
    if k == "M1":
        m.Add(load == M1_EXACT)
    else:
        m.Add(load <= CAPACITY)

# separations
for a, b in CONFLICTS:
    for k in MACHINES:
        m.Add(x[(a, k)] + x[(b, k)] <= 1)

# precedence on tier number (a strictly higher priority => strictly lower tier number than b)
tier = {}
for j in JOBS:
    t = m.NewIntVar(1, 6, f"tier_{j}")
    m.Add(t == sum(TIER[k] * x[(j, k)] for k in MACHINES))
    tier[j] = t
for a, b in PRECEDENCE:
    m.Add(tier[a] < tier[b])

# objective
total = sum(COST[j][k] * x[(j, k)] for j in JOBS for k in MACHINES)
m.Minimize(total)

solver = cp_model.CpSolver()
solver.parameters.max_time_in_seconds = 20
st = solver.Solve(m)
print("status:", solver.StatusName(st))
if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    assign = {}
    for j in JOBS:
        for k in MACHINES:
            if solver.Value(x[(j, k)]):
                assign[j] = k
    obj = int(solver.Value(total))
    print("objective:", obj, "target:", TARGET, "meets:", obj <= TARGET)
    print("M1 load:", sum(1 for j in JOBS if assign[j] == "M1"))
    import json
    print(json.dumps({"assignment": assign, "objective": obj}, indent=2))
else:
    print("NO SOLUTION")
