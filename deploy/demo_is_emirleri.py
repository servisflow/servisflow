"""Tanıtım için uydurma iş emirleri ekler (kişiler ve plakalar uydurmadır).

Önce `python -m servisflow.demo_data` çalışır; iş emri varsa hiçbir şey yapmaz.
"""
from sqlalchemy import update, select
from servisflow.repository.db import make_engine, make_session_factory
from servisflow.repository.models import *
from servisflow.repository.codes import *
from servisflow.services.clock import SystemClock
c=SystemClock()
S=make_session_factory(make_engine())
data=[("Ahmet Deneme","34KLM482","Renault","Clio","Rölantide titreme var.","in_progress",[("Buji seti",180000,"approved"),("Bobin",320000,"approved")]),
("Zeynep Örnek","06RST905","Toyota","Corolla","Periyodik bakım.","awaiting_approval",[("Motor yağı ve filtre",240000,"approved"),("Ön fren diski",560000,"proposed")]),
("Can Uydurma","35HJK220","Volkswagen","Polo","Klima soğutmuyor.","diagnosis",[]),
("Örnek Lojistik Ltd.",None,None,None,"Arka amortisörden ses.","awaiting_parts",[("Arka amortisör takımı",450000,"approved")]),
("Elif Örnek",None,None,None,"Fren balatası ve bakım.","ready",[("Ön balata takımı",240000,"approved"),("İşçilik",150000,"approved"),("Silecek",60000,"deferred")]),
("Mert Sentetik","16ABC777","Fiat","Doblo","Akü zayıf.","open",[])]
with S.begin() as s:
    if s.execute(select(WorkOrder.id).limit(1)).first():
        raise SystemExit(0)
    adv=s.execute(select(Staff).where(Staff.username=="yonetici")).scalar_one()
    techs={t.username:t for t in s.execute(select(Staff)).scalars()}
    for i,(name,plate,brand,model,compl,st,lines) in enumerate(data):
        if plate:
            cu=Customer(full_name=name,phone=f"55510{i:05d}",kind=CustomerKind.PERSON,contact_consent=True,created_at=c.now()); s.add(cu); s.flush()
            v=Vehicle(customer_id=cu.id,plate_normalized=plate,brand=brand,model=model,created_at=c.now()); s.add(v); s.flush()
        else:
            cu=s.execute(select(Customer).where(Customer.full_name==name)).scalar_one()
            v=s.execute(select(Vehicle).where(Vehicle.customer_id==cu.id)).scalar_one()
        it=Intake(vehicle_id=v.id,received_by_id=adv.id,plate_snapshot=v.plate_normalized,km_in=60000+i*7311,complaint=compl,handed_over_by=name,declaration_accepted=True,handed_over_at=c.now()); s.add(it); s.flush()
        tech=techs.get("hasan" if i%2 else "ayse")
        wo=WorkOrder(number=f"IE-2026-{101+i}",intake_id=it.id,vehicle_id=v.id,advisor_id=adv.id,technician_id=tech.id if tech and st!="open" else None,opened_at=c.now()); s.add(wo); s.flush()
        for d,p,a in lines:
            s.add(LineItem(work_order_id=wo.id,kind=LineKind.PART,description=d,quantity_x100=100,unit="adet",unit_price_kurus=p,vat_rate=20,approval_status=a,approval_channel=ApprovalChannel.LINK if a=="approved" else None,created_by_id=adv.id,created_at=c.now()))
        s.flush()
        s.execute(update(WorkOrder).where(WorkOrder.id==wo.id).values(status=st))
        print(wo.id,wo.number,st)
