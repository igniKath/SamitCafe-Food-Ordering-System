from flask import Flask, render_template, request, redirect, url_for, flash
from models import (Order, MENU, PLACED_ORDERS, place_order,
                    STATUSES, ORDER_TYPES, PAYMENT_METHODS)

app = Flask(__name__)
app.secret_key = "samitcafe-dev-key"   

order = Order()   


def parse_quantity(text):
    try:
        return int(text.strip())
    except ValueError:
        raise ValueError("Quantity must be a whole number.")


# ---------- Menu (with categories + search) ----------
@app.route("/")
def home():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()

    items = [
        item for item in MENU.values()
        if (not q or q.lower() in item.name.lower())
        and (not category or item.category == category)
    ]
    categories = sorted({item.category for item in MENU.values()})
    return render_template("index.html", menu=items, order=order,
                           categories=categories, q=q,
                           selected_category=category)


@app.route("/add", methods=["POST"])
def add():
    item_id = request.form.get("item_id", "")
    item = MENU.get(item_id)
    if item is None:
        flash("Please choose an item from the menu.", "error")
        return redirect(url_for("home"))

    try:
        quantity = parse_quantity(request.form.get("quantity", ""))
        order.add_item(item, quantity)
        flash(f"Added {quantity} x {item.name}.", "success")
    except ValueError as err:
        flash(str(err), "error")

    return redirect(url_for("home"))   # POST/Redirect/GET


# ---------- Cart ----------
@app.route("/cart")
def cart():
    return render_template("cart.html", order=order)


@app.route("/update/<item_id>", methods=["POST"])
def update(item_id):
    try:
        quantity = parse_quantity(request.form.get("quantity", ""))
        order.set_quantity(item_id, quantity)
        flash("Cart updated.", "success")
    except ValueError as err:
        flash(str(err), "error")
    return redirect(url_for("cart"))


@app.route("/remove/<item_id>", methods=["POST"])
def remove(item_id):
    try:
        order.remove_item(item_id)
        flash("Item removed.", "success")
    except ValueError as err:
        flash(str(err), "error")
    return redirect(url_for("cart"))


@app.route("/reset", methods=["POST"])
def reset():
    order.reset()
    flash("Order cleared.", "success")
    return redirect(url_for("home"))


# ---------- Checkout + Receipt ----------
@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    if order.is_empty():
        flash("Your order is empty. Add something first.", "error")
        return redirect(url_for("home"))

    if request.method == "POST":
        try:
            placed = place_order(
                order,
                request.form.get("customer_name", ""),
                request.form.get("order_type", ""),
                request.form.get("payment_method", ""),
                request.form.get("promo_code", ""),
            )
            flash("Order placed!", "success")
            return redirect(url_for("receipt", order_id=placed.order_id))
        except ValueError as err:
            flash(str(err), "error")

    return render_template("checkout.html", order=order,
                           order_types=ORDER_TYPES,
                           payment_methods=PAYMENT_METHODS)


@app.route("/receipt/<order_id>")
def receipt(order_id):
    placed = PLACED_ORDERS.get(order_id)
    if placed is None:
        flash("Order not found.", "error")
        return redirect(url_for("home"))
    return render_template("receipt.html", placed=placed)


# ---------- Order status tracker ----------
@app.route("/orders")
def orders():
    all_orders = sorted(PLACED_ORDERS.values(),
                        key=lambda o: int(o.order_id), reverse=True)
    return render_template("orders.html", orders=all_orders, statuses=STATUSES)


@app.route("/orders/<order_id>/advance", methods=["POST"])
def advance(order_id):
    placed = PLACED_ORDERS.get(order_id)
    if placed is None:
        flash("Order not found.", "error")
        return redirect(url_for("orders"))
    try:
        placed.advance_status()
        flash(f"Order #{order_id} is now {placed.status}.", "success")
    except ValueError as err:
        flash(str(err), "error")
    return redirect(url_for("orders"))


# ---------- Sales summary ----------
@app.route("/sales")
def sales():
    placed_orders = list(PLACED_ORDERS.values())
    total_sales = sum(o.total for o in placed_orders)
    total_discounts = sum(o.discount for o in placed_orders)

    status_counts = {s: 0 for s in STATUSES}
    item_counts = {}
    for o in placed_orders:
        status_counts[o.status] += 1
        for name, qty, _, _ in o.lines:
            item_counts[name] = item_counts.get(name, 0) + qty

    best_seller = max(item_counts, key=item_counts.get) if item_counts else None
    return render_template("sales.html",
                           total_orders=len(placed_orders),
                           total_sales=total_sales,
                           total_discounts=total_discounts,
                           status_counts=status_counts,
                           best_seller=best_seller)


if __name__ == "__main__":
    app.run(debug=True)