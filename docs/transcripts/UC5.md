# UC5 - Guide question mid-flow, then revise and discard

Clock frozen at 2026-12-01. Success criterion met: **PASS**

**User:** wheat in a silo

> `intent=inform (0.28)` `stage=collecting` `nlu:low_confidence(out_of_scope 0.28)->inform > state:slots_updated > action:ask(duration)`

**Assistant:**
```
For how long do you plan to store it? For example '3 weeks', '4 months' or '90 days'.
```

**User:** how do I check grain moisture without a meter?

> `intent=faq (0.91)` `stage=collecting` `policy:faq(score=0.57) > action:ask(duration)`

**Assistant:**
```
Use the salt-jar test: shake a handful of grain with dry salt in a dry glass jar for a few minutes. If the salt clumps or sticks to the glass, the grain is too wet. Dry grain also cracks cleanly when bitten. [FAQ-02]
For how long do you plan to store it? For example '3 weeks', '4 months' or '90 days'.
```

**User:** 4 months

> `intent=inform (0.13)` `stage=confirming` `nlu:low_confidence(more_options 0.13)->inform > state:slots_updated > validate:plan=ok > action:confirm_plan`

**Assistant:**
```
Plan: Wheat in a metal silo for 4 months (120 days). The guide allows up to 1 year (365 days) for this, so it is within the limit.
Shall I build the checklist? (yes/no)
```

**User:** yes

> `intent=affirm (1.00)` `stage=issued` `action:checklist_issued(CHK-1001)`

**Assistant:**
```
Your storage checklist is ready.
  Checklist ID: CHK-1001
  Wheat in a metal silo for 4 months (120 days)
  Start: Tue 01 Dec 2026   Planned end: Wed 31 Mar 2027   Guide limit: 1 year (365 days)
  Conditions: cool, dry and shaded; keep moisture at or below the safe limit; silo stays sealed
Before storing:
  [ ] 1. Dry the grain to 12% moisture or lower and let it cool before filling. [WH1]
  [ ] 2. Clean the grain: remove chaff, broken kernels, dust and any infested lots. [WH2]
  [ ] 3. Do not mix newly harvested wheat with old stock. [WH3]
Setting up the storage:
  [ ] 4. Clean the silo, check for rust or holes and place it on a raised platform under shade. [MS1]
  [ ] 5. Fill the silo completely with cool, dry produce and close the inlet and outlet tightly. [MS2]
  [ ] 6. Seal the inlet and outlet lids with rubber bands or tape so the silo is airtight. [MS3]
While stored (inspect every 30 days: 31 Dec, 30 Jan, 01 Mar, 31 Mar):
  [ ] 7. Look for live insects, webbing, a musty smell or warm spots in the grain. [WH4]
  [ ] 8. Keep the lids sealed between withdrawals and re-seal straight after taking produce out. [MS4]
  [ ] 9. Feel the silo wall for warm spots and check for condensation under the lid. [MS5]
  [ ] 10. Keep a storage record: date in, quantity, each inspection and anything removed. [LT1]
  [ ] 11. If insects or mould are spreading, separate the affected lot and get advice from a licensed pest-control operator or the extension officer; do not apply chemicals yourself. [LT2]
Before taking out:
  [ ] 12. Use the oldest stock first and sieve out any insect damage before milling or sale. [WH5]
Say 'show my checklist' to see it again, 'change' to revise it or 'discard' to delete it.
```

**User:** change the duration to 8 months

> `intent=revise (0.93)` `stage=confirming` `policy:revise_start > state:slots_updated > validate:plan=ok > action:confirm_plan`

**Assistant:**
```
Okay, let's revise CHK-1001. It stays active until you confirm the new plan. Updated duration: 4 months (120 days) -> 8 months (240 days).
Plan: Wheat in a metal silo for 8 months (240 days). The guide allows up to 1 year (365 days) for this, so it is within the limit.
Shall I build the checklist? (yes/no)
```

**User:** yes

> `intent=affirm (1.00)` `stage=issued` `action:checklist_issued(CHK-1002)`

