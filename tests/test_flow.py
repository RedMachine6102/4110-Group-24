"""Tests for flow.py: the raw algorithm, the network, and the schedules."""
import networkx as nx
import pytest

from shiftsmart.benchmark import benchmark_scenario
from shiftsmart.flow import FlowNetwork, build_network, edmonds_karp, max_flow, solve
from shiftsmart.generator import demo_scenario, generate_random
from shiftsmart.models import Scenario, Shift
from shiftsmart.validator import score, validate
from tests.helpers_graylon import ana_ben, emp


# ---------- 1. Edmonds-Karp on its own, on textbook-style graphs ----------

def test_simple_graph():
    # s -> a (3), s -> b (2), a -> b (1), a -> t (2), b -> t (3)   => max flow 5
    net = FlowNetwork()
    s, a, b, t = (net.node(x) for x in "sabt")
    net.add_edge(s, a, 3); net.add_edge(s, b, 2); net.add_edge(a, b, 1)
    net.add_edge(a, t, 2); net.add_edge(b, t, 3)
    assert max_flow(net, s, t)[0] == 5


def test_reverse_edges_graph():
    #   s->a, s->b, a->b, a->t, b->t all capacity 1  => max flow 2
    net = FlowNetwork()
    s, a, b, t = (net.node(x) for x in "sabt")
    for u, v in [(s, a), (s, b), (a, b), (a, t), (b, t)]:
        net.add_edge(u, v, 1)
    assert max_flow(net, s, t)[0] == 2


def test_no_path_means_zero_flow():
    net = FlowNetwork()
    s, t = net.node("s"), net.node("t")
    assert max_flow(net, s, t)[0] == 0


def test_dict_api_returns_value_and_residuals():
    cap = {"s": {"a": 3, "b": 2}, "a": {"b": 1, "t": 2}, "b": {"t": 3}}
    assert edmonds_karp(cap, "s", "t") == 5
    assert cap["s"]["a"] == 0 and cap["s"]["b"] == 0     # both source edges saturated


# ---------- 2. Scheduling behaviour ----------

def test_ana_ben_fills_both_shifts():
    r = solve(ana_ben())
    assert r.max_flow == 2
    assert r.schedule.by_shift() == {"MON": ["Ben"], "TUE": ["Ana"]}


def test_one_shift_per_day_is_enforced():
    sc = Scenario([emp("Ana", 5)],
                  [Shift("AM", "Mon", "morning", 1), Shift("PM", "Mon", "afternoon", 1)],
                  {"Ana": {("Mon", "morning"), ("Mon", "afternoon")}})
    r = solve(sc)
    assert r.max_flow == 1 and validate(sc, r.schedule) == []


def test_max_hours_is_enforced():
    sc = Scenario([emp("Ana", 2)],
                  [Shift(f"S{d}", d, "morning", 1) for d in ("Mon", "Tue", "Wed")],
                  {"Ana": {("Mon", "morning"), ("Tue", "morning"), ("Wed", "morning")}})
    assert solve(sc).max_flow == 2


def test_zero_max_hours_employee_never_scheduled():
    sc = Scenario([emp("Ana", 0)], [Shift("S1", "Mon", "morning", 1)],
                  {"Ana": {("Mon", "morning")}})
    assert solve(sc).max_flow == 0


def test_nobody_available_and_more_staff_than_needed():
    sc = Scenario([emp(f"E{i}", 3) for i in range(5)],
                  [Shift("S1", "Mon", "morning", 2), Shift("S2", "Tue", "morning", 1)],
                  {f"E{i}": {("Mon", "morning")} for i in range(5)})
    r = solve(sc)
    assert r.max_flow == 2
    assert "S2" not in r.schedule.by_shift()


def test_demo_fills_everything():
    sc = demo_scenario()
    r = solve(sc)
    assert validate(sc, r.schedule) == []
    assert score(sc, r.schedule)["coverage"] == 1.0
    assert r.schedule.by_shift()["S01"] == ["E02"]        # Bob takes Mon-morning
    assert r.schedule.by_shift()["S02"] == ["E01"]        # Alice takes Mon-afternoon


# ---------- 3. Cross-check against NetworkX ----------

@pytest.mark.parametrize("make", [generate_random, benchmark_scenario])
@pytest.mark.parametrize("n,seed", [(n, s) for n in (5, 20, 60, 150) for s in (1, 2, 3)])
def test_matches_networkx(make, n, seed):
    sc = make(seed, n)
    r = solve(sc)

    net, source, sink, _ = build_network(sc)
    G = nx.DiGraph()
    for u in range(net.num_nodes):
        for e in net.adj[u]:
            if e % 2 == 0:  # forward edges only (even ids)
                G.add_edge(u, net.to[e], capacity=net.cap[e] + net.cap[e ^ 1])
    assert r.max_flow == nx.maximum_flow_value(G, source, sink)
    assert validate(sc, r.schedule) == []
    assert score(sc, r.schedule)["filled"] == r.max_flow
