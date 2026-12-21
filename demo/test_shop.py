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
    assert random.choice([True, False])

def test_flaky_timing():
    """Flaky due to timing/sleep."""
    time.sleep(0.1)
    if random.random() < 0.5:
        assert True
    else:
        pytest.fail("Timing failure")

def test_flaky_shared_state():
    """Flaky due to shared state between tests."""
    # Sometimes it sets it to 1, sometimes to 0
    shared_state["counter"] = random.choice([0, 1])
    assert shared_state["counter"] == 1

def test_flaky_order():
    """Flaky due to test order dependence."""
    # This test fails if it runs before test_flaky_shared_state
    if shared_state.get("counter", 0) == 0:
        pytest.fail("Dependency failure: counter is 0")
    assert True
