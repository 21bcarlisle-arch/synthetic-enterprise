**Severity:** LATENT · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`
**Knowledge:** debt-and-collections (`docs/market_research/company_debt_management.md`, "Small balances and households on the PSR")

# The PSR hold on the collections ladder is built, and no run hands it the register (2026-12-08)

EP4 EH-M2 is closed in the desk but not yet live. `CollectionsJourneyDesk` takes `psr_record`, the
company's own `PriorityServicesRegister.get_record`. Given that, it holds an account active on the
register below the final notice and the prepayment-or-agency rung, and it counts each rung it
withholds in `escalations_held`. `PaymentObservationConsumer` builds the desk and passes no
`psr_record`. Its own comment says "the PSR register is not handed to this consumer". So in a run
no household is held.

The run already builds the company's register from framed registration wires. It does this where
the world discloses on each point's first supplied day: `simulation/run_phase2b.py`, the
save-offer and move paths, and the `_psr_registrations` summary near line 1985. What is missing is
one register per run, owned by the company and fed by those wires, handed to the consumer as
`psr_record`.

**Next step:** give the consumer a `psr_register` argument and pass `psr_record=register.get_record`.
Feed it the same wires the run already frames, and never the latent vulnerability state. Then read
`escalations_held` on a book, and predict before the run how many journeys the hold touches. The
2018 national registration share is about 24% (`debt_and_collections.md` §10.2). The book's
registered share comes from the world's disclosure rate, not from that figure.

**Disposition:** done at `1adcbe0590` (wiring: consumer `psr_register`, triad `escalations_held`, run register fed only by framed wires, control `tests/background/test_the_run_hands_the_psr_register_to_the_collections_desk.py`). The book reading of `escalations_held`, with its prediction filed first, is not done here; it is handed on as `ep4-read-the-psr-hold-on-a-book`.
