# Test report

All results below come from tests that were **actually run** on 29 November 2026. The AI assistant ran
them in its workspace with Python 3.13, Flask 3.1.3 and pytest 9.1.1.

## 1. Automated tests (`python -m pytest`)

**Final result: 27 passed, 0 failed** (`27 passed in 4.28s`).
In the first run, 3 tests failed because of a mistake in the test setup, not in the app. See
`DEVELOPMENT_LOG.md` for the fix. Every run after the fix passed 27/27.

Each test uses a new temporary database. The clock is fixed to 08:00, so the morning breaks are still open.

| # | Test | Expected result | Actual result | Pass/Fail |
|---|---|---|---|---|
| 1 | `test_homepage_shows_sample_menu` | Homepage loads (200) and shows all 8 items and ₸ | As expected | Pass |
| 2 | `test_sold_out_item_has_disabled_button` | Pancakes (stock 0) shows "Sold out" with a disabled button | As expected | Pass |
| 3 | `test_category_filter` | `?category=Drinks` shows Apple juice, not Chicken rice | As expected | Pass |
| 4 | `test_search_filter` | `?q=soup` shows Soup, not Pasta | As expected | Pass |
| 5 | `test_add_and_change_cart` | Add 2 Toast shows 700 ₸; changing to 3 saves 3; changing to 0 empties the cart | As expected | Pass |
| 6 | `test_remove_from_cart` | Remove button empties the cart | As expected | Pass |
| 7 | `test_negative_quantity_rejected` | Quantity −5 is refused with a message, and the cart keeps 2; adding −1 adds nothing | As expected | Pass |
| 8 | `test_sold_out_item_rejected_by_backend` | Posting a sold-out item directly does not add it | As expected | Pass |
| 9 | `test_cart_cannot_exceed_stock` | Asking for 50 Salads is capped at 10 | As expected | Pass |
| 10 | `test_checkout_creates_order_and_reduces_stock` | Order saved with total 2100 ₸, 2 order items, Soup stock down by 2, cart emptied; confirmation shows the code, 10:05–10:15 and the payment note | As expected | Pass |
| 11 | `test_pickup_code_format_and_unique` | 3 orders get 3 different 4-character codes from the safe alphabet | As expected | Pass |
| 12 | `test_price_from_browser_is_ignored` | A fake `total=1` in the form is ignored, and the saved total is 350 | As expected | Pass |
| 13 | `test_stock_limit_at_checkout` | Cart has 5 Salads but stock drops to 3: order refused with "Only 3…", no order saved, stock unchanged | As expected | Pass |
| 14 | `test_pickup_slot_capacity_limit` | 11:15 slot (capacity 5) takes 5 orders; the 6th gets "full" and is not saved | As expected | Pass |
| 15 | `test_started_slot_cannot_be_booked` | At 12:20, booking 10:05 today gives "already started" | As expected | Pass |
| 16 | `test_empty_cart_checkout_redirects` | Checkout with an empty cart redirects to the menu | As expected | Pass |
| 17 | `test_my_orders_only_shows_own_orders` | Own order code appears in My Orders; a second browser does not see it and gets 404 on its confirmation page | As expected | Pass |
| 18 | `test_student_can_cancel_and_stock_returns` | Student cancels: status becomes Cancelled and Soup stock goes back to 15 | As expected | Pass |
| 19 | `test_post_without_csrf_token_is_rejected` | A form sent without a CSRF token gets 400 | As expected | Pass |
| 20 | `test_staff_pages_are_protected` | `/staff` and the status-change URL redirect to login when not logged in | As expected | Pass |
| 21 | `test_staff_password_is_hashed` | The stored hash does not contain the real password | As expected | Pass |
| 22 | `test_staff_login_wrong_password` | Wrong password shows an error, and `/staff` stays locked | As expected | Pass |
| 23 | `test_staff_login_and_dashboard` | After login, the dashboard shows the code, Pasta, the name "Timur" and 10:05–10:15 | As expected | Pass |
| 24 | `test_staff_updates_order_status` | Status moves Preparing → Ready for pickup → Picked up; changing back after Picked up is refused | As expected | Pass |
| 25 | `test_staff_invalid_status_rejected` | Unknown status "Eaten" is refused, and the status stays "Order placed" | As expected | Pass |
| 26 | `test_staff_cancel_returns_stock` | Staff cancel: Sandwich stock goes from 17 back to 20 | As expected | Pass |
| 27 | `test_staff_updates_product_and_adds_product` | Price/stock/available saved; unticking marks the item unavailable; price −1 refused; new "Muffin" appears on the menu | As expected | Pass |

## 2. Manual checks that were actually run

| Check | Expected | Actual | Pass/Fail |
|---|---|---|---|
| Headless Chrome, phone size 390 px: click the Drinks chip | 1 card visible | 1 visible, URL became `?category=Drinks` | Pass |
| Type "pas" in search / "zzz" in search | 1 card / "No food matches" message | 1 card / message shown | Pass |
| Click Add on Soup | Message "Added Soup to your cart." | Shown | Pass |
| Cart + button | Quantity goes from 1 to 2 | 2 | Pass |
| Checkout: enter a name, pick the first open slot, place the order | Confirmation page with a pickup code | Confirmation page with a 4-character code | Pass |
| Desktop 1280 px: open `/staff` while logged out | Redirect to login | Redirected to `/staff/login` | Pass |
| Staff login → Tomorrow → change an order to Preparing | Success message | "Order KDAA → Preparing." | Pass |
| JavaScript console errors and server 500 errors during the runs | None | None (0 console errors, 0 HTTP 500s) | Pass |
| `python app.py`, then open `/` | HTTP 200 | 200 | Pass |
| `VERCEL=1` set | Database at `/tmp/kanteen.db`, secure cookies on | As expected | Pass |
| `create_admin.py` with a 5-character password | Refused | "Password must be at least 8 characters." | Pass |
| `create_admin.py` on an empty database, then again | "created", then "updated"; only the new password works | As expected (after one fix, see the development log) | Pass |

## 3. Not tested

- A real Vercel deployment (not deployed)
- Real phones (only a phone-sized browser window was used), and browsers other than Chrome
- Many users ordering at the same moment (the transaction logic is covered by code review and the
  stock/capacity tests, but there was no load test)
- Use by real students or canteen staff
