from datetime import datetime

STATUSES = ["Pending", "Preparing", "Ready", "Completed"]
ORDER_TYPES = ["Dine-in", "Takeout"]
PAYMENT_METHODS = ["Cash", "GCash"]

# Promo codes: percent off or fixed amount off, with an optional minimum order
PROMOS = {
    "SAMIT10": {"type": "percent", "value": 10, "min_order": 0},
    "SAVE20":  {"type": "fixed",   "value": 20, "min_order": 150},
}


class MenuItem:

    def __init__(self, item_id, name, price, image="placeholder.jpg",
                 available=True, category="Others"):
        self.item_id = item_id
        self.name = name
        self.price = price
        self.image = image
        self.available = available
        self.category = category


class Order:
    """The customer's current cart."""

    def __init__(self):
        self.items = {}

    def add_item(self, menu_item, quantity):
        if not menu_item.available:
            raise ValueError(f"Sorry, {menu_item.name} is not available.")
        if not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("Quantity must be a whole number greater than 0.")

        if menu_item.item_id in self.items:
            self.items[menu_item.item_id]["qty"] += quantity
        else:
            self.items[menu_item.item_id] = {"item": menu_item, "qty": quantity}

    def set_quantity(self, item_id, quantity):
        """Set an exact quantity. 0 removes the item."""
        if item_id not in self.items:
            raise ValueError("That item is not in your order.")
        if not isinstance(quantity, int) or quantity < 0:
            raise ValueError("Quantity must be a whole number, 0 or more.")
        if quantity == 0:
            del self.items[item_id]
        else:
            self.items[item_id]["qty"] = quantity

    def remove_item(self, item_id):
        if item_id not in self.items:
            raise ValueError("That item is not in your order.")
        del self.items[item_id]

    def get_lines(self):
        return [
            (entry["item"], entry["qty"], entry["item"].price * entry["qty"])
            for entry in self.items.values()
        ]

    def calculate_total(self):
        return sum(line_total for _, _, line_total in self.get_lines())

    def is_empty(self):
        return not self.items

    def reset(self):
        self.items.clear()


def apply_promo(code, subtotal):
    """Return (discount, cleaned_code). Raises ValueError if the code is bad."""
    code = (code or "").strip().upper()
    if not code:
        return 0, ""
    promo = PROMOS.get(code)
    if promo is None:
        raise ValueError("Invalid promo code.")
    if subtotal < promo["min_order"]:
        raise ValueError(f"{code} needs a minimum order of ₱{promo['min_order']}.")
    if promo["type"] == "percent":
        discount = round(subtotal * promo["value"] / 100, 2)
    else:
        discount = min(promo["value"], subtotal)
    return discount, code


class PlacedOrder:
    """A finalized order (used for the receipt and status tracker)."""

    def __init__(self, order_id, customer_name, order_type, payment_method,
                 lines, subtotal, promo_code, discount):
        self.order_id = order_id
        self.customer_name = customer_name
        self.order_type = order_type
        self.payment_method = payment_method
        self.lines = lines            # list of (name, qty, unit_price, line_total)
        self.subtotal = subtotal
        self.promo_code = promo_code
        self.discount = discount
        self.total = subtotal - discount
        self.status = STATUSES[0]
        self.created_at = datetime.now()

    def advance_status(self):
        index = STATUSES.index(self.status)
        if index == len(STATUSES) - 1:
            raise ValueError("This order is already completed.")
        self.status = STATUSES[index + 1]


PLACED_ORDERS = {}   # order_id -> PlacedOrder (in memory)


def place_order(cart, customer_name, order_type, payment_method, promo_code):
    if cart.is_empty():
        raise ValueError("Your order is empty.")
    customer_name = customer_name.strip()
    if not customer_name:
        raise ValueError("Please enter your name.")
    if order_type not in ORDER_TYPES:
        raise ValueError("Please choose an order type.")
    if payment_method not in PAYMENT_METHODS:
        raise ValueError("Please choose a payment method.")

    subtotal = cart.calculate_total()
    discount, code = apply_promo(promo_code, subtotal)

    lines = [(item.name, qty, item.price, line_total)
             for item, qty, line_total in cart.get_lines()]
    order_id = str(len(PLACED_ORDERS) + 1)
    placed = PlacedOrder(order_id, customer_name, order_type, payment_method,
                         lines, subtotal, code, discount)
    PLACED_ORDERS[order_id] = placed
    cart.reset()
    return placed


MENU = {
    "1": MenuItem("1", "Strawberry Glaze Donut", 45,  "strawberry-donut.jpg",   category="Pastries"),
    "2": MenuItem("2", "Iced Caramel Latte",     120, "caramel-latte.jpg",      category="Drinks"),
    "3": MenuItem("3", "Cheesy Ham Sandwich",    85,  "ham-sandwich.jpg",       category="Sandwiches"),
    "4": MenuItem("4", "Choco Lava Cake",        95,  "choco-lava.jpg",         category="Pastries"),
    "5": MenuItem("5", "Berry Cream Frappe",     130, "berry-frappe.jpg",       category="Drinks"),
    "6": MenuItem("6", "Matcha Cheesecake",      110, "matcha-cheesecake.jpg",  available=False, category="Pastries"),
}