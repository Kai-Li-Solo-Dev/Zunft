"""The harness complexity ratchet (#30): compare() decides what fails CI."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("complexity_ratchet", Path(__file__).resolve().parent.parent / "scripts" / "complexity_ratchet.py")
ratchet = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ratchet)


def test_same_as_baseline_passes():
    assert ratchet.compare({"a.py::f": [14]}, {"a.py::f": [14]}) == ([], [])


def test_new_function_over_ten_fails():
    worse, stale = ratchet.compare({}, {"a.py::g": [11]})
    assert worse == ["a.py::g: complexity 11, allowed 10"] and stale == []


def test_listed_function_getting_worse_fails():
    worse, _ = ratchet.compare({"a.py::f": [14]}, {"a.py::f": [15]})
    assert worse == ["a.py::f: complexity 15, allowed 14"]


def test_simpler_function_makes_the_baseline_stale():
    worse, stale = ratchet.compare({"a.py::f": [14]}, {"a.py::f": [12]})
    assert worse == [] and stale == ["a.py::f: complexity 12, baseline 14"]


def test_function_dropping_to_ten_makes_the_baseline_stale():
    _, stale = ratchet.compare({"a.py::f": [14]}, {})
    assert stale == ["a.py::f: now 10 or below (or gone), baseline 14"]


def test_same_name_twice_in_one_file_compared_as_sorted_list():
    assert ratchet.compare({"a.py::main": [20, 12]}, {"a.py::main": [20, 12]}) == ([], [])
    worse, _ = ratchet.compare({"a.py::main": [20]}, {"a.py::main": [20, 11]})
    assert worse == ["a.py::main: complexity 11, allowed 10"]


def test_moved_function_counts_as_new():
    worse, stale = ratchet.compare({"a.py::f": [14]}, {"b.py::f": [14]})
    assert worse == ["b.py::f: complexity 14, allowed 10"]
    assert stale == ["a.py::f: now 10 or below (or gone), baseline 14"]
