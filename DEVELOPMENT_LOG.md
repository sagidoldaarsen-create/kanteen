# Development log

**Honesty note:** an AI assistant (Claude, made by Anthropic) wrote this code, the tests and these documents
in one session on **29 November 2026**, working from a written project brief. This log records what was
actually done in that session. It does not describe work by the student. If you present this project, say
which parts you wrote, changed or tested yourself.

## What was built

1. **Checked the tools first.** The workspace had Python 3.13, Flask 3.1.3, Werkzeug 3.1.9 and pytest 9.1.1.
   Flask-WTF was **not** installed and could not be installed (no network for packages). So CSRF protection
   was written by hand in `app.py` with Python's `secrets` module. It also makes the idea easier to explain.
2. **Read Vercel's Flask documentation** (November 2026). Main findings:
   - Vercel looks for a Flask object named `app` in `app.py`
   - static files should go in a `public/` folder, not Flask's `static_folder`
   - functions can only write to `/tmp`, and files there belong to one function instance
   - Vercel says SQLite can't be used there for permanent storage

   Because of this, the static folder is `public/`, served at the site root, and the database uses
   `/tmp/kanteen.db` when the `VERCEL` variable is set.
3. **Wrote `app.py`:**
   - database tables: products, pickup_slots, orders, order_items, staff_users
   - automatic setup and sample data
   - menu page with category and search filters
   - session-based cart
   - checkout with a transaction (`BEGIN IMMEDIATE`)
   - pickup-slot capacity, pickup codes and My Orders
   - students can cancel an order while it is still "Order placed"
   - staff login, dashboard and product management
   - CSRF checks and error pages
4. **Wrote the templates, CSS (mobile-first, bottom navigation on phones), JavaScript** (instant filtering,
   cart +/− buttons) and **10 SVG illustrations** (logo, placeholder, 8 foods).
5. **Wrote `create_admin.py`** to create or reset a staff user with a hashed password.
6. **Wrote 27 pytest tests** and ran them.
7. **Ran the real server** and used a headless Chrome browser (Playwright) to click through the student flow
   (filter → add → cart +/− → checkout → confirmation → My Orders) and the staff flow (login → orders →
   change status → products). Screenshots were taken at phone size (390 px) and desktop size (1280 px).

## Problems actually found and changes made

| Problem found | How it was found | Change made |
|---|---|---|
| 3 of 27 tests failed with `no such table: products`. The tests read the database before any page had been opened, so the tables did not exist yet. | First `pytest` run | The test fixture now opens `/` once before each test, so the database is created. This was a problem in the tests, not in the app. After the fix, 27/27 passed. |
| The staff dashboard only showed **today's** orders. The browser test ran at 18:08, after all breaks had started, so the test order went to **tomorrow** and staff could not see it on the first screen. | Browser test (the status-change step could not find an order) | Added "Today / Tomorrow" quick buttons to the staff Orders tab. |
| After editing a template, the running server still showed the old page. | Browser test | Restarted the server. Flask caches templates when debug mode is off. |
| At checkout late in the day, all 10 "Today" breaks showed as greyed-out "Started" boxes, which looked cluttered. | Looking at the phone screenshot | When every break today has started, checkout now shows one short sentence instead. |
| On the confirmation page on a phone, the three info boxes (Pickup / Status / Total) were too narrow. | Looking at the phone screenshot | The boxes now stack on phones and sit side by side on wider screens. |
| On the staff Products tab, the column headings did not line up with the input boxes. | Looking at the desktop screenshot | Replaced them with one heading: "Price (₸) · Stock · On sale". |
| `create_admin.py` printed "Password updated" when it actually **created** a new user. This happened when `STAFF_USERNAME`/`STAFF_PASSWORD` were set, because database setup created the user first. | Running the script on an empty database | The script now creates only the tables first, then checks whether the user exists, then adds the sample data. Re-run: "created" on the first run, "updated" on the second, and only the new password works. |

## Testing actually performed

- `python -m pytest` → **27 passed** (final run; details in `TEST_REPORT.md`)
- Browser run through the main student and staff pages: no JavaScript console errors and no 500 errors in
  the server log
- `python app.py` started the server, and the homepage returned HTTP 200
- With `VERCEL=1`, the app chose `/tmp/kanteen.db` and secure cookies
- `create_admin.py`: rejected a short password, created a user, then reset the password

**Not done:** the app was not deployed to Vercel, and it was not tested by real students or staff.
