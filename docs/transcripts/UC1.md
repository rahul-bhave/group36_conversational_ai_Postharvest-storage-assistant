# UC1 - Step-by-step plan (context carried across turns)

Clock frozen at 2026-12-01. Success criterion met: **PASS**

**User:** hi

> `intent=greet (0.94)` `stage=collecting` `policy:greet > action:ask(crop)`

**Assistant:**
```
Hello! I'm the postharvest storage assistant (demo with a synthetic sample guide). Tell me the crop, how you will store it and for how long, and I'll build a storage checklist.
Which crop do you want to store? (Wheat, Rice (paddy), Maize, Chickpea, Potato, Onion, Tomato, Apple)
```

**User:** I want to store my harvest

> `intent=plan (0.97)` `stage=collecting` `policy:start_plan > action:ask(crop)`

**Assistant:**
```
Sure, let's plan the storage. Which crop do you want to store? (Wheat, Rice (paddy), Maize, Chickpea, Potato, Onion, Tomato, Apple)
```

**User:** wheat

> `intent=inform (0.29)` `stage=collecting` `nlu:low_confidence(out_of_scope 0.29)->inform > state:slots_updated > action:ask(storage_type)`

**Assistant:**
```
How will you store the wheat? The guide covers hermetic bags, a metal silo, jute bags in a warehouse. You can also say 'recommend'.
```

**User:** hermetic bags

> `intent=inform (0.76)` `stage=collecting` `nlu:statement_with_entities(faq 0.76)->inform > state:slots_updated > action:ask(duration)`

**Assistant:**
```
For how long do you plan to store it? For example '3 weeks', '4 months' or '90 days'.
```

**User:** 6 months

> `intent=inform (0.13)` `stage=confirming` `nlu:low_confidence(more_options 0.13)->inform > state:slots_updated > validate:plan=ok > action:confirm_plan`

**Assistant:**
```
Plan: Wheat in hermetic bags for 6 months (180 days). The guide allows up to 1 year (365 days) for this, so it is within the limit.
Shall I build the checklist? (yes/no)
```

**User:** yes

> `intent=affirm (1.00)` `stage=issued` `action:checklist_issued(CHK-1001)`

**Assistant:**
```
Your storage checklist is ready.
  Checklist ID: CHK-1001
  Wheat in hermetic bags for 6 months (180 days)
  Start: Tue 01 Dec 2026   Planned end: Sun 30 May 2027   Guide limit: 1 year (365 days)
  Conditions: cool, dry and shaded; keep moisture at or below the safe limit; bags stay sealed
Before storing:
  [ ] 1. Dry the grain to 12% moisture or lower and let it cool before filling. [WH1]
  [ ] 2. Clean the grain: remove chaff, broken kernels, dust and any infested lots. [WH2]
  [ ] 3. Do not mix newly harvested wheat with old stock. [WH3]
Setting up the storage:
  [ ] 4. Check each liner for holes by filling it with air before use. [HB1]
  [ ] 5. Fill the bag, press out as much air as possible, then twist and tie each layer separately. [HB2]
  [ ] 6. Keep bags on pallets in shade, away from sharp objects and rodents. [HB3]
While stored (inspect every 30 days: 31 Dec, 30 Jan, 01 Mar, 31 Mar ... (6 inspections in total)):
  [ ] 7. Look for live insects, webbing, a musty smell or warm spots in the grain. [WH4]
  [ ] 8. Do not open the bags during storage; every opening lets oxygen back in. [HB4]
  [ ] 9. Inspect the outside of the bags for punctures or rodent damage and re-bag if a liner is holed. [HB5]
  [ ] 10. Keep a storage record: date in, quantity, each inspection and anything removed. [LT1]
  [ ] 11. If insects or mould are spreading, separate the affected lot and get advice from a licensed pest-control operator or the extension officer; do not apply chemicals yourself. [LT2]
Before taking out:
  [ ] 12. Use the oldest stock first and sieve out any insect damage before milling or sale. [WH5]
Say 'show my checklist' to see it again, 'change' to revise it or 'discard' to delete it.
```
