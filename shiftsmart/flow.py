"""Flow network builder and Edmonds-Karp max-flow solver  (Graylon)

BIG IDEA
--------
Turn the scheduling problem into a network of pipes, push as much "water"
from a Source to a Sink as the pipes allow, and read the schedule off of
where the water went. One unit of water reaching the sink = one filled slot,
so the MAXIMUM flow = the most slots any valid schedule can fill.

THE NETWORK (proposal section 5)
--------------------------------
    source -> employee            cap = max_shifts   (max_hours // SHIFT_HOURS)
    employee -> employee-day      cap = 1            (no double-booking a day)
    employee-day -> shift         cap = 1            (only for available shifts)
    shift -> sink                 cap = required_people

Every capacity enforces one hard rule, so ANY flow is a valid schedule and the
max flow is the best one. Because every shift is SHIFT_HOURS long, a limit on
shifts is exactly the same as the max_hours limit.

THE ALGORITHM
-------------
Edmonds-Karp = Ford-Fulkerson with each augmenting path found by BFS. Every
edge has a reverse twin; pushing x units forward adds x of room backwards,
which lets a later path UNDO an earlier choice (what greedy can't do).
O(V * E^2) in general; here every path carries 1 unit, so O(F * E) where F is
the number of filled slots.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from .models import Scenario, Schedule


class FlowNetwork:
    """Adjacency-list graph with residual capacities.

    Edges live in parallel lists. Edge e and edge e ^ 1 are always a
    forward/reverse pair (added together as ids 2k and 2k+1), so the reverse
    of any edge is just `e ^ 1`.
    """

    def __init__(self):
        self.adj = []      # adj[u] -> list of edge ids leaving node u
        self.to = []       # to[e]  -> node edge e points to
        self.cap = []      # cap[e] -> remaining (residual) capacity of edge e
        self.names = []    # names[u] -> readable label, handy for debugging/printing
        self._ids = {}

    def node(self, name) -> int:
        """Return the id for `name`, creating the node the first time."""
        if name not in self._ids:
            self._ids[name] = len(self.names)
            self.names.append(name)
            self.adj.append([])
        return self._ids[name]

    def add_edge(self, u: int, v: int, capacity: int) -> int:
        """Add u->v with `capacity` plus its reverse v->u with 0. Returns the forward id."""
        e = len(self.to)
        self.to.append(v); self.cap.append(capacity); self.adj[u].append(e)
        self.to.append(u); self.cap.append(0);        self.adj[v].append(e + 1)
        return e

    @property
    def num_nodes(self):
        return len(self.names)

    @property
    def num_edges(self):
        return len(self.to) // 2          # count forward edges only


def max_flow(net: FlowNetwork, source: int, sink: int) -> tuple[int, int]:
    """Edmonds-Karp. Push max flow from source to sink IN PLACE.

    Returns (max_flow, num_augmenting_paths).
    """
    flow = 0
    paths = 0
    while True:
        # --- 1. BFS for the shortest path that still has room ---------------
        # parent[v] = edge id we used to reach v (-1 = not reached yet)
        parent = [-1] * net.num_nodes
        parent[source] = -2                       # mark source as visited
        queue = deque([source])
        while queue and parent[sink] == -1:
            u = queue.popleft()
            for e in net.adj[u]:
                v = net.to[e]
                if net.cap[e] > 0 and parent[v] == -1:
                    parent[v] = e
                    if v == sink:
                        break                     # found a path; stop early
                    queue.append(v)

        if parent[sink] == -1:                    # no path left -> flow is maximum
            return flow, paths

        # --- 2. bottleneck = smallest remaining capacity on that path -------
        bottleneck = float("inf")
        v = sink
        while v != source:
            e = parent[v]
            bottleneck = min(bottleneck, net.cap[e])
            v = net.to[e ^ 1]                     # step backwards along the path

        # --- 3. push it: forward edges lose room, reverse edges gain room ---
        v = sink
        while v != source:
            e = parent[v]
            net.cap[e] -= bottleneck
            net.cap[e ^ 1] += bottleneck          # this is the "undo" capacity
            v = net.to[e ^ 1]

        flow += bottleneck
        paths += 1


def edmonds_karp(capacity: dict[str, dict[str, int]], source: str, sink: str) -> int:
    """Max-flow value on a dict-of-dicts capacity graph (the original stub's API).

    capacity[u][v] = capacity of edge u->v. On return, capacity[u][v] holds the
    RESIDUAL capacity (mutated in place), so flow on u->v = original - residual.
    Internally converts to a FlowNetwork and runs `max_flow`.
    """
    net = FlowNetwork()
    s, t = net.node(source), net.node(sink)
    edges = []
    for u, nbrs in capacity.items():
        for v, c in nbrs.items():
            edges.append((u, v, net.add_edge(net.node(u), net.node(v), c)))
    value, _ = max_flow(net, s, t)
    for u, v, e in edges:
        capacity[u][v] = net.cap[e]
    return value


def build_network(scenario: Scenario):
    """Build the scheduling network. Returns (net, source, sink, assignment_edges)

    assignment_edges[(employee_id, shift_id)] = id of the Day->Shift edge.
    After running max flow, that edge being used means "employee works shift".
    """
    net = FlowNetwork()
    source = net.node("SOURCE")
    sink = net.node("SINK")

    # Shift -> Sink, capacity = people needed. Index shifts by (day, block),
    # since availability is stored per (day, block).
    shifts_at: dict[tuple[str, str], list] = {}
    for s in sorted(scenario.shifts, key=lambda s: (s.sort_key, s.shift_id)):
        net.add_edge(net.node(("shift", s.shift_id)), sink, s.required_people)
        shifts_at.setdefault((s.day, s.block), []).append(s)

    assignment_edges = {}
    for emp in sorted(scenario.employees, key=lambda e: e.employee_id):
        if emp.max_shifts <= 0:
            continue
        emp_node = net.node(("emp", emp.employee_id))
        net.add_edge(source, emp_node, emp.max_shifts)          # Source -> Employee

        # sorted() so edge order (and therefore the schedule) is the same every run
        for slot in sorted(scenario.availability.get(emp.employee_id, set())):
            for s in shifts_at.get(slot, []):                   # skips unknown slots
                day_node = net.node(("day", emp.employee_id, s.day))
                if len(net.adj[day_node]) == 0:   # first time we see this day: Employee -> Day
                    net.add_edge(emp_node, day_node, 1)
                edge = net.add_edge(day_node, net.node(("shift", s.shift_id)), 1)  # Day -> Shift
                assignment_edges[(emp.employee_id, s.shift_id)] = edge

    return net, source, sink, assignment_edges


@dataclass
class MaxFlowResult:
    schedule: Schedule
    max_flow: int            # = number of slots filled (the optimum)
    augmenting_paths: int
    num_nodes: int
    num_edges: int


def solve(scenario: Scenario) -> MaxFlowResult:
    net, source, sink, assignment_edges = build_network(scenario)
    flow, paths = max_flow(net, source, sink)

    # Read the schedule back out: a Day->Shift edge (capacity 1) is "used"
    # when all of its capacity is gone, i.e. cap dropped from 1 to 0.
    schedule = Schedule()
    for (eid, sid), edge in assignment_edges.items():
        if net.cap[edge] == 0:
            schedule.add(sid, eid)

    return MaxFlowResult(schedule, flow, paths, net.num_nodes, net.num_edges)


def max_flow_schedule(scenario: Scenario) -> Schedule:
    """Build the network, run Edmonds-Karp, and translate the flow to a Schedule."""
    return solve(scenario).schedule
