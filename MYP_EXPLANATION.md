# How KANTEEN works – a simple explanation

This file explains the main ideas so you can describe the project in your own words.

## The big picture

```
Browser (HTML + CSS + JS)  ⇄  Flask (app.py, Python)  ⇄  SQLite (kanteen.db)
      what you see              the "brain"                the memory
```

1. You open a page, for example `/cart`. The browser sends a **request** to Flask.
2. Flask runs the Python function for that address (a **route**).
3. The function reads from or writes to the **database**.
4. Flask fills an HTML **template** with the data and sends the page back.

## Flask

Flask is a Python library for making websites. A **route** connects a web address to a function:

```python
@app.route("/orders")
def my_orders():
    ...
    return render_template("orders.html", orders=orders)
```

- `GET` requests **show** a page. `POST` requests **change** something (add to cart, place an order).
- `render_template` takes an HTML file from `templates/` and fills in the <code>&#123;&#123; ... &#125;&#125;</code> parts. This is
  **Jinja**, a template language.
- `session` is a small, signed cookie in the browser. KANTEEN keeps the **cart** and your random
  **student ID** there.
- `flash(...)` shows a one-time message, like "Added Soup to your cart."

## SQLite (the database)

SQLite stores data in a single file, `kanteen.db`, using **tables**, which work like spreadsheets:

| Table | What one row means |
|---|---|
| `products` | one food item: name, price, category, stock, available or not |
| `pickup_slots` | one break: start, end, label, capacity |
| `orders` | one order: pickup code, break, date, status, total, student ID |
| `order_items` | one line of an order, for example "2 × Soup at 900 ₸" |
| `staff_users` | one staff member: username and **hashed** password |

The app talks to the database with **SQL**, for example:
`SELECT * FROM products WHERE id = ?`. The `?` is filled in safely by Python, which protects the app against
"SQL injection".

## Lists

Lists hold several things in order. KANTEEN uses them for:
- `SAMPLE_PRODUCTS`: the starting menu (a list of dictionaries)
- `PICKUP_SLOTS`: the 10 breaks
- `STATUSES`: the five order statuses, in order
- `CATEGORIES`: Meals, Snacks, Drinks
- the lines of your cart, built by `build_cart_lines()`

## Loops

Loops repeat code for each item in a list. Examples in `app.py`:
- **Seeding the menu:** `for item in SAMPLE_PRODUCTS:` inserts each item into the database.
- **Filtering the menu:** in `index()`, the loop checks every product and skips those that don't match the
  category or the search text.
- **Building the cart:** `for product_id, quantity in cart.items():` looks up each price in the database and
  adds up the total.
- **Checking an order:** `place_order()` loops through the cart and stops if anything is sold out or there
  isn't enough of it.
- **Counting statuses:** the staff dashboard loops through orders to count how many are "Preparing" and so on.
- Templates loop too: <code>&#123;% for product in products %&#125;</code> draws one card per product.
- `app.js` loops through the food cards to hide the ones that don't match the search.

## The cart

The cart is a **dictionary** saved in the session: `{"3": 2, "8": 1}`, which means 2 of product 3 and 1 of
product 8. Only IDs and quantities are stored. **Prices are always read from the database**, so a student
cannot change a price in the browser and pay less. Quantities must be at least 0. They also cannot be more than
the stock, or more than 10 of one item.

## Orders and the transaction

When you press **Place order**, `place_order()`:
1. starts a **transaction** (`BEGIN IMMEDIATE`), which locks the database for a moment
2. checks the break: it must be real, not started and not full
3. checks every item: it must exist, be available and have enough stock
4. makes a random 4-character **pickup code**, such as `K7HQ`, using letters that are hard to confuse
5. saves the order and its items
6. reduces the stock (`UPDATE products SET stock = stock - ? WHERE ... AND stock >= ?`)
7. `COMMIT` saves everything. If anything fails, `ROLLBACK` undoes all of it.

The transaction means an order is saved **completely or not at all**. Two students can never both buy the
last sandwich.

## Pickup slots

Each break has a **capacity**, for example 15 orders for a lunch slot. To check whether a slot is full, the
app counts the orders for that break and day that are not cancelled. If the count has reached the capacity,
the slot is disabled on the checkout page **and** refused by the server. Breaks that have already started
today are also disabled.

## Inventory (stock)

- Stock goes **down** when an order is placed.
- Stock goes **back up** when an order is cancelled, by the student or by staff (`restore_stock()`).
- An item is **sold out** when its stock is 0 or staff untick "Available". Its button is disabled, and the
  server also refuses to add it to the cart.

## Order statuses

`Order placed → Preparing → Ready for pickup → Picked up`, or `Cancelled`.
"Picked up" and "Cancelled" are **final** and cannot be changed again.

## Security ideas

- **Password hashing:** staff passwords are turned into a scrambled hash with `generate_password_hash`. At
  login, `check_password_hash` compares the hashes. The real password is never stored.
- **Environment variables:** `SECRET_KEY` and the first staff login are read from the computer's settings,
  not written in the code.
- **CSRF token:** each form has a hidden random token, and the server checks it on every POST. This stops
  another website from secretly submitting forms to KANTEEN.
- **Staff-only pages** use the `@staff_required` decorator. It sends you to the login page if you are not
  logged in.

## The main files

| File | What it does |
|---|---|
| `app.py` | everything on the server: setup, database, helpers, all routes |
| `create_admin.py` | makes or resets a staff account from the terminal |
| `templates/base.html` | the layout shared by every page (header, navigation, messages) |
| `templates/index.html` | the menu with filters |
| `templates/cart.html`, `checkout.html`, `confirmation.html` | ordering steps |
| `templates/orders.html` | My Orders |
| `templates/login.html`, `admin.html` | staff login and dashboard |
| `public/css/style.css` | the look: colours, layout, phone and desktop versions |
| `public/js/app.js` | instant filtering and cart +/− buttons |
| `tests/test_app.py` | automated tests that check the app works |
