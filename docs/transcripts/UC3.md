# UC3 - User correction after the plan was summarised

Clock frozen at 2026-12-01. Success criterion met: **PASS**

**User:** I want to store maize

> `intent=plan (0.36)` `stage=collecting` `state:slots_updated > action:ask(storage_type)`

**Assistant:**
```
How will you store the maize? The guide covers hermetic bags, a metal silo, jute bags in a warehouse. You can also say 'recommend'.
```

**User:** jute bags

> `intent=inform (0.49)` `stage=collecting` `nlu:statement_with_entities(faq 0.49)->inform > state:slots_updated > action:ask(duration)`

**Assistant:**
```
For how long do you plan to store it? For example '3 weeks', '4 months' or '90 days'.
```

**User:** 3 months

> `intent=inform (0.13)` `stage=confirming` `nlu:low_confidence(more_options 0.13)->inform > state:slots_updated > validate:plan=ok > action:confirm_plan`

**Assistant:**
```
Plan: Maize in jute bags in a warehouse for 3 months (90 days). The guide allows up to 3 months (90 days) for this, so it is within the limit.
Shall I build the checklist? (yes/no)
```

**User:** actually make it a metal silo for 5 months

> `intent=inform (0.20)` `stage=confirming` `nlu:low_confidence(out_of_scope 0.20)->inform > state:slots_updated > policy:correction_invalidates_plan > validate:plan=ok > action:confirm_plan`

**Assistant:**
```
Updated storage type: jute bags in a warehouse -> a metal silo. Updated duration: 3 months (90 days) -> 5 months (150 days).
Plan: Maize in a metal silo for 5 months (150 days). The guide allows up to 6 months (180 days) for this, so it is within the limit.
Shall I build the checklist? (yes/no)
```

**User:** yes

> `intent=affirm (1.00)` `stage=issued` `action:checklist_issued(CHK-1001)`

**Assistant:**
```
Your storage checklist is ready.
  Checklist ID: CHK-1001
  Maize in a metal silo for 5 months (150 days)
  Start: Tue 01 Dec 2026   Planned end: Fri 30 Apr 2027   Guide limit: 6 months (180 days)
  Conditions: cool, dry and shaded; keep moisture at or below the safe limit; silo stays sealed
Before storing:
  [ ] 1. Dry shelled maize to 13% moisture or lower; damp maize develops mould and aflatoxin. [MZ1]
  [ ] 2. Sort out mouldy, discoloured, broken and insect-damaged kernels. [MZ2]
  [ ] 3. Shell carefully to avoid cracked kernels, which spoil faster. [MZ3]
Setting up the storage:
  [ ] 4. Clean the silo, check for rust or holes and place it on a raised platform under shade. [MS1]
  [ ] 5. Fill the silo completely with cool, dry produce and close the inlet and outlet tightly. [MS2]
  [ ] 6. Seal the inlet and outlet lids with rubber bands or tape so the silo is airtight. [MS3]
While stored (inspect every 30 days: 31 Dec, 30 Jan, 01 Mar, 31 Mar ... (5 inspections in total)):
  [ ] 7. Check for weevils, grain borers, visible mould and heating inside the bulk. [MZ4]
  [ ] 8. Keep the lids sealed between withdrawals and re-seal straight after taking produce out. [MS4]
  [ ] 9. Feel the silo wall for warm spots and check for condensation under the lid. [MS5]
  [ ] 10. Keep a storage record: date in, quantity, each inspection and anything removed. [LT1]
  [ ] 11. If insects or mould are spreading, separate the affected lot and get advice from a licensed pest-control operator or the extension officer; do not apply chemicals yourself. [LT2]
Before taking out:
  [ ] 12. Discard any mouldy maize; do not feed it to people or animals. [MZ5]
Say 'show my checklist' to see it again, 'change' to revise it or 'discard' to delete it.
```
