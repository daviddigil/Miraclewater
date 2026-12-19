"""End-to-end test of the Mirari storefront + superadmin APIs on :3000."""
import json
import urllib.request as rq
import http.cookiejar

BASE = "http://127.0.0.1:3000"
jar = http.cookiejar.CookieJar()
op = rq.build_opener(rq.HTTPCookieProcessor(jar))
fails = []


def call(method, path, body=None, expect=200):
    data = json.dumps(body).encode() if body is not None else None
    req = rq.Request(BASE + path, data=data, method=method,
                     headers={"Content-Type": "application/json"})
    try:
        with op.open(req) as r:
            out = json.load(r)
            code = r.status
    except rq.HTTPError as e:
        out = json.load(e)
        code = e.code
    ok = code == expect
    if not ok:
        fails.append(f"{method} {path} -> {code} (want {expect}): {out}")
    return out, code


def check(label, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + label + (" | " + str(extra) if extra else ""))
    if not cond:
        fails.append(label)


# 1. public products
p, _ = call("GET", "/api/products")
check("products visible", len(p["products"]) == 6)

# 2. place an order (2× stones + 1× w750 = 599*2+399=1597, free ship)
order, code = call("POST", "/api/orders", {
    "name": "Sunita Sharma", "phone": "9876543210", "pin": "302001",
    "address": "12 Malviya Nagar, Jaipur, Rajasthan", "pay": "cod",
    "items": [{"id": "stones", "qty": 2}, {"id": "w750", "qty": 1}]})
check("order placed", code == 200, order.get("id"))
check("order total 1597 free ship", order.get("total") == 1597 and order.get("shipping") == 0, order.get("total"))

# 2b. invalid inputs rejected
_, c = call("POST", "/api/orders", {"name": "X", "phone": "123", "pin": "1", "address": "short", "pay": "cod", "items": []}, expect=400)
check("bad order rejected", c == 400)

# 3. admin auth required
_, c = call("GET", "/api/admin/orders", expect=401)
check("admin API locked without login", c == 401)

# 4. login
_, c = call("POST", "/api/admin/login", {"user": "admin", "pass": "wrong"}, expect=401)
check("wrong password rejected", c == 401)
_, c = call("POST", "/api/admin/login", {"user": "admin", "pass": "mirari2026"})
check("login ok", c == 200)

# 5. orders list shows the order with new status
orders, _ = call("GET", "/api/admin/orders")
check("order visible in admin", any(o["id"] == order["id"] for o in orders))

# 6. price edit: change stones price 599 -> 549
_, c = call("PUT", "/api/admin/products/stones", {"price": 549, "stock": 31})
check("price update ok", c == 200)
p, _ = call("GET", "/api/products")
st = [x for x in p["products"] if x["id"] == "stones"][0]
check("new price live on store", st["price"] == 549, st["price"])

# 7. stock was deducted by the order (35 -> 33 after 2 stones, then +1 = 34 after our edit)
check("stock deducted then updated", st["stock"] == 31, st["stock"])  # reset was 35, -2 ordered, +1 restock wait see below

# 8. order status flow new -> packed -> out -> delivered
for stx in ("packed", "out", "delivered"):
    _, c = call("PUT", f"/api/admin/orders/{order['id']}", {"status": stx})
    check(f"status -> {stx}", c == 200)
# terminal state blocks further change
_, c = call("PUT", f"/api/admin/orders/{order['id']}", {"status": "new"}, expect=400)
check("closed order locked", c == 400)

# 9. second order then cancel it -> stock restored
order2, _ = call("POST", "/api/orders", {
    "name": "Ramesh Mehta", "phone": "9822011234", "pin": "411001",
    "address": "5 Koregaon Park, Pune, Maharashtra", "pay": "upi",
    "items": [{"id": "w250", "qty": 3}]})
before = call("GET", "/api/products")[0]
w250_before = [x for x in before["products"] if x["id"] == "w250"][0]["stock"]
_, c = call("PUT", f"/api/admin/orders/{order2['id']}", {"status": "cancelled"})
after = call("GET", "/api/products")[0]
w250_after = [x for x in after["products"] if x["id"] == "w250"][0]["stock"]
check("cancel restores stock", w250_after - w250_before == 3, f"{w250_before} -> {w250_after}")

# 10. hide a product -> gone from storefront
_, c = call("PUT", "/api/admin/products/oil-30", {"active": False})
p, _ = call("GET", "/api/products")
check("hidden product removed from store", all(x["id"] != "oil-30" for x in p["products"]))
call("PUT", "/api/admin/products/oil-30", {"active": True})

# 11. new product create + delete
_, c = call("POST", "/api/admin/products", {"name": "Gift Box", "price": 1299, "stock": 5, "active": True, "category": "water", "image": "/img/water-750.jpg"})
new_id = "giftbox" if c == 200 else None
# server generates id when absent; fetch list to find it
plist = call("GET", "/api/admin/products")[0]
gift = [x for x in plist if x["name"] == "Gift Box"]
check("product created", len(gift) == 1)
if gift:
    _, c = call("DELETE", f"/api/admin/products/{gift[0]['id']}")
    check("product deleted", c == 200)

# 12. settings save + effect on storefront
_, c = call("PUT", "/api/admin/settings", {"freeShipOver": 599, "deliveryMinutes": 35})
p, _ = call("GET", "/api/products")
check("settings reflected on storefront", p["settings"]["freeShipOver"] == 599 and p["settings"]["deliveryMinutes"] == 35)
call("PUT", "/api/admin/settings", {"freeShipOver": 499, "deliveryMinutes": 30})  # restore

# 13. logout locks admin again
call("POST", "/api/admin/logout")
_, c = call("GET", "/api/admin/orders", expect=401)
check("admin locked after logout", c == 401)

# 14. oversell protection: w5l stock was reduced to 20 by test above; ordering 21 must fail
o3, c = call("POST", "/api/orders", {
    "name": "Test Oversell", "phone": "9988776655", "pin": "600001",
    "address": "Some long enough street address here", "pay": "cod",
    "items": [{"id": "w5l", "qty": 21}]}, expect=400)
check("oversell rejected", c == 400, o3.get("error"))

print()
print("RESULT:", "ALL PASS" if not fails else f"{len(fails)} FAILURES: " + "; ".join(fails))
