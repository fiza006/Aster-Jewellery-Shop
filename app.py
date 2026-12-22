from collections import Counter
from decimal import Decimal, InvalidOperation
from functools import wraps
from hmac import compare_digest
from pathlib import Path
import argparse
import os
import secrets
import threading
import webbrowser

from dotenv import load_dotenv
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error, IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from db import close_db, first, rows, transaction, write

ROOT = Path(__file__).resolve().parent

class InputError(ValueError):
    pass

def required(name, label, maximum):
    value = request.form.get(name, "").strip()
    if not 1 <= len(value) <= maximum:
        raise InputError(f"{label} is required (maximum {maximum} characters).")
    return value

def number(raw, label, minimum, maximum, decimals=0):
    try:
        n = Decimal(raw)
        q = Decimal(10) ** -decimals
        if not n.is_finite() or not minimum <= n <= maximum or n != n.quantize(q):
            raise InvalidOperation
        return n if decimals else int(n)
    except (InvalidOperation, ValueError, TypeError):
        raise InputError(f"Enter a valid {label}.")

def local_secret(instance):
    instance.mkdir(exist_ok=True, parents=True)
    dest = instance / "session.key"
    try:
        with dest.open("x", encoding="ascii") as file:
            file.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    return dest.read_text(encoding="ascii")