**Assistant:**
```
Your checklist has been revised (previous checklist CHK-1001 replaced).
  Checklist ID: CHK-1002
  Wheat in a metal silo for 8 months (240 days)
  Start: Tue 01 Dec 2026   Planned end: Thu 29 Jul 2027   Guide limit: 1 year (365 days)
  Conditions: cool, dry and shaded; keep moisture at or below the safe limit; silo stays sealed
Before storing:
  [ ] 1. Dry the grain to 12% moisture or lower and let it cool before filling. [WH1]
  [ ] 2. Clean the grain: remove chaff, broken kernels, dust and any infested lots. [WH2]
  [ ] 3. Do not mix newly harvested wheat with old stock. [WH3]
Setting up the storage:
  [ ] 4. Clean the silo, check for rust or holes and place it on a raised platform under shade. [MS1]
  [ ] 5. Fill the silo completely with cool, dry produce and close the inlet and outlet tightly. [MS2]
  [ ] 6. Seal the inlet and outlet lids with rubber bands or tape so the silo is airtight. [MS3]
While stored (inspect every 30 days: 31 Dec, 30 Jan, 01 Mar, 31 Mar ... (8 inspections in total)):
  [ ] 7. Look for live insects, webbing, a musty smell or warm spots in the grain. [WH4]
  [ ] 8. Keep the lids sealed between withdrawals and re-seal straight after taking produce out. [MS4]
  [ ] 9. Feel the silo wall for warm spots and check for condensation under the lid. [MS5]
  [ ] 10. Keep a storage record: date in, quantity, each inspection and anything removed. [LT1]
  [ ] 11. If insects or mould are spreading, separate the affected lot and get advice from a licensed pest-control operator or the extension officer; do not apply chemicals yourself. [LT2]
Before taking out:
  [ ] 12. Use the oldest stock first and sieve out any insect damage before milling or sale. [WH5]
Say 'show my checklist' to see it again, 'change' to revise it or 'discard' to delete it.
```

**User:** show my checklist

> `intent=status (0.92)` `stage=issued` `policy:status`

**Assistant:**
```
Here is your current checklist.
  Checklist ID: CHK-1002
  Wheat in a metal silo for 8 months (240 days)
  Start: Tue 01 Dec 2026   Planned end: Thu 29 Jul 2027   Guide limit: 1 year (365 days)
  Conditions: cool, dry and shaded; keep moisture at or below the safe limit; silo stays sealed
Before storing:
  [ ] 1. Dry the grain to 12% moisture or lower and let it cool before filling. [WH1]
  [ ] 2. Clean the grain: remove chaff, broken kernels, dust and any infested lots. [WH2]
  [ ] 3. Do not mix newly harvested wheat with old stock. [WH3]
Setting up the storage:
  [ ] 4. Clean the silo, check for rust or holes and place it on a raised platform under shade. [MS1]
  [ ] 5. Fill the silo completely with cool, dry produce and close the inlet and outlet tightly. [MS2]
  [ ] 6. Seal the inlet and outlet lids with rubber bands or tape so the silo is airtight. [MS3]
While stored (inspect every 30 days: 31 Dec, 30 Jan, 01 Mar, 31 Mar ... (8 inspections in total)):
  [ ] 7. Look for live insects, webbing, a musty smell or warm spots in the grain. [WH4]
  [ ] 8. Keep the lids sealed between withdrawals and re-seal straight after taking produce out. [MS4]
  [ ] 9. Feel the silo wall for warm spots and check for condensation under the lid. [MS5]
  [ ] 10. Keep a storage record: date in, quantity, each inspection and anything removed. [LT1]
  [ ] 11. If insects or mould are spreading, separate the affected lot and get advice from a licensed pest-control operator or the extension officer; do not apply chemicals yourself. [LT2]
Before taking out:
  [ ] 12. Use the oldest stock first and sieve out any insect damage before milling or sale. [WH5]
Say 'show my checklist' to see it again, 'change' to revise it or 'discard' to delete it.
```

**User:** discard my checklist

> `intent=discard (0.94)` `stage=discard_confirm` `policy:ask_discard_confirmation`

**Assistant:**
```
Do you want to discard checklist CHK-1002 (Wheat in a metal silo for 8 months (240 days))? (yes/no)
```

**User:** yes

> `intent=affirm (1.00)` `stage=collecting` `policy:discard_confirmed`

**Assistant:**
```
Checklist CHK-1002 has been discarded. Say 'plan' to build a new one, or 'bye' to finish.
```

**User:** bye

> `intent=goodbye (0.97)` `stage=ended` `policy:goodbye`

**Assistant:**
```
Thank you. Goodbye!
```
