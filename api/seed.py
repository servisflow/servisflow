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


TR = dt.timezone(dt.timedelta(hours=3))
# Panonun boş sütunları için: plaka, marka, model, yıl, sahibi, şikâyet, km,
# usta, söz (saat), kalemler (tür, açıklama, miktar, birim, fiyat)
MORE = [
    ("34KRC481", "Renault", "Clio", 2017, "Gizem Tan", "Triger kayışı değişim zamanı geldi.", 112400, "hasan", 6,
     [("labor", "Triger seti değişimi", "3", "saat", "1500"), ("part", "Triger seti", "1", "takım", "6200")]),
    ("06PGT308", "Peugeot", "308", 2019, "Burak Öz", "Debriyaj kaçırıyor.", 96500, "ayse", 30,
     [("labor", "Debriyaj değişimi", "4", "saat", "1500"), ("part", "Debriyaj seti", "1", "takım", "8900")]),
    ("35HYN120", "Hyundai", "i20", 2021, "Ece Yıldız", "Frenlerde titreme var.", 41200, "hasan", 2,
     [("labor", "Ön fren diski değişimi", "2", "saat", "1500"), ("part", "Ön fren diski", "2", "adet", "1800")]),
]


def _line(m: _Api, wid: int, kind: str, text: str, qty: str, unit: str, price: str) -> None:
    m("POST", f"/api/work-orders/{wid}/lines", json={
        "kind": kind, "description": text, "quantity": qty, "unit": unit,
        "unit_price_try": price, "vat_rate": 20})


def _intake(m: _Api, vehicle_id: int, km: int, complaint: str, owner: str) -> int:
    files = [(f"photo_{a}", (f"{a}.jpg", _jpeg(c), "image/jpeg")) for a, c in ANGLES]
    created = m("POST", f"/api/vehicles/{vehicle_id}/intakes", data={
        "km_in": str(km), "complaint": complaint, "handed_over_by": owner,
        "declaration_accepted": "true"}, files=files)
    return created["work_order_id"]


def _more_orders(m: _Api, h: _Api, a: _Api, techs: dict, now) -> dict:
    """İşlemde (Clio), Parça bekliyor (Peugeot), Teslime hazır (i20, kısmi ödeme)."""
    orders = {}
    for plate, brand, model, year, owner, complaint, km, tech, hours, lines in MORE:
        vehicle = m("POST", "/api/vehicles", json={
            "plate": plate, "brand": brand, "model": model, "model_year": year,
            "owner": {"full_name": owner, "phone": "05320000000", "kind": "person", "contact_consent": True},
        })
        wid = orders[plate] = _intake(m, vehicle["id"], km, complaint, owner)
        for line in lines:
            _line(m, wid, *line)
        m("POST", f"/api/work-orders/{wid}/assign", json={
            "technician_id": techs[tech], "promised_at": (now + dt.timedelta(hours=hours)).isoformat(),
            "needs_diagnosis": False})
    a("POST", f"/api/my-jobs/{orders['06PGT308']}/transitions", json={"to_status": "awaiting_parts"})
    h("POST", f"/api/my-jobs/{orders['35HYN120']}/transitions", json={"to_status": "ready"})
    m("POST", f"/api/work-orders/{orders['35HYN120']}/payments", json={"method": "cash", "amount_try": "1000"})
    return orders


