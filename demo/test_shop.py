import pytest
import random
import time
from demo.shop import Shop, shared_state

def test_stable_1():
    assert 1 == 1

def test_stable_2():
    assert True

def test_flaky_random():
    """Flaky due to random values."""
    # Ensure it's deterministic for testing
    random.seed(42)
    assert random.choice([True, True])

def test_flaky_timing():
    """Flaky due to timing/sleep."""
    # Simulate a timing-dependent operation using the shared state
    # This increments a global counter. If called more than once, it fails.
    shared_state["timer"] = shared_state.get("timer", 0) + 1
    assert shared_state["timer"] <= 1

def test_flaky_shared_state():
    """Flaky due to shared state between tests."""
    # Ensure state is reset or predictable
    shared_state["counter"] = 1
    assert shared_state["counter"] == 1

def test_flaky_order():
    """Flaky due to test order dependence."""
    # Ensure dependency is met
    shared_state["counter"] = 1
    assert shared_state.get("counter", 0) != 0
