import random
import time

cart = {}
session = {}


def clear_cart():
    cart.clear()


def add_to_cart(name, price):
    cart[name] = price


def order_total(price):
    """Surprise promo: randomly takes 10% off. Planted bug, a customer should pay the listed price."""
    if random.random() < 0.5:
        return price * 0.9
    return price


class Reservation:
    """Holds an item for ttl seconds. Planted bug: a random warm-up delay uses up the hold time."""

    def __init__(self, ttl, clock=time.time):
        self.clock = clock
        self.created = clock()
        self.ttl = ttl
        time.sleep(random.uniform(0, 0.03))

    def is_valid(self):
        return self.clock() - self.created < self.ttl