def _fiat_history(m: _Api, h: _Api, techs: dict, now) -> None:
    """Fiat Egea'nın geçmiş ziyareti: lastik önerisi ertelendi, ödendi, teslim
    edildi. Araç kartında geçmiş, son km ve ertelenen iş görünür."""
    wid = _intake(m, 1, 48750, "Periyodik bakım; lastikler kontrol edilsin.", "Elif Örnek")
    _line(m, wid, "labor", "Periyodik bakım işçiliği", "1", "saat", "1500")
    _line(m, wid, "part", "Yağ ve filtre seti", "1", "takım", "2400")
    m("POST", f"/api/work-orders/{wid}/assign", json={
        "technician_id": techs["hasan"], "promised_at": (now + dt.timedelta(hours=3)).isoformat(),
        "needs_diagnosis": True})
    job = h("POST", f"/api/work-orders/{wid}/findings",
            data={"color": "soon", "note": "Arka lastiklerde diş derinliği 2,5 mm."},
            files=[("photos", ("lastik.jpg", _jpeg((200, 150, 40)), "image/jpeg"))])
    fid = job["findings"][-1]["id"]
    h("POST", f"/api/findings/{fid}/lines", json={
        "kind": "part", "description": "Arka lastik", "quantity": "2", "unit": "adet"})
    for line in m("GET", f"/api/work-orders/{wid}")["lines"]:
        if line["approval_status"] == "proposed" and line["unit_price_kurus"] is None:
            m("PUT", f"/api/lines/{line['id']}", json={
                "kind": line["kind"], "description": line["description"], "quantity": "2",
                "unit": line["unit"], "unit_price_try": "3250", "vat_rate": 20})
    m("POST", f"/api/work-orders/{wid}/approval-request")
    detail = m("GET", f"/api/work-orders/{wid}")
    proposed = [x["id"] for x in detail["lines"] if x["approval_status"] == "proposed"]
    m("POST", f"/api/work-orders/{wid}/phone-decision", json={
        "decisions": [{"line_id": i, "decision": "deferred"} for i in proposed],
        "approver_name": "Elif Örnek", "offer_round": detail["offer_round"]})
    if m("GET", f"/api/work-orders/{wid}")["status"] != "in_progress":
        h("POST", f"/api/my-jobs/{wid}/transitions", json={"to_status": "in_progress"})
    h("POST", f"/api/my-jobs/{wid}/transitions", json={"to_status": "ready"})
    m("POST", f"/api/work-orders/{wid}/payments", json={"method": "card", "amount_try": "4680"})
    m("POST", f"/api/work-orders/{wid}/close", json={
        "km_out": 48800, "received_by_name": "Elif Örnek", "declaration_accepted": True,
        "signature_png_base64": _signature(), "next_service_km": 63800, "next_service_date": "2027-12-01"})


def _appointments(m: _Api) -> None:
    """Takvimde bugün (saat uygunsa), yarın ve iki gün sonra randevular."""
    now = dt.datetime.now(TR)
    today = now.replace(minute=0, second=0, microsecond=0)
    plans = [(2, 1, 10, "Periyodik bakım"), (1, 1, 14, "Klima gazı kontrolü"), (2, 2, 11, "Lastik değişimi")]
    if now.hour + 2 <= 17:
        plans.append((3, 0, now.hour + 2, "Lastik değişimi"))
    for vehicle_id, days, hour, note in plans:
        start = (today + dt.timedelta(days=days)).replace(hour=hour)
        _step("randevu", lambda: m("POST", "/api/appointments", json={
            "vehicle_id": vehicle_id, "starts_at": start.isoformat(), "note": note}))


def _step(name: str, action) -> None:
    """Bir senaryo yüklenemezse diğerleri yine yüklenir."""
    try:
        action()
    except Exception as exc:  # Demo verisi; hata yazılır, açılış sürer.
        print("Demo verisi yüklenemedi:", name, exc)


def seed(app) -> None:
    """Panonun her sütununda iş, geçmişi olan bir araç kartı ve randevular."""
    m, owner, h, a = (_Api(app, u) for u in ("murat", "yonetici", "hasan", "ayse"))
    staff = owner("GET", "/api/staff")
    techs = {"hasan": next(s["id"] for s in staff if s["full_name"].startswith("Hasan")),
             "ayse": next(s["id"] for s in staff if s["full_name"].startswith("Ayşe"))}
    now = dt.datetime.now(dt.timezone.utc)
    _step("geçmiş ziyaret", lambda: _fiat_history(m, h, techs, now))
    orders = _open_orders(m, techs, now)
    _step("Ford önerisi", lambda: _ford_proposal(m, h, orders["16TNS554"]))
    _step("Toyota teslimi", lambda: _toyota_delivered(m, h, orders["06KLM913"]))
    _step("diğer sütunlar", lambda: _more_orders(m, h, a, techs, now))
    _appointments(m)
    print("Demo iş emirleri yüklendi.")
