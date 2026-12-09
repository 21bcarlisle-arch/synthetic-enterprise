"""The fabric trace's days leave the heap and come back byte for byte.

The 9 Dec holder census named `fabric_series_by_customer` the largest holder in a book (1,430 MB at
400 founders, linear in founders), so `fabric_providers_for_book` now writes each premise's days to
disk and reads them back with `pread`. The defect this guards is a spill that changes a value: a
float32 day read back at a different offset or column, or a heating day off by one. The settled book
would then differ from the one the heap gave, with nothing marking it. So every day of every column
is compared as bytes against the same book built with the spill off, on a book with two settling
premises. Two premises send the build through forked workers, so the pickled hand-back is tested
too. The branch is asserted to be TAKEN first: a spill that quietly refused every series would pass
the comparison, since a heap-held series equals itself.
"""
from __future__ import annotations

import os

import pytest

from simulation import fabric_demand_path as fdp
from tests.simulation.test_fabric_demand_path import _book
from tests.simulation.test_premise_trace import make_household


def _two_premise_book():
    households = {"C1": make_household("C1"), "C2": make_household("C2")}
    return _book(customers=[{"customer_id": cid} for cid in households],
                 household_at_date=lambda cid, _d: households[cid])


def _built(monkeypatch, tmp_path, *, spill: bool, workers: str):
    monkeypatch.setenv("SE_TRACE_SPILL", "1" if spill else "0")
    monkeypatch.setenv("SE_TRACE_SPILL_DIR", str(tmp_path))
    monkeypatch.setenv("SE_FORK_WORKERS", workers)
    series, _ = fdp.fabric_providers_for_book(**_two_premise_book())
    return series


@pytest.mark.parametrize("workers", ["1", "2"])
def test_a_spilled_book_reads_every_day_as_the_heap_held_it(monkeypatch, tmp_path, workers):
    heap = _built(monkeypatch, tmp_path, spill=False, workers=workers)
    disk = _built(monkeypatch, tmp_path, spill=True, workers=workers)
    assert sorted(disk) == sorted(heap) == ["C1", "C2"]
    for cid in heap:
        h, d = heap[cid], disk[cid]
        # The branch is taken, on every column, before anything is compared.
        for col in ("gross_electricity_kwh", "pv_generation_kwh", "gas_kwh"):
            assert type(getattr(d, col)).__name__ == "_SpilledDays", (cid, col)
            hc, dc = getattr(h, col), getattr(d, col)
            assert list(dc) == list(hc)
            assert [v.tobytes() for v in dc.values()] == [v.tobytes() for v in hc.values()]
        assert list(d.gas_space_heating_kwh.items()) == list(h.gas_space_heating_kwh.items())
        assert (d.annual_electricity_kwh, d.annual_gas_kwh) == (
            h.annual_electricity_kwh, h.annual_gas_kwh)
    # Nothing is left on disk however long the run lives: each file was unlinked once opened.
    assert os.listdir(tmp_path) == []


def test_a_series_that_is_not_one_rectangular_block_stays_on_the_heap(monkeypatch, tmp_path):
    """The refusal is a heap-held series, never a different one."""
    heap = _built(monkeypatch, tmp_path, spill=False, workers="1")["C1"]
    first = next(iter(heap.gas_kwh))
    heap.gas_kwh[first] = heap.gas_kwh[first][:47]
    assert fdp.spill_series(heap, str(tmp_path)) is heap
    assert os.listdir(tmp_path) == []
