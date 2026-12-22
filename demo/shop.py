class Shop:
    def __init__(self):
        self.inventory = {}
    
    def add_item(self, name, price):
        self.inventory[name] = price
    
    def get_price(self, name):
        return self.inventory.get(name)

shared_state = {"counter": 1}
