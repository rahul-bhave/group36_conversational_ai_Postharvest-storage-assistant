# UC2 - One-shot request; nothing is asked twice

Clock frozen at 2026-12-01. Success criterion met: **PASS**

**User:** Store onions in a ventilated shed for 4 months

> `intent=inform (0.26)` `stage=confirming` `nlu:low_confidence(plan 0.26)->inform > state:slots_updated > validate:plan=ok > action:confirm_plan`

**Assistant:**
```
Plan: Onion in a ventilated shed for 4 months (120 days). The guide allows up to 5 months (150 days) for this, so it is within the limit.
Shall I build the checklist? (yes/no)
```

**User:** yes please

> `intent=affirm (1.00)` `stage=issued` `action:checklist_issued(CHK-1001)`

**Assistant:**
```
Your storage checklist is ready.
  Checklist ID: CHK-1001
  Onion in a ventilated shed for 4 months (120 days)
  Start: Tue 01 Dec 2026   Planned end: Wed 31 Mar 2027   Guide limit: 5 months (150 days)
  Conditions: dry, airy and shaded; 25 to 30 C at 65 to 70% relative humidity
Before storing:
  [ ] 1. Cure the bulbs in shade for 10 to 15 days until the necks are tight and the outer skins are dry. [ON1]
  [ ] 2. Cut the tops leaving a 2 to 3 cm neck; sort out thick-necked, bruised, doubled and sprouted bulbs. [ON2]
  [ ] 3. Keep bulbs dry at all times; never store onions that were rained on without re-drying. [ON3]
Setting up the storage:
  [ ] 4. Use a raised, roofed structure with open or slatted sides so air can pass through. [VS1]
  [ ] 5. Keep the produce in layers or stacks no deeper than 1 to 1.5 m so air reaches the middle. [VS2]
  [ ] 6. Protect the produce from rain, direct sun and ground moisture. [VS3]
While stored (inspect every 10 days: 11 Dec, 21 Dec, 31 Dec, 10 Jan ... (12 inspections in total)):
  [ ] 7. Check for sprouting, rooting, black mould and soft or smelly bulbs; remove them at once. [ON4]
  [ ] 8. Turn or re-stack the produce if the middle of the heap feels warm or damp. [VS4]
  [ ] 9. Close the side curtains during rain or fog and open them again in dry weather. [VS5]
  [ ] 10. Keep a storage record: date in, quantity, each inspection and anything removed. [LT1]
  [ ] 11. If insects or mould are spreading, separate the affected lot and get advice from a licensed pest-control operator or the extension officer; do not apply chemicals yourself. [LT2]
Before taking out:
  [ ] 12. Grade again when taking out; sell or use bulbs that are starting to sprout first. [ON5]
Say 'show my checklist' to see it again, 'change' to revise it or 'discard' to delete it.
```
