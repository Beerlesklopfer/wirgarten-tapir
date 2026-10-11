import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8100"
ADMIN, MEMBER, MEMBER_ID = sys.argv[1], sys.argv[2], sys.argv[3]
DESKTOP = {"width": 1400, "height": 860}
MOBILE = {"width": 390, "height": 844}

SHOTS = [
    # name, session, path, viewport, full_page, action
    ("verwaltung-dashboard", ADMIN, "/tapir/admin/dashboard", DESKTOP, False, None),
    ("verwaltung-mitglieder", ADMIN, "/tapir/members", DESKTOP, False, None),
    (
        "verwaltung-mitglied-detail",
        ADMIN,
        f"/tapir/members/{MEMBER_ID}",
        DESKTOP,
        False,
        None,
    ),
    ("verwaltung-vertraege", ADMIN, "/tapir/contracts", DESKTOP, False, None),
    (
        "verwaltung-zeichnungen-kuendigungen",
        ADMIN,
        "/tapir/admin/contract_updates",
        DESKTOP,
        False,
        None,
    ),
    ("verwaltung-warteliste", ADMIN, "/waiting_list/list", DESKTOP, False, None),
    ("verwaltung-produkte", ADMIN, "/tapir/product", DESKTOP, False, None),
    (
        "verwaltung-abholorte",
        ADMIN,
        "/tapir/admin/pickuplocations",
        DESKTOP,
        False,
        None,
    ),
    (
        "verwaltung-lastschrift",
        ADMIN,
        "/payments/payment_transaction_list",
        DESKTOP,
        False,
        None,
    ),
    ("verwaltung-gutschriften", ADMIN, "/payments/credit_list", DESKTOP, False, None),
    (
        "verwaltung-csv-exporte",
        ADMIN,
        "/generic_exports/csv_export_editor",
        DESKTOP,
        False,
        None,
    ),
    ("verwaltung-konfiguration", ADMIN, "/config/parameters", DESKTOP, False, None),
    ("anbau-cockpit", ADMIN, "/farming/", DESKTOP, False, None),
    ("anbau-kulturen", ADMIN, "/farming/master-data/", DESKTOP, False, None),
    (
        "anbau-kultur-bearbeiten",
        ADMIN,
        "/farming/master-data/",
        DESKTOP,
        False,
        "crop_modal",
    ),
    ("anbau-familien", ADMIN, "/farming/master-data/", DESKTOP, False, "families_tab"),
    ("anbau-bedarf", ADMIN, "/farming/demand/", DESKTOP, False, None),
    ("mitglied-bereich", MEMBER, f"/tapir/members/{MEMBER_ID}", DESKTOP, False, None),
    (
        "mitglied-bereich-mobil",
        MEMBER,
        f"/tapir/members/{MEMBER_ID}",
        MOBILE,
        False,
        None,
    ),
    ("mitglied-joker", MEMBER, f"/tapir/members/{MEMBER_ID}", DESKTOP, False, "joker"),
    (
        "wizard-start",
        None,
        "/bestell_wizard/bestell_wizard_mobile",
        MOBILE,
        False,
        None,
    ),
    (
        "wizard-produkt",
        None,
        "/bestell_wizard/bestell_wizard_mobile",
        MOBILE,
        False,
        "wizard_product",
    ),
]


def act(page, action):
    if action == "crop_modal":
        page.locator("tr.tr-clickable:visible").first.click()
        page.wait_for_timeout(1500)
    elif action == "families_tab":
        page.get_by_role("tab", name="Familien").click()
    elif action == "joker":
        page.get_by_role("button", name="Joker").first.click(timeout=8000)
        page.wait_for_timeout(1500)
    elif action == "wizard_product":
        page.get_by_role("button", name="Starten").first.click()
        page.wait_for_timeout(1000)
        page.locator("input:visible").first.fill("Kim")
        page.screenshot(path="/out/wizard-name.png")
        page.locator("button:visible", has_text="Weiter").first.click(timeout=8000)
        page.wait_for_timeout(1200)
    page.wait_for_timeout(800)


ONLY = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None
SHOTS = [shot for shot in SHOTS if ONLY is None or shot[0] in ONLY]

with sync_playwright() as p:
    browser = p.chromium.launch()
    for name, session, path, viewport, full_page, action in SHOTS:
        context = browser.new_context(
            viewport=viewport, locale="de-DE", device_scale_factor=1
        )
        if session:
            context.add_cookies([{"name": "sessionid", "value": session, "url": BASE}])
        page = context.new_page()
        try:
            page.goto(BASE + path, wait_until="networkidle")
            page.wait_for_timeout(1200)
            if action:
                act(page, action)
            page.screenshot(path=f"/out/{name}.png", full_page=full_page)
            print("ok", name)
        except Exception as error:
            print("FAIL", name, str(error).splitlines()[0])
        context.close()
    browser.close()
