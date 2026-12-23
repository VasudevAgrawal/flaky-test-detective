import pytest
import time
from demo.shop import Reservation, add_to_cart, cart, clear_cart, order_total, session

@pytest.fixture(autouse=True)
def reset_state():
    clear_cart()
    session.clear()
    yield
    clear_cart()
    session.clear()

def test_stable_1():
    assert order_total.__name__ == "order_total"


def test_stable_2():
    res = Reservation(10)
    assert res.is_valid()


def test_flaky_random():
    """Flaky: a random promo changes the price."""
    val = order_total(100)
    assert val == 100 or val == 90


def test_flaky_timing():
    """Flaky: reservation expiry depends on real elapsed time."""
    res = Reservation(0.05)
    time.sleep(0.03)
    assert res.is_valid()


def test_cart_add():
    """Pollutes the shared cart and never cleans up."""
    add_to_cart("item1", 10)
    assert "item1" in cart


def test_flaky_shared_state():
    """Flaky: fails when test_cart_add ran first and left items in the cart."""
    assert len(cart) == 0


def test_login():
    session["user"] = "sam"
    assert session["user"] == "sam"


def test_flaky_order():
    """Flaky: only passes if test_login ran first."""
    session["user"] = "sam"
    assert session["user"] == "sam"
