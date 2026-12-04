---------------------------- MODULE IsEmri ----------------------------
(* ServisFlow v2: iş emri durumları ve ek iş onayı, tasarım düzeyinde model.
   Kaynak: BR-09 – BR-14, KT-1, ADR-010, ADR-013, docs/v2/03-yapi/is-emri-durumlari.md.
   Kapsam: 1 iş emri, 1 ek iş kalemi, 2 karar kanalı (müşteri linki ve danışmanın
   telefonla girdiği karar). Fiyat, fotoğraf ve kişi bilgisi modelde yok. *)
EXTENDS Naturals

\* TRUE: ADR-013'teki tek koşullu güncelleme. FALSE: önce oku, sonra yaz.
CONSTANT Atomic

Channels  == {"link", "phone"}
Decisions == {"approved", "deferred"}
Terminal  == {"delivered", "cancelled"}

VARIABLES status, item, links, pc, choice, writes, first, ended

vars == <<status, item, links, pc, choice, writes, first, ended>>

Init ==
    /\ status = "open"
    /\ item = "none"
    /\ links = 0
    /\ pc = [c \in Channels |-> "idle"]
    /\ choice = [c \in Channels |-> "none"]
    /\ writes = 0
    /\ first = "none"
    /\ ended = FALSE

\* Son duruma bir kez girildi mi (D1 için geçmiş değişkeni).
Track == ended' = (ended \/ status' \in Terminal)

Idle == \A c \in Channels : pc[c] = "idle"

AssignTechnician ==
    /\ status = "open"
    /\ status' = "diagnosis"
    /\ UNCHANGED <<item, links, pc, choice, writes, first>>
    /\ Track

NoDiagnosis ==
    /\ status = "open"
    /\ status' = "inprogress"
    /\ UNCHANGED <<item, links, pc, choice, writes, first>>
    /\ Track

NoExtraWork ==
    /\ status = "diagnosis"
    /\ item # "proposed"
    /\ status' = "inprogress"
    /\ UNCHANGED <<item, links, pc, choice, writes, first>>
    /\ Track

ProposeItem ==
    /\ status \in {"diagnosis", "inprogress"}
    /\ item = "none"
    /\ item' = "proposed"
    /\ UNCHANGED <<status, links, pc, choice, writes, first>>
    /\ Track

\* Onay isteme: link yoksa üretilir, varsa aynı link kullanılır (BR-11).
RequestApproval ==
    /\ status \in {"diagnosis", "inprogress"}
    /\ item = "proposed"
    /\ status' = "awaiting"
    /\ links' = IF links = 0 THEN 1 ELSE links
    /\ UNCHANGED <<item, pc, choice, writes, first>>
    /\ Track

\* Kanal kalemi "önerildi" olarak görür ve bir karar seçer.
Read(c, d) ==
    /\ status = "awaiting"
    /\ item = "proposed"
    /\ pc[c] = "idle"
    /\ pc' = [pc EXCEPT ![c] = "read"]
    /\ choice' = [choice EXCEPT ![c] = d]
    /\ UNCHANGED <<status, item, links, writes, first>>
    /\ Track

\* Kanal kararı yazar. Atomic: yalnız kalem hâlâ "önerildi" ve iş emri
\* "Onay bekliyor" ise yazar; değilse değişiklik yok (idempotent).
Write(c) ==
    /\ pc[c] = "read"
    /\ pc' = [pc EXCEPT ![c] = "idle"]
    /\ choice' = [choice EXCEPT ![c] = "none"]
    /\ IF Atomic /\ (item # "proposed" \/ status # "awaiting")
         THEN UNCHANGED <<item, writes, first>>
         ELSE /\ item' = choice[c]
              /\ writes' = writes + 1
              /\ first' = IF first = "none" THEN choice[c] ELSE first
    /\ UNCHANGED <<status, links>>
    /\ Track

AllAnswered ==
    /\ status = "awaiting"
    /\ item = "approved"
    /\ Idle
    /\ status' = "inprogress"
    /\ UNCHANGED <<item, links, pc, choice, writes, first>>
    /\ Track

CancelAwaiting ==
    /\ status = "awaiting"
    /\ item \in {"proposed", "deferred"}
    /\ status' = "cancelled"
    /\ UNCHANGED <<item, links, pc, choice, writes, first>>
    /\ Track

PartsWait ==
    /\ status = "inprogress"
    /\ status' = "parts"
    /\ UNCHANGED <<item, links, pc, choice, writes, first>>
    /\ Track

PartsArrive ==
    /\ status = "parts"
    /\ status' = "inprogress"
    /\ UNCHANGED <<item, links, pc, choice, writes, first>>
    /\ Track

WorkDone ==
    /\ status = "inprogress"
    /\ item # "proposed"
    /\ status' = "ready"
    /\ UNCHANGED <<item, links, pc, choice, writes, first>>
    /\ Track

Close ==
    /\ status = "ready"
    /\ item # "proposed"
    /\ status' = "delivered"
    /\ UNCHANGED <<item, links, pc, choice, writes, first>>
    /\ Track

CustomerQuits ==
    /\ status \in {"open", "diagnosis"}
    /\ status' = "cancelled"
    /\ UNCHANGED <<item, links, pc, choice, writes, first>>
    /\ Track

Done ==
    /\ status \in Terminal
    /\ Idle
    /\ UNCHANGED vars

Next ==
    \/ AssignTechnician
    \/ NoDiagnosis
    \/ NoExtraWork
    \/ ProposeItem
    \/ RequestApproval
    \/ \E c \in Channels, d \in Decisions : Read(c, d)
    \/ \E c \in Channels : Write(c)
    \/ AllAnswered
    \/ CancelAwaiting
    \/ PartsWait
    \/ PartsArrive
    \/ WorkDone
    \/ Close
    \/ CustomerQuits
    \/ Done

\* D1. "Teslim edildi" ve "İptal" son durumdur; çıkış yoktur.
D1 == ended => status \in Terminal
\* D2. "Önerildi" durumunda kalem varken iş emri kapanmaz.
D2 == status = "delivered" => item # "proposed"
\* D3. Bir kalemin müşteri kararı kesindir; 2. kez değişmez.
D3 == item \in Decisions => item = first
\* D4. Linkten ve telefondan gelen 2 karardan yalnız 1'i kaydedilir.
D4 == writes <= 1
\* D5. Bir iş emrinin en çok 1 müşteri linki vardır.
D5 == links <= 1
=============================================================================
