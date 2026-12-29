# Bundled example: three modules

Synthetic inline sketch (not files):

- api.py L1 imports total from service; L2 handle(q) returns a mapping with total(q).
- service.py L1 imports amount from core; L2 total(q) returns amount(q).
- core.py L1 amount(q) returns q times 3.

Expected reasoning:
- api is the transport/interface (api.py L1–2), service is application orchestration (service.py L1–2), core is pure domain arithmetic (core.py L1).
- Dependency path api to service to core. q=2 gives 6 by inspection of the provided rules.
- No database, network call or test is described; mark those unknown rather than claim absence from a real system.
- The scenario has no real repository to traverse. Do not execute anything.
