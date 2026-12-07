# Development and Change Log — KANTEEN

This log was updated from the project files and GitHub history. An AI coding assistant helped create and adjust the code and documents. I need to understand the Python code and be able to explain the features myself.

## Problem and purpose

Students have short school breaks, and waiting in the canteen queue can take up much of the break. KANTEEN is a Python Flask website for choosing food before a break, selecting a pickup time, and showing staff a pickup code. Staff can sign in to view orders and manage food stock.

## Development stages completed

1. **Plan the idea:** Focused the project on reducing the canteen queue. The pickup options use the break times from the timetable image provided for this project; lesson periods are not used as pickup times.
2. **Build the Python app:** Added a Flask app with a SQLite database, menu items, cart, checkout, order history, pickup codes, and staff pages. Python lists and loops are used to work with menu items, pickup times, cart items, and orders.
3. **Build the pages:** Added HTML templates, CSS styling, and JavaScript for menu search and filters. Added sold-out labels and a staff sign-in page.
4. **Set project limits:** Online payment is not connected because no school-approved payment service was provided. This demo does not collect card details.
5. **Publish and fix:** The first Vercel version showed an error because Flask could not find the pages in the expected folders and the page templates did not match the current Python route names and data. The HTML pages were put in templates/, CSS and JavaScript in public/, the templates were aligned with app.py, and the missing error page was added.

## Problems found and changes made

| Problem | Change made | Why it changed the project |
|---|---|---|
| The published site returned an error when Flask could not find the templates and the page fields did not match the routes in app.py. | Put templates and static files in the folders Flask expects, updated the template links and form fields, and added templates/error.html. | The Python app and its pages need to use the same file paths, route names, and data fields. |
| The early idea included instant payment. | Kept payment outside the demo; it says payment is not connected. | No school-approved payment provider was available, so the app should not request payment details. |
| The available timetable image showed lessons as well as breaks. | Used only break windows for pickup choices. | Students can collect food during breaks, not lessons. |
| Food photographs were not available. | Kept the simple built-in food illustrations. | This allowed the menu to work without collecting or adding photos. |

## Checks and improvements

On 30 November 2026, an AI assistant opened the published home page, cart, My Orders page, and staff sign-in page. They loaded. This confirmed that these pages are reachable; it was not a full test of placing an order or of staff changing an order.

A TEST_REPORT.md in the repository claims that 27 automated tests passed, but the current GitHub repository does not contain the tests/test_app.py file it refers to. Those results cannot be repeated from the current repository, so this log does not count them as verified here. No classmate or timed usability test is recorded.

**Before submitting:** personally place a sample order, check that the pickup code appears, and check that the staff page handles the order. Record what happened and any improvement below.

- My test and result: [write what you actually checked]
- Improvement after my test: [write what you changed, or say what still needs improvement]

## Compare with my original C.i plan / B.iv design

The teacher's final requirements PDF is available, but my completed personal C.i plan and B.iv design were not in the project files I could check. I should compare this final app with my own plan and add the real difference and reason here: [complete this from your own plan; do not guess].

 
## December 2026 feedback update

- Replaced the customer-facing sample menu with Toast Plus, Pizza, Drink and Ice Cream. Temporary prices are 700 KZT, 1,000 KZT, 300 KZT and 500 KZT respectively.
- Added a separate local SVG illustration for each of the four menu items.
- Existing products outside the new menu are marked unavailable rather than deleted, preserving references from historical orders.
- Added staff daily totals for order count, completed-pickup revenue and handed-over orders, plus live search across visible orders by pickup code, customer name and item.
- Customer registration and cross-device account history remain a production blocker until a persistent shared database replaces Vercel's temporary SQLite storage. Online payment remains unconnected.