def create_app(config=None):
    load_dotenv(ROOT / ".env")
    app = Flask(__name__)
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
        TRUSTED_HOSTS=["localhost", "127.0.0.1"], MAX_CONTENT_LENGTH=65536,
        MYSQL=dict(host=os.getenv("DB_HOST", "127.0.0.1"), port=int(os.getenv("DB_PORT", "3306")),
                   user=os.getenv("DB_USER", "jewellery_app"), password=os.getenv("DB_PASSWORD", ""),
                   database=os.getenv("DB_NAME", "jewellery_shop"), connection_timeout=5),
    )
    if config:
        app.config.update(config)
    if not app.secret_key:
        app.secret_key = os.getenv("SECRET_KEY") or local_secret(Path(app.instance_path))
    app.teardown_appcontext(close_db)
    app.jinja_env.filters["money"] = lambda value: f"PKR {value:,.2f}"

    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_urlsafe(32)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def verify_form():
        if request.method == "POST":
            expected = session.get("_csrf")
            supplied = request.form.get("_csrf", "")
            if not expected or not compare_digest(expected.encode(), supplied.encode()):
                abort(400, "This form expired. Go back, refresh the page and try again.")

    @app.after_request
    def response_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; form-action 'self'; "
            "frame-ancestors 'none'; base-uri 'none'"
        )
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(Error)
    def database_problem(error):
        app.logger.error("MySQL error %s", error.errno)
        return render_template("problem.html", title="Could not complete that action",
            note="Check that MySQL is running, .env has the correct credentials, and sql/setup.sql has been run. "
                 "If you were saving an order, open Orders to check its status before trying again."), 503

    @app.errorhandler(400)
    @app.errorhandler(404)
    def browser_problem(error):
        return render_template("problem.html", title="This page could not be opened", note=error.description), error.code

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("admin"):
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapped

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if session.get("admin"):
            return redirect(url_for("overview"))
        existing = first("SELECT id,username,password_hash FROM admins LIMIT 1")
        setup = existing is None
        if request.method == "POST":
            try:
                user = required("username", "Username", 40)
                password = request.form.get("password", "")
                if not 8 <= len(password) <= 128:
                    raise InputError("Use a password with 8 to 128 characters.")
                if setup:
                    if password != request.form.get("confirm"):
                        raise InputError("The passwords do not match.")
                    try:
                        _, admin_id = write("INSERT INTO admins(username,password_hash) VALUES(%s,%s)",
                            (user,generate_password_hash(password)))
                    except IntegrityError:
                        raise InputError("An administrator already exists. Reload and sign in.")
                else:
                    if user.casefold() != existing["username"].casefold() or not check_password_hash(existing["password_hash"], password):
                        raise InputError("Username or password is incorrect.")
                    admin_id, user = existing["id"], existing["username"]
                session.clear()
                session["admin"] = admin_id
                session["username"] = user
                return redirect(url_for("overview"))
            except InputError as error:
                flash(str(error), "error")
        return render_template("login.html", setup=setup, title="Create administrator" if setup else "Sign in")

    @app.post("/logout")
    @login_required
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.get("/")
    @login_required
    def overview():
        summary = first("""SELECT (SELECT COUNT(*) FROM jewellery) AS pieces,
            (SELECT COUNT(*) FROM customers) AS customers,
            (SELECT COUNT(*) FROM shop_orders WHERE status='Placed') AS orders,
            (SELECT COUNT(*) FROM jewellery WHERE stock<=3) AS low_stock""")
        low = rows("SELECT id,sku,name,stock FROM jewellery WHERE stock<=3 ORDER BY stock,name LIMIT 6")
        recent = rows("""SELECT o.id,o.status,o.total_pkr,c.name FROM order_totals o
                         JOIN customers c ON c.id=o.customer_id ORDER BY o.id DESC LIMIT 5""")
        return render_template("overview.html", title="Overview", summary=summary, low=low, recent=recent)

    @app.get("/jewellery")
    @login_required
    def jewellery():
        q = request.args.get("q", "").strip()[:100]
        data = rows("""SELECT * FROM jewellery
          WHERE LOCATE(%s,CONCAT_WS(' ',sku,name,category,metal))>0 ORDER BY name,id""", (q,))
        return render_template("listing.html", title="Jewellery", kind="jewellery", q=q, data=data)

    @app.route("/jewellery/new", methods=["GET", "POST"])
    @app.route("/jewellery/<int:item_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_jewellery(item_id=None):
        item = first("SELECT * FROM jewellery WHERE id=%s", (item_id,)) if item_id else {}
        if item is None:
            abort(404)
        title = "Edit jewellery" if item_id else "Add jewellery"
        if request.method == "POST":
            try:
                values = (required("sku", "SKU", 24).upper(), required("name", "Item name", 80),
                          required("category", "Category", 40), required("metal", "Metal", 40),
                          number(request.form.get("weight_grams"), "weight", Decimal(".001"), 100000, 3),
                          number(request.form.get("price_pkr"), "price", Decimal(".01"), 10000000, 2),
                          number(request.form.get("stock"), "stock quantity", 0, 1000000))
                if item_id:
                    write("""UPDATE jewellery SET sku=%s,name=%s,category=%s,metal=%s,
                             weight_grams=%s,price_pkr=%s,stock=%s WHERE id=%s""", (*values,item_id))
                else:
                    write("""INSERT INTO jewellery(sku,name,category,metal,weight_grams,price_pkr,stock)
                             VALUES(%s,%s,%s,%s,%s,%s,%s)""", values)
                flash("Jewellery saved.", "success")
                return redirect(url_for("jewellery", q=values[0]))
            except InputError as error:
                flash(str(error), "error")
            except IntegrityError as error:
                if error.errno != 1062:
                    raise
                flash("That SKU already exists. Choose a unique SKU.", "error")
            item = request.form
        return render_template("edit.html", title=title, record=item, kind="jewellery")

    @app.get("/customers")
    @login_required
    def customers():
        q = request.args.get("q", "").strip()[:100]
        data = rows("""SELECT * FROM customers
            WHERE LOCATE(%s,CONCAT_WS(' ',name,phone,email))>0 ORDER BY name,id""", (q,))
        return render_template("listing.html", title="Customers", kind="customers", q=q, data=data)

    @app.route("/customers/new", methods=["GET", "POST"])
    @app.route("/customers/<int:customer_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_customer(customer_id=None):
        item = first("SELECT * FROM customers WHERE id=%s",(customer_id,)) if customer_id else {}
        if item is None:
            abort(404)
        title = "Edit customer" if customer_id else "Add customer"
        if request.method == "POST":
            try:
                name = required("name", "Customer name", 80)
                phone = required("phone", "Phone", 32)
                email = request.form.get("email", "").strip()
                if len(email)>120 or (email and (email.count("@")!=1 or not all(email.split("@")) or any(c.isspace() for c in email))):
                    raise InputError("Enter a valid email address or leave it blank.")
                if customer_id:
                    write("UPDATE customers SET name=%s,phone=%s,email=%s WHERE id=%s", (name,phone,email,customer_id))
                else:
                    write("INSERT INTO customers(name,phone,email) VALUES(%s,%s,%s)", (name,phone,email))
                flash("Customer saved.", "success")
                return redirect(url_for("customers", q=name))
            except InputError as error:
                flash(str(error), "error")
            item = request.form
        return render_template("edit.html", title=title, record=item, kind="customers")

    @app.get("/orders")
    @login_required
    def orders():
        data = rows("""SELECT o.*,c.name FROM order_totals o
            JOIN customers c ON c.id=o.customer_id ORDER BY o.id DESC""")
        return render_template("orders.html", title="Orders", data=data)

    @app.route("/orders/new", methods=["GET", "POST"])
    @login_required
    def new_order():
        selected = []
        if request.method == "POST":
            ids, qtys = request.form.getlist("item_id"),request.form.getlist("quantity")
            selected = list(zip(ids,qtys))[:50]
            try:
                customer_id = number(request.form.get("customer_id"), "customer", 1, 2**63-1)
                if not 1 <= len(ids) <= 50 or len(ids) != len(qtys):
                    raise InputError("Add between 1 and 50 order lines.")
                cart = Counter()
                for item,qty in selected:
                    cart[number(item,"jewellery item",1,2**63-1)] += number(qty,"quantity",1,1000)
                if max(cart.values()) > 1000:
                    raise InputError("The total quantity of a single item cannot exceed 1,000.")
                with transaction():
                    if not first("SELECT id FROM customers WHERE id=%s",(customer_id,)):
                        raise InputError("Choose an existing customer.")
                    _, oid = write("INSERT INTO shop_orders(customer_id) VALUES(%s)",(customer_id,))
                    for iid, qty in sorted(cart.items()):
                        # Read a locked snapshot so price and stock cannot change during this order.
                        item = first("""SELECT sku,name,price_pkr,stock FROM jewellery
                                        WHERE id=%s FOR UPDATE""", (iid,))
                        if not item or item["stock"] < qty:
                            label = item["name"] if item else "one of the selected items"
                            raise InputError(f"Not enough stock for {label}. No items were deducted.")
                        write("""INSERT INTO order_items(order_id,jewellery_id,sku_at_order,name_at_order,quantity,unit_price_pkr)
                                 VALUES(%s,%s,%s,%s,%s,%s)""",
                              (oid,iid,item["sku"],item["name"],qty,item["price_pkr"]))
                        write("UPDATE jewellery SET stock=stock-%s WHERE id=%s",(qty,iid))
                flash("Order saved and stock updated.", "success")
                return redirect(url_for("order_detail", order_id=oid))
            except InputError as error:
                flash(str(error), "error")
        return render_template("new_order.html", title="New order", selected=selected or [("",1)],
            customers=rows("SELECT id,name,phone FROM customers ORDER BY name,id"),
            items=rows("SELECT id,sku,name,price_pkr,stock FROM jewellery WHERE stock>0 ORDER BY name,id"))

    @app.get("/orders/<int:order_id>")
    @login_required
    def order_detail(order_id):
        order = first("""SELECT o.*,c.name FROM order_totals o
            JOIN customers c ON c.id=o.customer_id WHERE o.id=%s""",(order_id,))
        if not order:
            abort(404)
        lines = rows("SELECT * FROM order_items WHERE order_id=%s ORDER BY sku_at_order",(order_id,))
        return render_template("order_detail.html", title=f"Order #{order_id:04d}", order=order, lines=lines)

    @app.post("/orders/<int:order_id>/cancel")
    @login_required
    def cancel_order(order_id):
        try:
            with transaction():
                changed, _ = write("UPDATE shop_orders SET status='Cancelled' WHERE id=%s AND status='Placed'",(order_id,))
                if changed != 1:
                    raise InputError("Only an existing placed order can be cancelled.")
                for line in rows("SELECT jewellery_id,quantity FROM order_items WHERE order_id=%s ORDER BY jewellery_id",(order_id,)):
                    write("UPDATE jewellery SET stock=stock+%s WHERE id=%s",(line["quantity"],line["jewellery_id"]))
            flash("Order cancelled and stock restored.", "success")
        except InputError as error:
            flash(str(error), "error")
        return redirect(url_for("order_detail",order_id=order_id))

    return app

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the local Jewellery Shop coursework app.")
    parser.add_argument("--open-browser", action="store_true")
    args = parser.parse_args()
    application = create_app()
    port = int(os.getenv("APP_PORT", "5000"))
    if args.open_browser:
        threading.Timer(1.2, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    application.run(host="127.0.0.1", port=port, debug=False)
