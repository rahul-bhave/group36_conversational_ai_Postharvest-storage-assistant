# UC4 - Plan not allowed by the guide; alternatives offered and accepted

Clock frozen at 2026-12-01. Success criterion met: **PASS**

**User:** Keep potatoes in hermetic bags for 6 months

> `intent=inform (0.95)` `stage=offering` `nlu:statement_with_entities(faq 0.95)->inform > state:slots_updated > validate:plan=unsuitable > action:offer_alternatives(full_duration,other_storage_shorter,other_storage_shorter)`

**Assistant:**
```
The sample guide does not allow storing potato in hermetic bags: fresh produce needs air; sealed in an airtight bag it sweats and rots. Here is what the guide allows instead:
  1. Cold storage for 6 months (180 days) (guide limit 8 months (240 days))
  2. A ventilated shed for 3 months (90 days) (the longest the guide allows)
  3. Jute bags in a warehouse for 3 weeks (21 days) (the longest the guide allows)
Reply with the option number, or give me a different storage type or duration.
```

**User:** option 1

> `intent=more_options (0.39)` `stage=confirming` `policy:option_selected > validate:plan=ok > action:confirm_plan`

**Assistant:**
```
Plan: Potato in cold storage for 6 months (180 days). The guide allows up to 8 months (240 days) for this, so it is within the limit.
Shall I build the checklist? (yes/no)
```

**User:** yes

> `intent=affirm (1.00)` `stage=issued` `action:checklist_issued(CHK-1001)`

**Assistant:**
```
Your storage checklist is ready.
  Checklist ID: CHK-1001
  Potato in cold storage for 6 months (180 days)
  Start: Tue 01 Dec 2026   Planned end: Sun 30 May 2027   Guide limit: 8 months (240 days)
  Conditions: 2 to 4 C at 90 to 95% relative humidity, in the dark
Before storing:
  [ ] 1. Cure the tubers for 10 to 14 days in shade so the skin sets and wounds heal. [PO1]
  [ ] 2. Sort out cut, bruised, green and diseased tubers; store only sound ones. [PO2]
  [ ] 3. Do not wash potatoes before storage; brush off loose soil. [PO3]
Setting up the storage:
  [ ] 4. Confirm the room is at the set temperature and humidity before loading and that the thermometer works. [CS1]
  [ ] 5. Stack crates or bags with air gaps between stacks and away from the walls and the cooling unit. [CS2]
  [ ] 6. Label each lot with the crop, date in and planned date out. [CS3]
While stored (inspect every 15 days: 16 Dec, 31 Dec, 15 Jan, 30 Jan ... (12 inspections in total)):
  [ ] 7. Check for sprouting, soft rot, greening and a bad smell; remove affected tubers at once. [PO4]
  [ ] 8. Record room temperature and humidity every day; report any rise at once. [CS4]
  [ ] 9. Keep the door closed, check for water dripping on the produce and for power cuts. [CS5]
  [ ] 10. Keep a storage record: date in, quantity, each inspection and anything removed. [LT1]
  [ ] 11. If insects or mould are spreading, separate the affected lot and get advice from a licensed pest-control operator or the extension officer; do not apply chemicals yourself. [LT2]
Before taking out:
  [ ] 12. Bring cold-stored potatoes up to room temperature slowly before handling or sale. [PO5]
Say 'show my checklist' to see it again, 'change' to revise it or 'discard' to delete it.
```
