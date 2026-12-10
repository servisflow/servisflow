"""Vercel demosu: her yeni sunucu kopyası aynı sentetik iş emirleriyle açılır.

Veriler uydurmadır. İstekler uygulamaya süreç içinden gider (TestClient);
böylece kurallar canlı akıştakilerle aynıdır. Yalnız sunum demosu içindir.
"""

import base64
import datetime as dt
import io

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

PASSWORD = "demo-parola-2026"
# Plaka, marka, model, yıl, sahibi, şikâyet, teknisyen, söz (saat), teşhis
CARS = [
    ("06KLM913", "Toyota", "Auris", 2016, "Aylin Er", "Periyodik bakım zamanı geldi.", "hasan", 26, False),
    ("16TNS554", "Ford", "Focus", 2015, "Derya Ak", "Frenlerden ses geliyor, direksiyon sağa çekiyor.", "hasan", 5, True),
    ("41VRS076", "Honda", "Civic", 2020, "Sinan Uçar", "Klima soğutmuyor.", "ayse", 8, True),
    ("35BDR207", "Volkswagen", "Golf", 2018, "Mehmet Şahin", "Motor arıza lambası yanıyor.", None, None, None),
]
ANGLES = (("front", (90, 90, 160)), ("rear", (90, 160, 90)), ("left", (160, 90, 90)), ("right", (120, 120, 120)))


def _jpeg(color) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (320, 240), color).save(buf, "JPEG")
    return buf.getvalue()


def _signature() -> str:
    img = Image.new("RGBA", (600, 200), (0, 0, 0, 0))
    ImageDraw.Draw(img).line([(20, 150), (200, 40), (380, 160), (580, 50)], fill=(0, 0, 0, 255), width=6)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


class _Api:
    def __init__(self, app, user: str):
        self.client = TestClient(app, base_url="https://testserver")
        response = self.client.post("/api/auth/login", json={"username": user, "password": PASSWORD})
        response.raise_for_status()
        self.client.headers["X-CSRF-Token"] = response.cookies["sf_csrf"]

    def __call__(self, method: str, path: str, **kwargs):
        response = self.client.request(method, path, **kwargs)
        if response.status_code >= 300:
            raise RuntimeError(f"{method} {path}: {response.status_code} {response.text[:200]}")
        return response.json() if response.content else None


def _open_orders(m: _Api, techs: dict, now) -> dict:
    orders = {}
    for plate, brand, model, year, owner, complaint, tech, hours, diag in CARS:
        vehicle = m("POST", "/api/vehicles", json={
            "plate": plate, "brand": brand, "model": model, "model_year": year,
            "owner": {"full_name": owner, "phone": "05320000000", "kind": "person", "contact_consent": True},
        })
        files = [(f"photo_{a}", (f"{a}.jpg", _jpeg(c), "image/jpeg")) for a, c in ANGLES]
        created = m("POST", f"/api/vehicles/{vehicle['id']}/intakes", data={
            "km_in": "84260", "complaint": complaint, "handed_over_by": owner, "declaration_accepted": "true",
        }, files=files)
        wid = orders[plate] = created["work_order_id"]
        m("POST", f"/api/work-orders/{wid}/lines", json={
            "kind": "labor", "description": "Kontrol ve teşhis", "quantity": "1", "unit": "saat",
            "unit_price_try": "1500", "vat_rate": 20})
        if tech is None:
            continue
        if plate == "06KLM913":
            m("POST", f"/api/work-orders/{wid}/lines", json={
                "kind": "part", "description": "Yağ ve filtre seti", "quantity": "1", "unit": "takım",
                "unit_price_try": "2400", "vat_rate": 20})
        m("POST", f"/api/work-orders/{wid}/assign", json={
            "technician_id": techs[tech], "promised_at": (now + dt.timedelta(hours=hours)).isoformat(),
            "needs_diagnosis": diag})
    return orders


def _ford_proposal(m: _Api, h: _Api, ford: int) -> None:
    job = h("POST", f"/api/work-orders/{ford}/findings",
            data={"color": "urgent", "note": "Ön balatalar 2 mm'ye inmiş; diskte çizik var."},
            files=[("photos", ("balata.jpg", _jpeg((180, 40, 40)), "image/jpeg"))])
    fid = job["findings"][-1]["id"]
    h("POST", f"/api/findings/{fid}/lines", json={
        "kind": "labor", "description": "Ön balata değişimi", "quantity": "1", "unit": "saat"})
    h("POST", f"/api/findings/{fid}/lines", json={
        "kind": "part", "description": "Ön fren balatası takımı", "quantity": "1", "unit": "takım"})
    prices = {"labor": "1500", "part": "2400"}
    for line in m("GET", f"/api/work-orders/{ford}")["lines"]:
        if line["approval_status"] == "proposed" and line["unit_price_kurus"] is None:
            qty = str(line["quantity_x100"] / 100).rstrip("0").rstrip(".")
            m("PUT", f"/api/lines/{line['id']}", json={
                "kind": line["kind"], "description": line["description"], "quantity": qty,
                "unit": line["unit"], "unit_price_try": prices[line["kind"]], "vat_rate": 20})
    m("POST", f"/api/work-orders/{ford}/approval-request")


def _toyota_delivered(m: _Api, h: _Api, toyota: int) -> None:
    for status in ("awaiting_parts", "in_progress", "ready"):
        h("POST", f"/api/my-jobs/{toyota}/transitions", json={"to_status": status})
    m("POST", f"/api/work-orders/{toyota}/close", json={
        "km_out": 84300, "received_by_name": "Aylin Er", "declaration_accepted": True,
        "signature_png_base64": _signature(), "next_service_km": 99300, "next_service_date": "2027-06-10"})


def seed(app) -> None:
    """Toyota teslim edildi, Ford onay bekliyor, Honda teşhiste, Golf açık."""
    m, owner, h = _Api(app, "murat"), _Api(app, "yonetici"), _Api(app, "hasan")
    staff = owner("GET", "/api/staff")
    techs = {"hasan": next(s["id"] for s in staff if s["full_name"].startswith("Hasan")),
             "ayse": next(s["id"] for s in staff if s["full_name"].startswith("Ayşe"))}
    orders = _open_orders(m, techs, dt.datetime.now(dt.timezone.utc))
    _ford_proposal(m, h, orders["16TNS554"])
    _toyota_delivered(m, h, orders["06KLM913"])
    print("Demo iş emirleri yüklendi:", ", ".join(f"{p} → {w}" for p, w in orders.items()))
