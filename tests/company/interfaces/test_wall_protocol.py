"""Tests for the company's wire protocol for the wall envelope (atom EP6).

The subject is `company/interfaces/wall_protocol.py`. Its single load-bearing
claim is that **absence is never agreement**: a message that does not state its
`schema_version` is refused, rather than silently credited with whatever version
this process happens to be compiled against.

R15 governs how that claim is tested. A control counts as evidence only if a
MUTATION proves it fires on its own named defect, so the defect is built here
and run beside the control (`test_mutant_decoder_...`) rather than described.
Two further R15 patterns are checked by construction:

  TAUTOLOGY   -- the refusal fixtures below are hand-authored dicts, never
                 `encode_request` output, so the decoder is not being checked
                 against its own arithmetic. And the wire field sets are checked
                 against `dataclasses.fields` of the envelope, an independent
                 source, so a field added to the contract cannot silently fail
                 to cross.
  FAIL-OPEN   -- `test_refuses_...` sweeps the empty/null/malformed inputs a
                 permissive decoder waves through.
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import enum
import json
import typing

import pytest

from company.interfaces.wall_protocol import (
    REQUEST_WIRE_FIELDS,
    RESPONSE_WIRE_FIELDS,
    SUPPORTED_SCHEMA_VERSIONS,
    WallProtocolError,
    decode_request,
    decode_response,
    encode_request,
    encode_response,
)
from interface.contracts.wall_envelope import (
    ErrorDetail,
    WallRequest,
    WallResponse,
    WallStatus,
)

AS_OF = dt.datetime(2024, 3, 1, 12, 0, 0)
EMITTED = dt.datetime(2024, 3, 1, 12, 0, 5)
OBSERVED = dt.datetime(2024, 3, 4, 9, 30, 0)

# A payload codec of the shape a real crossing supplies: the payload is the
# crossing's business, opaque to the protocol.
IDENTITY = dict


def _dictish(value):
    return value


def _wire_request(**overrides) -> dict:
    """A hand-authored request on the wire. NOT produced by `encode_request` --
    the refusal tests must not be checked against the encoder's own arithmetic
    (R15 TAUTOLOGY), so this fixture is the independent sample."""
    message = {
        "correlation_id": "corr-1",
        "request_type": "meter_read.fetch",
        "schema_version": 1,
        "as_of": "2024-03-01T12:00:00",
        "emitted_at": "2024-03-01T12:00:05",
        "payload": {"mpan": "1234"},
    }
    message.update(overrides)
    return message


def _wire_response(**overrides) -> dict:
    message = {
        "correlation_id": "corr-1",
        "status": "OK",
        "schema_version": 1,
        "observed_at": "2024-03-04T09:30:00",
        "valid_time": "2024-03-02",
        "payload": {"kwh": 12.5},
        "error": None,
    }
    message.update(overrides)
    return message


# ---------------------------------------------------------------------------
# the vintage stamp reaches the wire -- the 9-of-9 requirement of EP7..EP15
# ---------------------------------------------------------------------------


def test_the_vintage_stamp_is_on_the_wire_for_both_shapes():
    request = WallRequest(
        correlation_id="corr-1",
        request_type="meter_read.fetch",
        schema_version=1,
        as_of=AS_OF,
        emitted_at=EMITTED,
        payload={"mpan": "1234"},
    )
    response = WallResponse(
        correlation_id="corr-1",
        status=WallStatus.OK,
        schema_version=1,
        observed_at=OBSERVED,
        valid_time=dt.date(2024, 3, 2),
        payload={"kwh": 12.5},
    )
    assert encode_request(request, encode_payload=_dictish)["schema_version"] == 1
    assert encode_response(response, encode_payload=_dictish)["schema_version"] == 1


def test_both_bitemporal_coordinates_cross_so_a_restatement_is_expressible():
    """A restatement is a later `observed_at` for the same `valid_time`. That is
    only expressible if BOTH reach the receiver -- so a wire that dropped either
    would make the bitemporal contract unusable at the far end."""
    first = WallResponse(
        correlation_id="corr-1",
        status=WallStatus.OK,
        schema_version=1,
        observed_at=dt.datetime(2024, 3, 4, 9, 30),
        valid_time=dt.date(2024, 3, 2),
        payload={"kwh": 12.5},
    )
    restated = dataclasses.replace(
        first, observed_at=dt.datetime(2024, 3, 20, 9, 30), payload={"kwh": 13.0}
    )
    a = encode_response(first, encode_payload=_dictish)
    b = encode_response(restated, encode_payload=_dictish)
    assert a["valid_time"] == b["valid_time"] == "2024-03-02"
    assert a["observed_at"] < b["observed_at"]


# ---------------------------------------------------------------------------
# THE NAMED DEFECT, and its mutation
# ---------------------------------------------------------------------------


def test_a_request_without_its_version_is_refused():
    wire = _wire_request()
    del wire["schema_version"]
    with pytest.raises(WallProtocolError) as caught:
        decode_request(wire, decode_payload=_dictish)
    assert caught.value.reason == "MISSING_FIELD"


def test_a_response_without_its_version_is_refused():
    wire = _wire_response()
    del wire["schema_version"]
    with pytest.raises(WallProtocolError) as caught:
        decode_response(wire, decode_payload=_dictish)
    assert caught.value.reason == "MISSING_FIELD"


def test_null_control_the_same_message_with_its_version_decodes():
    """The NULL CONTROL for the two tests above: the sample moves (the field is
    restored), the law does not. Without this, `raises` could be firing on
    anything else wrong with the fixture."""
    assert decode_request(_wire_request(), decode_payload=_dictish).schema_version == 1
    assert decode_response(_wire_response(), decode_payload=_dictish).schema_version == 1


def test_mutant_decoder_with_a_defaulting_read_silently_relabels_an_old_message():
    """THE MUTATION (R15). The defect this module exists to refuse, built here and
    run on the same bytes as the control.

    The mutant is the sibling pattern shipped in `tools/*_port.py`:
    `entry.get("schema_version", <the reader's own current constant>)`. Give it a
    v1-era message that predates the version field and it reports the message as
    the reader's version -- a silent relabel, indistinguishable from a message
    that genuinely agreed. The shipped decoder refuses the identical bytes.

    If the MISSING_FIELD guard were removed from `_require_exact_fields`, the
    second half of this test goes green and the module's whole claim is void.
    """
    readers_own_current_version = 2
    unstamped = _wire_request()
    del unstamped["schema_version"]

    # the mutant: fails open, and cannot tell absence from agreement
    mutant_version = unstamped.get("schema_version", readers_own_current_version)
    assert mutant_version == readers_own_current_version
    stamped_v2 = _wire_request(schema_version=readers_own_current_version)
    assert mutant_version == stamped_v2.get("schema_version", readers_own_current_version)

    # the control: the two are not the same message, and one of them does not cross
    with pytest.raises(WallProtocolError) as caught:
        decode_request(unstamped, decode_payload=_dictish)
    assert caught.value.reason == "MISSING_FIELD"


def test_an_unknown_dialect_is_refused_distinguishably_from_an_absent_one():
    """"You did not say what you speak" and "you speak a dialect I do not know"
    are different failures needing different repairs, so they carry different
    reasons rather than one generic parse error."""
    unknown = max(SUPPORTED_SCHEMA_VERSIONS) + 1
    with pytest.raises(WallProtocolError) as caught:
        decode_request(_wire_request(schema_version=unknown), decode_payload=_dictish)
    assert caught.value.reason == "UNSUPPORTED_VERSION"

    missing = _wire_request()
    del missing["schema_version"]
    with pytest.raises(WallProtocolError) as other:
        decode_request(missing, decode_payload=_dictish)
    assert other.value.reason != caught.value.reason


# ---------------------------------------------------------------------------
# FAIL-OPEN sweep
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("wire", [None, {}, "", 0, [], "{}"])
def test_refuses_the_empty_and_malformed_inputs_a_permissive_decoder_waves_through(wire):
    with pytest.raises(WallProtocolError):
        decode_request(wire, decode_payload=_dictish)
    with pytest.raises(WallProtocolError):
        decode_response(wire, decode_payload=_dictish)


@pytest.mark.parametrize(
    "overrides,reason",
    [
        ({"correlation_id": ""}, "MALFORMED_FIELD"),
        ({"correlation_id": None}, "MALFORMED_FIELD"),
        ({"schema_version": "1"}, "MALFORMED_FIELD"),
        ({"schema_version": True}, "MALFORMED_FIELD"),
        ({"as_of": "not-a-timestamp"}, "MALFORMED_FIELD"),
        ({"as_of": None}, "MALFORMED_FIELD"),
        ({"request_type": ""}, "MALFORMED_FIELD"),
    ],
)
def test_a_present_but_unusable_field_is_refused(overrides, reason):
    with pytest.raises(WallProtocolError) as caught:
        decode_request(_wire_request(**overrides), decode_payload=_dictish)
    assert caught.value.reason == reason


def test_a_boolean_version_is_not_read_as_version_one():
    """`True == 1` in Python, so a decoder that only checked membership in the
    supported set would accept `True` as v1. The int check is what stops it."""
    assert True == 1  # noqa: E712 -- the premise of the test, stated
    with pytest.raises(WallProtocolError) as caught:
        decode_request(_wire_request(schema_version=True), decode_payload=_dictish)
    assert caught.value.reason == "MALFORMED_FIELD"


def test_an_unrecognised_field_is_refused_rather_than_silently_tolerated():
    with pytest.raises(WallProtocolError) as caught:
        decode_request(_wire_request(extra_field="surprise"), decode_payload=_dictish)
    assert caught.value.reason == "UNKNOWN_FIELD"


def test_an_explicit_null_and_an_absent_key_are_different_facts():
    """`valid_time: None` is a legitimate answer (not every payload is about a
    dated fact). An absent `valid_time` KEY is a message that never said. The
    decoder accepts the first and refuses the second."""
    assert decode_response(
        _wire_response(valid_time=None), decode_payload=_dictish
    ).valid_time is None

    absent = _wire_response()
    del absent["valid_time"]
    with pytest.raises(WallProtocolError) as caught:
        decode_response(absent, decode_payload=_dictish)
    assert caught.value.reason == "MISSING_FIELD"


# ---------------------------------------------------------------------------
# the envelope's own invariants survive the crossing
# ---------------------------------------------------------------------------


def test_a_wire_message_violating_the_envelope_never_becomes_an_object():
    """An OK with no payload, and a TIMEOUT carrying one, are refused as
    CONTRACT_VIOLATION -- one exception type at the seam, and no half-built
    object reaches company logic."""
    for overrides in (
        {"status": "OK", "payload": None},
        {"status": "TIMEOUT", "payload": {"kwh": 12.5}},
        {"status": "ERROR", "payload": None, "error": None},
    ):
        with pytest.raises(WallProtocolError) as caught:
            decode_response(_wire_response(**overrides), decode_payload=_dictish)
        assert caught.value.reason == "CONTRACT_VIOLATION", overrides


def test_an_unknown_status_is_refused():
    with pytest.raises(WallProtocolError) as caught:
        decode_response(_wire_response(status="PROBABLY_FINE"), decode_payload=_dictish)
    assert caught.value.reason == "MALFORMED_FIELD"


# ---------------------------------------------------------------------------
# indistinguishability: the round trip is lossless for every status
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "status,payload,error,valid_time",
    [
        (WallStatus.OK, {"kwh": 12.5}, None, dt.date(2024, 3, 2)),
        (WallStatus.OK, {"kwh": 0.0}, None, None),
        (WallStatus.TIMEOUT, None, None, dt.date(2024, 3, 2)),
        (WallStatus.NOT_KNOWABLE_YET, None, None, None),
        (WallStatus.ERROR, None, ErrorDetail(code="E_UPSTREAM", message="bureau down"), None),
    ],
)
def test_a_response_survives_the_round_trip_unchanged_for_every_status(
    status, payload, error, valid_time
):
    """The company must be unable to tell a message that crossed a wire from one
    handed over in-process. That is only true if the crossing is lossless, and it
    must hold for the honest non-answers -- NOT_KNOWABLE_YET and TIMEOUT are the
    statuses a real counterparty produces and a mock one is tempted to skip."""
    original = WallResponse(
        correlation_id="corr-1",
        status=status,
        schema_version=1,
        observed_at=OBSERVED,
        valid_time=valid_time,
        payload=payload,
        error=error,
    )
    wire = encode_response(original, encode_payload=_dictish)
    assert json.loads(json.dumps(wire)) == wire, "the wire form must survive real transport"
    assert decode_response(wire, decode_payload=_dictish) == original


def test_a_request_survives_the_round_trip_unchanged():
    original = WallRequest(
        correlation_id="corr-1",
        request_type="meter_read.fetch",
        schema_version=1,
        as_of=AS_OF,
        emitted_at=EMITTED,
        payload={"mpan": "1234"},
    )
    wire = encode_request(original, encode_payload=_dictish)
    assert json.loads(json.dumps(wire)) == wire
    assert decode_request(wire, decode_payload=_dictish) == original


def test_as_of_and_emitted_at_stay_distinct_across_the_wire():
    """WallRequest never conflates "when I asked" with "as of when I want the
    answer" -- a reconciliation job replaying old requests has them far apart, and
    a wire that collapsed them would silently lift the Blindfold."""
    original = WallRequest(
        correlation_id="corr-1",
        request_type="meter_read.fetch",
        schema_version=1,
        as_of=dt.datetime(2022, 1, 1, 0, 0),
        emitted_at=dt.datetime(2024, 3, 1, 12, 0),
        payload={},
    )
    decoded = decode_request(
        encode_request(original, encode_payload=_dictish), decode_payload=_dictish
    )
    assert decoded.as_of == original.as_of
    assert decoded.emitted_at == original.emitted_at
    assert decoded.as_of != decoded.emitted_at


# ---------------------------------------------------------------------------
# independence: the wire field sets are checked against the CONTRACT
# ---------------------------------------------------------------------------


def test_the_wire_carries_every_field_the_envelope_declares():
    """The anti-drift control, and the reason it is not a tautology: the expected
    sets come from `dataclasses.fields` on the shared contract, not from this
    module's own constants. Add a field to `WallRequest`/`WallResponse` and this
    reds, instead of the new field silently never crossing -- which is exactly
    how `schema_version` came to be populated at all ten construction sites and
    present in zero published bytes."""
    assert REQUEST_WIRE_FIELDS == {f.name for f in dataclasses.fields(WallRequest)}
    assert RESPONSE_WIRE_FIELDS == {f.name for f in dataclasses.fields(WallResponse)}


def test_the_encoders_emit_exactly_the_declared_field_set():
    request = WallRequest(
        correlation_id="corr-1",
        request_type="t",
        schema_version=1,
        as_of=AS_OF,
        emitted_at=EMITTED,
        payload={},
    )
    response = WallResponse(
        correlation_id="corr-1",
        status=WallStatus.NOT_KNOWABLE_YET,
        schema_version=1,
        observed_at=OBSERVED,
        valid_time=None,
        payload=None,
    )
    assert set(encode_request(request, encode_payload=_dictish)) == REQUEST_WIRE_FIELDS
    assert set(encode_response(response, encode_payload=_dictish)) == RESPONSE_WIRE_FIELDS


def test_the_payload_codec_has_no_default_so_nothing_serialises_by_accident():
    """A codec that can serialise anything is a codec that can leak anything, so
    `encode_payload` is a required keyword argument with no fallback."""
    request = WallRequest(
        correlation_id="corr-1",
        request_type="t",
        schema_version=1,
        as_of=AS_OF,
        emitted_at=EMITTED,
        payload=object(),
    )
    with pytest.raises(TypeError):
        encode_request(request)  # type: ignore[call-arg]


def test_a_non_envelope_is_not_encodable():
    with pytest.raises(WallProtocolError) as caught:
        encode_request({"correlation_id": "corr-1"}, encode_payload=_dictish)  # type: ignore[arg-type]
    assert caught.value.reason == "NOT_A_MESSAGE"


# ===========================================================================
# THE FIRST MIGRATED CROSSING (2026-08-19, EP6 level 1 -> 2)
#
# Everything above tests the codec in isolation, which is why the atom stood at
# L1 "built and DARK": the only callers were its own tests. This section is the
# codec carrying a REAL crossing -- the live payment triad, which runs inside
# `simulation/run_phase2b.py` once per run -- and it is what an L2 "genuine
# artefacts, happy path" claim rests on.
#
# THE CLAIM UNDER TEST is the atom's own sentence: "a mock counterparty and a
# real one are indistinguishable to the company." Made falsifiable, that is
# `test_the_wire_fed_company_and_the_object_fed_company_believe_the_same_thing`
# -- two identical companies, one handed objects and one handed JSON bytes,
# reaching the same belief.
#
# INDEPENDENCE, and why it is real here rather than asserted. The encoder lives
# in `simulation/payment_seam_adapter.py` and the decoder in
# `company/billing/payment_observation_consumer.py`. Neither imports the other
# (proven below); the sim side may not import `company.*` at all. They agree
# only through `interface/contracts/payment_observable_seam.py` -- the way a
# real supplier agrees with a real bank: via the published schema. So this
# round-trip is not the decoder checked against its own arithmetic.
# ===========================================================================

from company.billing.payment_observation_consumer import (  # noqa: E402
    PaymentObservationConsumer,
    decode_observable_payload,
)
from interface.contracts.payment_observable_seam import (  # noqa: E402
    OBSERVABLE_RESPONSE_PAYLOAD_TYPES,
    PaymentRail,
    RemittanceAdvice,
)
from simulation.payment_seam_adapter import (  # noqa: E402
    PARTICIPANT_CREDENTIAL,
    PARTICIPANT_ID,
    SeamEncodeError,
    encode_observable_payload,
    encode_wall_response,
    frame_wire_message,
)

_VALUE_DATE = dt.date(2024, 3, 11)
_ADVICE = RemittanceAdvice(
    bank_reference="INV-9001",
    account_id="ACC-9001",
    amount_gbp=142.75,
    rail=PaymentRail.BACS_DIRECT_DEBIT,
    value_date=_VALUE_DATE,
)
_OK_RESPONSE = WallResponse(
    correlation_id="INV-9001",
    status=WallStatus.OK,
    schema_version=1,
    observed_at=dt.datetime(2024, 3, 11, 6, 0),
    valid_time=_VALUE_DATE,
    payload=_ADVICE,
)


def _through_real_json(response):
    """Encode with the counterparty's encoder and put the result through actual
    JSON, so what the company decodes is bytes it could have received off a
    socket -- not a dict that merely looks like one."""
    return json.loads(json.dumps(encode_wall_response(response)))


def _framed_json(response):
    """The same, FRAMED by the counterparty (atom EP6, pass 39) -- the shape
    that actually reaches `observe_wire`, participant identity and all.

    Handed over PROMPTLY (pass 49): the frame's delivery clock is the response's
    own `observed_at`, which is what a well-behaved bureau does and what
    `emit_wire_responses` stamps in production."""
    return json.loads(
        json.dumps(
            frame_wire_message(
                encode_wall_response(response), handed_over_at=response.observed_at
            )
        )
    )


def _decode_from_wire(wire):
    return decode_response(wire, decode_payload=decode_observable_payload)


def test_the_vintage_stamp_survives_real_json_and_is_read_from_the_message():
    """`schema_version` is populated at ten construction sites and, until this
    crossing was migrated, had never left a process -- "not a switch that is
    off, a wire that was never built". This asserts both halves: the stamp is IN
    the serialised bytes, and the value the company ends up with was READ from
    those bytes rather than supplied by the reader's own constant."""
    raw = json.dumps(encode_wall_response(_OK_RESPONSE))
    assert '"schema_version"' in raw
    assert _decode_from_wire(json.loads(raw)).schema_version == 1


def test_the_round_trip_is_lossless_through_the_two_independent_sides():
    assert _decode_from_wire(_through_real_json(_OK_RESPONSE)) == _OK_RESPONSE


def test_the_honest_non_answers_cross_too():
    """A `NOT_KNOWABLE_YET` is the answer a real counterparty gives and a mock is
    tempted to skip; it carries no payload by envelope invariant, and the wire
    must still state that null rather than omit the key."""
    unresolved = WallResponse(
        correlation_id="INV-9002",
        status=WallStatus.NOT_KNOWABLE_YET,
        schema_version=1,
        observed_at=dt.datetime(2024, 3, 11, 6, 0),
        valid_time=None,
        payload=None,
    )
    wire = _through_real_json(unresolved)
    assert wire["payload"] is None and wire["valid_time"] is None
    assert set(wire) == set(RESPONSE_WIRE_FIELDS)
    assert _decode_from_wire(wire) == unresolved


def test_the_wire_fed_company_and_the_object_fed_company_believe_the_same_thing():
    """THE ATOM'S CLAIM. Two identical consumers see the same observation, one
    as an in-process object (the mock) and one as JSON bytes (the real
    counterparty). If the transport were distinguishable to the company, these
    two snapshots would differ."""
    object_fed = PaymentObservationConsumer()
    wire_fed = PaymentObservationConsumer()

    assert object_fed.observe(_OK_RESPONSE) is True
    assert wire_fed.observe_wire(_framed_json(_OK_RESPONSE)) is True

    assert wire_fed.snapshot(_ADVICE.account_id, as_of=_VALUE_DATE) == object_fed.snapshot(_ADVICE.account_id, as_of=_VALUE_DATE)


def test_idempotency_survives_the_transport_swap():
    """`correlation_id` is the idempotency key, and it has to keep working when
    the same fact is re-DELIVERED as bytes -- a real feed redelivers."""
    consumer = PaymentObservationConsumer()
    wire = _framed_json(_OK_RESPONSE)
    assert consumer.observe_wire(wire) is True
    assert consumer.observe_wire(json.loads(json.dumps(wire))) is False


def test_the_two_sides_are_independent_code():
    """The agreement above must come from the published contract, not from one
    side importing the other -- otherwise the round-trip is a tautology."""
    import ast
    import inspect

    import simulation.payment_seam_adapter as adapter

    imported = set()
    for node in ast.walk(ast.parse(inspect.getsource(adapter))):
        if isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
        elif isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
    assert not [m for m in imported if m.split(".")[0] in {"company", "saas"}]
    assert "interface.contracts.payment_observable_seam" in imported


def test_every_payload_type_the_contract_defines_can_cross():
    """A decoder covering the three types this crossing happens to emit today
    would be a hole the day a fourth is emitted. The subject is the CONTRACT's
    own enumeration, so adding a payload type to the seam reds this test until
    it crosses."""
    assert len(OBSERVABLE_RESPONSE_PAYLOAD_TYPES) == 7  # v3: BacsArruddOutcomeV3 (the ARUDD line with its Bacs code)
    for payload_type in OBSERVABLE_RESPONSE_PAYLOAD_TYPES:
        hints = typing.get_type_hints(payload_type)
        built = payload_type(**{
            name: _specimen_for(name, declared) for name, declared in hints.items()
        })
        wire = json.loads(json.dumps(encode_observable_payload(built)))
        assert decode_observable_payload(wire) == built


def _specimen_for(name, declared):
    """A value of the type the CONTRACT declares, resolved from the dataclass
    rather than hand-listed, so a new field on any payload is covered without
    editing this file -- and a new field TYPE fails here loudly."""
    if declared is str:
        return f"specimen-{name}"
    if declared is float:
        return 12.5
    if declared is dt.date:
        return _VALUE_DATE
    if isinstance(declared, type) and issubclass(declared, enum.Enum):
        return list(declared)[0]
    raise AssertionError(
        f"{name}: no specimen for declared type {declared!r} -- a field "
        "type was added to the seam contract without deciding how it crosses"
    )


# ---------------------------------------------------------------------------
# R15 -- the payload guards, each killed and the defect shown
# ---------------------------------------------------------------------------


def _good_payload_wire():
    return json.loads(json.dumps(encode_observable_payload(_ADVICE)))


def test_R15_a_payload_missing_its_type_tag_is_refused():
    wire = _good_payload_wire()
    del wire["payload_type"]
    with pytest.raises(WallProtocolError) as caught:
        decode_observable_payload(wire)
    assert caught.value.reason == "MISSING_FIELD"


def test_R15_null_control_the_same_payload_with_its_tag_decodes():
    """The refusal above is about the TAG, not about a generally bad fixture:
    the identical dict with only the deleted key restored decodes."""
    assert decode_observable_payload(_good_payload_wire()) == _ADVICE


def test_R15_a_payload_type_off_this_seam_is_refused_not_guessed():
    wire = _good_payload_wire()
    wire["payload_type"] = "MeterRead"
    with pytest.raises(WallProtocolError) as caught:
        decode_observable_payload(wire)
    assert caught.value.reason == "UNKNOWN_FIELD"


def test_R15_a_missing_payload_field_is_never_defaulted():
    """The mirror of the envelope's absence-is-never-agreement rule, at payload
    depth: a bank advice missing its amount must not become GBP 0.00, which is
    a number the company would post to a ledger."""
    wire = _good_payload_wire()
    del wire["fields"]["amount_gbp"]
    with pytest.raises(WallProtocolError) as caught:
        decode_observable_payload(wire)
    assert caught.value.reason == "MISSING_FIELD"
    restored = _good_payload_wire()
    assert decode_observable_payload(restored).amount_gbp == _ADVICE.amount_gbp


def test_R15_an_unknown_payload_field_is_refused():
    wire = _good_payload_wire()
    wire["fields"]["settlement_hint"] = "pay it"
    with pytest.raises(WallProtocolError) as caught:
        decode_observable_payload(wire)
    assert caught.value.reason == "UNKNOWN_FIELD"


def test_R15_an_enum_value_the_contract_does_not_define_is_refused():
    wire = _good_payload_wire()
    wire["fields"]["rail"] = "carrier_pigeon"
    with pytest.raises(WallProtocolError) as caught:
        decode_observable_payload(wire)
    assert caught.value.reason == "MALFORMED_FIELD"


def test_R15_a_true_is_not_an_amount():
    """`True == 1` in Python, so a permissive numeric check credits a boolean as
    GBP 1.00. Separately guarded, separately proven -- as with the envelope's
    own int check on `schema_version`."""
    wire = _good_payload_wire()
    wire["fields"]["amount_gbp"] = True
    with pytest.raises(WallProtocolError) as caught:
        decode_observable_payload(wire)
    assert caught.value.reason == "MALFORMED_FIELD"


def test_R15_a_malformed_date_is_refused_not_dropped():
    wire = _good_payload_wire()
    wire["fields"]["value_date"] = "11/03/2024"
    with pytest.raises(WallProtocolError) as caught:
        decode_observable_payload(wire)
    assert caught.value.reason == "MALFORMED_FIELD"


def test_R15_the_encoder_refuses_a_payload_this_seam_does_not_define():
    """The encoder's half of the same rule: a counterparty that can serialise
    anything can leak anything."""
    with pytest.raises(SeamEncodeError):
        encode_observable_payload(object())


def test_R15_the_encoder_refuses_an_undefined_field_value_rather_than_stringifying():
    """`str(value)` is how an object's repr silently ships as a field and the
    receiver silently accepts a string.

    Reached through a GENUINE contract payload: the seam's dataclasses are
    frozen but not type-enforcing, so a counterparty can put anything in a
    field, and this is the case the type check exists for. (The look-alike
    test below is refused earlier, by class identity -- so it does NOT prove
    this guard, which is why both exist.)"""
    unshippable = dataclasses.replace(_ADVICE, rail=object())
    assert isinstance(unshippable, RemittanceAdvice)
    with pytest.raises(SeamEncodeError):
        encode_observable_payload(unshippable)


def test_R15_the_encoder_refuses_a_payload_class_that_only_looks_like_the_contracts():
    # A LOOK-ALIKE: same NAME and same field names as the contract's
    # RemittanceAdvice, but a different class, carrying one field the contract
    # does not define and has no wire form for. The encoder keys on class
    # IDENTITY, not on the name, so this is refused before the extra field is
    # ever reached -- a name check alone would have let it through.
    @dataclasses.dataclass(frozen=True)
    class RemittanceAdvice:  # noqa: F811 -- deliberately shadows the contract's
        bank_reference: str
        account_id: str
        amount_gbp: float
        rail: PaymentRail
        value_date: dt.date
        internal_scoring_note: object

    look_alike = RemittanceAdvice(
        bank_reference="INV-9001", account_id="ACC-9001", amount_gbp=1.0,
        rail=PaymentRail.CARD, value_date=_VALUE_DATE,
        internal_scoring_note=object(),
    )
    assert type(look_alike).__name__ == "RemittanceAdvice"
    # Audit b1 (2026-12-09): the undeclared field is refused by a LATER belt too, so a bare
    # raises() stayed green with the identity check gone. Name the belt this test is about.
    with pytest.raises(SeamEncodeError, match="is not one of the payload types"):
        encode_observable_payload(look_alike)


def test_R15_MUTANT_a_defaulting_payload_decoder_posts_cash_the_bank_never_advised():
    """The defect the missing-field guard exists to stop, BUILT and run beside
    the shipped decoder on identical bytes.

    The mutant does what a tolerant reader does -- fills an absent field from
    its own idea of a sensible default. The result is not an exception the
    company can act on; it is a RemittanceAdvice for GBP 0.00 that the bank
    never sent, indistinguishable at every later read site from a real one."""
    wire = _good_payload_wire()
    del wire["fields"]["amount_gbp"]

    def _mutant_decode(raw):
        body = dict(raw["fields"])
        body.setdefault("amount_gbp", 0.0)          # <-- the defect
        return RemittanceAdvice(
            bank_reference=body["bank_reference"],
            account_id=body["account_id"],
            amount_gbp=body["amount_gbp"],
            rail=PaymentRail(body["rail"]),
            value_date=dt.date.fromisoformat(body["value_date"]),
        )

    mutant = _mutant_decode(wire)
    assert mutant.amount_gbp == 0.0
    # ...and nothing downstream can tell that from a genuine zero-value advice.
    assert mutant == dataclasses.replace(_ADVICE, amount_gbp=0.0)

    with pytest.raises(WallProtocolError) as caught:
        decode_observable_payload(wire)
    assert caught.value.reason == "MISSING_FIELD"


def test_R15_a_refused_message_is_not_marked_processed():
    """A refusal is not an observation. If a malformed message consumed its
    `correlation_id`, a corrected re-delivery of the same fact -- which is what
    a real feed sends after a bad file -- could never land."""
    consumer = PaymentObservationConsumer()
    broken = _framed_json(_OK_RESPONSE)
    del broken["envelope"]["payload"]["fields"]["amount_gbp"]

    with pytest.raises(WallProtocolError):
        consumer.observe_wire(broken)
    assert consumer.observe_wire(_framed_json(_OK_RESPONSE)) is True


# ===========================================================================
# WHO IS SPEAKING (atom EP6, pass 39) -- the blind review's Q13.
#
# The 2026-08-20 cold-eyes walk went at this atom's headline claim and said:
# indistinguishability from a stand-in "is the property you get for free from
# any well-factored port". Q13 made it concrete -- there was no counterparty
# authentication anywhere below the port, so the company could not tell a real
# bank from anything at all that could format a dict. That is a control gap,
# not an abstraction, and the tests below are what closing it has to survive.
#
# R15 GOVERNS THIS SECTION TOO. Every refusal is exercised on a frame that is
# otherwise perfectly valid, so a test cannot pass because the message was
# broken in some other way; and each refusal asserts its own REASON, because a
# bare `raises` cannot tell two stacked belts apart. The NULL CONTROLS are the
# other half: if the genuine frame did not decode, "everything is refused"
# would read identically to "the check works".
# ===========================================================================

from company.interfaces.wall_protocol import (  # noqa: E402
    COUNTERPARTY_REGISTRY,
    DECLARED_POSTURE,
    FLEX_NETWORK_OPERATOR_SENDER,
    FLEX_SYSTEM_OPERATOR_SENDER,
    FRAME_WIRE_FIELDS,
    CounterpartyNature,
    CounterpartyRecord,
    DeploymentPosture,
    assert_registry_fit_for_posture,
    decode_frame,
    decode_framed_response,
)


def _frame(**overrides) -> dict:
    """A hand-authored frame, NOT `frame_wire_message` output -- same R15
    TAUTOLOGY rule the envelope fixtures above follow."""
    message = {
        "sender": PARTICIPANT_ID,
        "credential": PARTICIPANT_CREDENTIAL,
        "handed_over_at": "2026-06-17T09:00:00",
        "envelope": _wire_response(),
    }
    message.update(overrides)
    return message


def test_the_genuine_participant_is_accepted_NULL_CONTROL():
    """Without this, every assertion below would also pass on a port that
    refused absolutely everything."""
    sender, envelope = decode_frame(_frame())
    assert sender == PARTICIPANT_ID
    assert envelope == _wire_response()


def test_a_sender_this_build_has_never_heard_of_is_refused():
    with pytest.raises(WallProtocolError) as caught:
        decode_frame(_frame(sender="TOTALLY-LEGITIMATE-BANK"))
    assert caught.value.reason == "UNKNOWN_SENDER"


def test_a_known_participant_presenting_the_wrong_credential_is_refused():
    """The sender name is right and everything else about the message is
    valid. Only the proof is wrong, and that alone must be enough."""
    with pytest.raises(WallProtocolError) as caught:
        decode_frame(_frame(credential="bacs-bureau-01::participant-credential::v2"))
    assert caught.value.reason == "BAD_CREDENTIAL"


def test_an_unknown_sender_and_a_bad_credential_are_DIFFERENT_reasons():
    """One AUTH_FAILED would collapse "I have never heard of you" into "you are
    not who you say you are". Those need different repairs -- a registry entry
    versus a credential rotation -- so the port must keep them apart."""
    with pytest.raises(WallProtocolError) as unknown:
        decode_frame(_frame(sender="NOBODY"))
    with pytest.raises(WallProtocolError) as bad:
        decode_frame(_frame(credential="wrong"))
    assert unknown.value.reason != bad.value.reason


@pytest.mark.parametrize("dropped", sorted(FRAME_WIRE_FIELDS))
def test_a_frame_missing_any_field_is_refused_never_defaulted(dropped):
    """Absence is never agreement applies to the frame as much as the envelope.
    An unsigned frame is not a frame, and the sender is not inferred from the
    fact that only one participant is registered."""
    frame = _frame()
    del frame[dropped]
    with pytest.raises(WallProtocolError) as caught:
        decode_frame(frame)
    assert caught.value.reason == "MISSING_FIELD"


def test_an_extra_frame_field_is_refused():
    with pytest.raises(WallProtocolError) as caught:
        decode_frame(_frame(hint="trust me"))
    assert caught.value.reason == "UNKNOWN_FIELD"


@pytest.mark.parametrize("bad", [None, "", 0, [], {}, b"BACS-BUREAU-01"])
def test_FAIL_OPEN_sweep_an_empty_or_wrongly_typed_sender_is_never_a_participant(bad):
    """The inputs a permissive port waves through. An empty string is the one
    that matters most: `registry.get("")` is a miss, but only if the value was
    required to be a non-empty str before the lookup happened."""
    with pytest.raises(WallProtocolError):
        decode_frame(_frame(sender=bad))


@pytest.mark.parametrize("bad", [None, "", 0, [], {}])
def test_FAIL_OPEN_sweep_an_empty_or_wrongly_typed_credential_proves_nothing(bad):
    with pytest.raises(WallProtocolError):
        decode_frame(_frame(credential=bad))


# ---------------------------------------------------------------------------
# THE DELIVERY CLOCK (atom EP6_wall_protocol_typing, pass 49 -- Q6).
# The frame states WHEN this participant let go of the message, which is a
# different claim from the `observed_at` inside the document.
# ---------------------------------------------------------------------------


def test_the_hand_over_clock_is_read_off_the_frame_NULL_CONTROL():
    """Without this, every refusal below would also pass on a decoder that
    rejected every frame it was ever shown."""
    from company.interfaces.wall_protocol import decode_frame_hand_over

    sender, handed_over_at = decode_frame_hand_over(_frame())
    assert sender == PARTICIPANT_ID
    assert handed_over_at == dt.datetime(2026, 6, 17, 9, 0, 0)


@pytest.mark.parametrize("bad", [None, "", 0, [], {}, "yesterday", "2026-13-01T00:00"])
def test_FAIL_OPEN_sweep_a_hand_over_clock_that_is_not_a_time_is_refused(bad):
    """A delivery clock the company cannot read is not a delivery clock. The
    empty string matters most: it is falsy, so any check written as a
    truthiness test would report it as absent and any check written as
    `frame.get(...)` would sail past it."""
    from company.interfaces.wall_protocol import decode_frame_hand_over

    with pytest.raises(WallProtocolError) as caught:
        decode_frame_hand_over(_frame(handed_over_at=bad))
    assert caught.value.reason == "MALFORMED_FIELD"


def test_the_hand_over_clock_is_authenticated_BEFORE_it_is_believed():
    """An unregistered sender is refused on identity, not on its timestamp.
    The order is the property: a build that parsed the clock first would have
    spent a decode on a field an unknown party authored."""
    from company.interfaces.wall_protocol import decode_frame_hand_over

    with pytest.raises(WallProtocolError) as caught:
        decode_frame_hand_over(
            _frame(sender="TOTALLY-LEGITIMATE-BANK", handed_over_at="nonsense")
        )
    assert caught.value.reason == "UNKNOWN_SENDER", (
        "identity must be settled before any other frame field is trusted"
    )


def test_MUTATION_the_hand_over_clock_is_NOT_derived_from_the_document():
    """R15 TAUTOLOGY. `handed_over_at` must be an independent field, not a
    restatement of the envelope's `observed_at` -- if the two could never
    disagree, the delivery clock could never catch a counterparty that sat on
    a message, which is the only thing it exists for.

    Moving the frame's clock while leaving the document untouched must move
    what the decoder reports."""
    from company.interfaces.wall_protocol import decode_frame_hand_over

    prompt = _frame(handed_over_at="2026-06-17T09:00:00")
    held = _frame(handed_over_at="2026-09-01T09:00:00")
    assert prompt["envelope"] == held["envelope"], "only the frame may differ"

    _s1, prompt_at = decode_frame_hand_over(prompt)
    _s2, held_at = decode_frame_hand_over(held)
    assert prompt_at != held_at, (
        "the delivery clock is derived from the document it is meant to be "
        "able to contradict -- it can never catch a held message"
    )


def test_a_frame_that_is_not_a_mapping_at_all_is_refused():
    for junk in (None, "", [], 7, "{}"):
        with pytest.raises(WallProtocolError) as caught:
            decode_frame(junk)
        assert caught.value.reason == "NOT_A_MESSAGE"


def test_the_registry_holds_a_fingerprint_and_never_the_credential():
    """R15 TAUTOLOGY, checked rather than asserted in a docstring. If the
    company's registry held the credential itself, the check would be the two
    sides comparing one value that lives in one place."""
    import hashlib
    import inspect

    import company.interfaces.wall_protocol as wp

    source = inspect.getsource(wp)
    assert PARTICIPANT_CREDENTIAL not in source
    record = COUNTERPARTY_REGISTRY[PARTICIPANT_ID]
    assert record.credential_sha256 == hashlib.sha256(
        PARTICIPANT_CREDENTIAL.encode("utf-8")
    ).hexdigest()


def test_MUTATION_a_rotated_credential_the_company_was_not_told_about_BREAKS_the_seam():
    """THE MUTATION. Rotate the counterparty's credential without updating the
    company's registry and the live crossing must stop working. A version of
    this control that kept working through the rotation would not be checking
    anything -- it is the whole difference between an identity check and a
    field that happens to be present."""
    consumer = PaymentObservationConsumer()
    genuine = _framed_json(_OK_RESPONSE)
    rotated = dict(genuine, credential=PARTICIPANT_CREDENTIAL + "-rotated")

    with pytest.raises(WallProtocolError) as caught:
        consumer.observe_wire(rotated)
    assert caught.value.reason == "BAD_CREDENTIAL"
    # NULL CONTROL: the un-rotated message on the same consumer still lands, so
    # the refusal above is about the credential and not about the consumer.
    assert consumer.observe_wire(genuine) is True


def test_MUTATION_the_unframed_envelope_that_used_to_be_accepted_is_now_REFUSED():
    """The defect this pass closed, run as its own mutant. Before pass 39 the
    company's route to a payment observation took a bare envelope from anybody;
    that exact message is what an unauthenticated sender emits, and it must no
    longer be readable."""
    consumer = PaymentObservationConsumer()
    unframed = _through_real_json(_OK_RESPONSE)

    with pytest.raises(WallProtocolError) as caught:
        consumer.observe_wire(unframed)
    assert caught.value.reason in {"MISSING_FIELD", "UNKNOWN_FIELD"}
    assert consumer.observe_wire(_framed_json(_OK_RESPONSE)) is True


def test_a_refused_sender_never_reaches_the_belief_code():
    """The check is BELOW the port, which means the refusal has to happen
    before anything is believed -- not after, with a compensating rollback."""
    consumer = PaymentObservationConsumer()
    impostor = dict(_framed_json(_OK_RESPONSE), sender="IMPOSTOR-BANK")

    with pytest.raises(WallProtocolError):
        consumer.observe_wire(impostor)
    refused = consumer.snapshot(_ADVICE.account_id, as_of=_VALUE_DATE)
    assert refused.allocation.allocations == []
    assert refused.allocation.unallocated_credit_gbp == 0.0
    # ...and the correlation id was not consumed, so the genuine delivery lands
    # and DOES move the belief -- which is what makes the two lines above a
    # measurement of the refusal rather than of an inert consumer.
    assert consumer.observe_wire(_framed_json(_OK_RESPONSE)) is True
    assert consumer.snapshot(_ADVICE.account_id, as_of=_VALUE_DATE).allocation.unallocated_credit_gbp > 0.0


# ---------------------------------------------------------------------------
# Q10's half: the version a COUNTERPARTY is on, which is not the version this
# BUILD can read. Proven on a two-participant fixture registry, because the
# real one has one row -- and a table whose only demonstration is its single
# live entry has not been shown to have a per-counterparty dimension at all.
# ---------------------------------------------------------------------------

_STAGGERED_REGISTRY = {
    "EARLY-ADOPTER": CounterpartyRecord(
        credential_sha256=COUNTERPARTY_REGISTRY[PARTICIPANT_ID].credential_sha256,
        speaks_schema_versions=frozenset({1, 2}),
        nature=CounterpartyNature.STAND_IN,
    ),
    "NOT-CUT-OVER-YET": CounterpartyRecord(
        credential_sha256=COUNTERPARTY_REGISTRY[PARTICIPANT_ID].credential_sha256,
        speaks_schema_versions=frozenset({2}),
        nature=CounterpartyNature.STAND_IN,
    ),
}


def test_two_counterparties_on_different_releases_are_read_differently():
    """A DTC/SEC/BSC release does not land on every participant on one day. The
    SAME bytes must be acceptable from the participant that has cut over and
    refused from the one that has not -- which is impossible to express with a
    single global constant, and is the shape of Q10's objection."""
    frame = _frame(sender="EARLY-ADOPTER")
    _sender, response = decode_framed_response(
        frame, decode_payload=_dictish, registry=_STAGGERED_REGISTRY
    )
    assert response.schema_version == 1

    with pytest.raises(WallProtocolError) as caught:
        decode_framed_response(
            _frame(sender="NOT-CUT-OVER-YET"),
            decode_payload=_dictish,
            registry=_STAGGERED_REGISTRY,
        )
    assert caught.value.reason == "VERSION_NOT_SPOKEN"


def test_VERSION_NOT_SPOKEN_is_distinct_from_UNSUPPORTED_VERSION():
    """"This build cannot read that dialect" and "this build can read it, and
    this participant is not on it" are different facts with different repairs.
    Collapsing them would send someone to change `SUPPORTED_SCHEMA_VERSIONS`
    when the answer was a release schedule."""
    with pytest.raises(WallProtocolError) as not_spoken:
        decode_framed_response(
            _frame(sender="NOT-CUT-OVER-YET"),
            decode_payload=_dictish,
            registry=_STAGGERED_REGISTRY,
        )
    with pytest.raises(WallProtocolError) as unsupported:
        decode_framed_response(
            _frame(sender="EARLY-ADOPTER", envelope=_wire_response(schema_version=99)),
            decode_payload=_dictish,
            registry=_STAGGERED_REGISTRY,
        )
    assert not_spoken.value.reason == "VERSION_NOT_SPOKEN"
    assert unsupported.value.reason == "UNSUPPORTED_VERSION"


def test_an_EMPTY_registry_refuses_everything_rather_than_accepting_it():
    """The injectable registry must have no value that means "skip the check".
    Empty is the tempting fail-open: a lookup table with nothing in it is
    exactly what a half-initialised process holds."""
    with pytest.raises(WallProtocolError) as caught:
        decode_frame(_frame(), registry={})
    assert caught.value.reason == "UNKNOWN_SENDER"


def test_the_verified_sender_is_returned_and_not_merely_checked():
    """A port that authenticates and then throws the answer away leaves the
    consumer unable to tell two counterparties apart later -- and this is the
    only point in the path where the fact exists."""
    sender, response = decode_framed_response(_frame(), decode_payload=_dictish)
    assert sender == PARTICIPANT_ID
    assert response.correlation_id == "corr-1"


# ---------------------------------------------------------------------------
# THE RATCHET: which company-side crossings check who is speaking, and which do
# not.
#
# COUNTED PER CALL SITE, NOT PER FILE (EP6 pass 61), and the reason is a defect
# this ratchet had while exactly one module was framed. It classified each FILE,
# `if framed ... elif bare ...` -- so the first module to frame ONE of its two
# response legs would have moved wholesale into the framed set and its remaining
# bare leg would have stopped being named anywhere. `flex_participation.py` is
# exactly that module today: its enrolment leg is framed and its observable feed
# leg is not, and a per-file ratchet would have recorded that as "framed" and
# gone quiet. A measurement that cannot express the state the system is actually
# in reports the state it can express.
#
# READ WITH `ast`, NOT AS SUBSTRINGS, for the same class of reason: the previous
# scan counted the phrase wherever it appeared, so a docstring naming
# `decode_response(` made a module look like a crossing and a comment could
# silently clear one.
# ---------------------------------------------------------------------------

#: path -> how many AUTHENTICATED response decodes it makes.
_FRAMED_CROSSING_SITES = {
    "company/billing/payment_observation_consumer.py": 2,
    # The enrolment leg (pass 61) and `observe_response_wire` -- the
    # dispatch-instruction and settlement feeds (pass 62). Both legs of this
    # module now authenticate, so it has left the bare table below.
    "company/market/flex_participation.py": 2,
    # The conversation seam's inbound leg (pass 67) -- the last bare one, moved
    # here in the commit that framed it. `simulation/conversation_response.py`
    # now hands its replies over inside a frame naming CONTACT-PLATFORM-01.
    "company/comms/susceptibility_estimator.py": 1,
}

#: path -> how many response decodes it makes with NO participant check. Named
#: rather than left to be inferred, so adding one is a decision somebody makes
#: on purpose instead of a silence.
#:
#: EMPTY SINCE PASS 67, and an empty table is a claim rather than an absence:
#: "no company module decodes a wall response without authenticating its
#: sender". A new bare leg reds the assertion below on the commit that adds it.
#: The table has NOT stopped being able to fail -- `_response_decode_sites` is
#: proved able to report a bare site by the mutation below, which builds one.
_BARE_CROSSING_SITES: dict = {}


def _response_decode_sites(root=None) -> tuple[dict, dict]:
    """(framed, bare) call-site counts under `<root>/company`, read off the tree.

    `root` IS A PARAMETER so the mutation test below can point this at a tree it
    built. It defaults to the repository, which is what every real assertion
    uses; nothing about the scan changes with it.
    """
    import ast
    import pathlib

    if root is None:
        root = pathlib.Path(__file__).resolve().parents[3]
    root = pathlib.Path(root)
    framed, bare = {}, {}
    scanned = 0
    for path in sorted((root / "company").rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        if rel == "company/interfaces/wall_protocol.py":
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        scanned += 1
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = (
                func.id
                if isinstance(func, ast.Name)
                else func.attr if isinstance(func, ast.Attribute) else None
            )
            if name == "decode_framed_response":
                framed[rel] = framed.get(rel, 0) + 1
            elif name == "decode_response":
                bare[rel] = bare.get(rel, 0) + 1
    # An empty scan reports a clean wall, which is the FAIL-SILENT pattern: a
    # package rename would make every crossing vanish and this test go green.
    assert scanned > 0, "scanned no files under company/ -- a failed check, not a pass"
    return framed, bare


def test_the_framed_and_bare_crossing_SITES_are_exactly_as_declared():
    """A count that moves is a decision that has to be taken. If a new company
    module starts decoding wall responses without a participant check -- or an
    existing one adds a second bare leg beside a framed one -- this reds, which
    is the only thing standing between a declared count and a wall that quietly
    stops authenticating as it grows."""
    framed, bare = _response_decode_sites()

    assert framed == _FRAMED_CROSSING_SITES
    assert bare == _BARE_CROSSING_SITES


def test_MUTATION_a_file_with_ONE_framed_and_ONE_bare_leg_is_not_recorded_as_framed(
    tmp_path,
):
    """The defect the per-file ratchet had, pinned so it cannot come back.

    ASKED OF A TREE THIS TEST BUILDS, not of the repository, and that changed at
    EP6 pass 62 for a reason worth stating. Pass 61 wrote this against
    `flex_participation.py`, which was then genuinely mixed -- a framed
    enrolment leg and a bare feed leg. Pass 62 framed the feed, so no file in
    this repository is mixed any more, and the version of this test that
    asserted `overlap == {that file}` would have had to be deleted the moment
    the wall got better. A control whose subject was repaired must not be a
    control that dies: what it is really about is whether the SCANNER can
    express a mixed file, and that question survives having no mixed file left.

    So the mutation is constructed. A module with one `decode_framed_response`
    call and one `decode_response` call is written into a scratch tree, and the
    scan must name it on BOTH sides -- which the old per-file `if/elif` could
    not do for any input at all.
    """
    module = tmp_path / "company" / "market"
    module.mkdir(parents=True)
    (module / "mixed.py").write_text(
        "def a(w):\n"
        "    return decode_framed_response(w, decode_payload=None)\n"
        "def b(w):\n"
        "    return decode_response(w, decode_payload=None)\n",
        encoding="utf-8",
    )
    framed, bare = _response_decode_sites(root=tmp_path)
    overlap = set(framed) & set(bare)

    assert overlap == {"company/market/mixed.py"}
    assert framed["company/market/mixed.py"] == 1
    assert bare["company/market/mixed.py"] == 1

    # NULL CONTROL: the repository itself has no mixed file today, so a green
    # above is the scanner working and not the tree happening to be mixed.
    real_framed, real_bare = _response_decode_sites()
    assert not (set(real_framed) & set(real_bare))


# ---------------------------------------------------------------------------
# Q14: "What stops a stand-in configuration reaching production?"  The review's
# answer_needed is "Environment-level segregation and a startup assertion, not a
# config flag and good intentions", so all three legs are tested here:
#   * the ASSERTION refuses, and refuses fail-CLOSED on anything unrecognised;
#   * the DECLARATION cannot be forged, because it is checked against which
#     credentials actually exist under `simulation/`;
#   * the SEGREGATION leg is the epistemic wall and is not re-proven here --
#     `tests/architecture/test_epistemic_wall_ratchet.py` owns it. Named so the
#     absence is a decision rather than a gap.
# ---------------------------------------------------------------------------


def _real(**overrides) -> CounterpartyRecord:
    """A record for a participant NOT impersonated in this repo."""
    fields = {
        "credential_sha256": "0" * 64,
        "speaks_schema_versions": frozenset({1}),
        "nature": CounterpartyNature.REAL,
    }
    fields.update(overrides)
    return CounterpartyRecord(**fields)


def test_this_checkout_declares_itself_a_simulation():
    """The null control for every refusal below. If this ever flips, the live
    consumer stops constructing until the stand-in row is removed -- which is
    the mechanism, not an accident."""
    assert DECLARED_POSTURE is DeploymentPosture.SIMULATION
    assert_registry_fit_for_posture(DECLARED_POSTURE)


def test_MUTATION_a_production_posture_REFUSES_the_shipped_registry():
    """The defect this control exists to catch: a build that still accepts a
    stand-in counterparty being told it is production. Nothing about the
    registry changes -- only the claim about where it is running."""
    with pytest.raises(WallProtocolError) as exc:
        assert_registry_fit_for_posture(DeploymentPosture.PRODUCTION)
    assert exc.value.reason == "STAND_IN_IN_PRODUCTION"
    # It names WHICH participant: "one of your counterparties is fake" without
    # saying which costs an outage to act on.
    assert PARTICIPANT_ID in str(exc.value)


def test_MUTATION_the_live_consumer_REFUSES_TO_CONSTRUCT_under_a_production_posture():
    """The assertion is only worth anything if it is on the path something
    actually starts. `PaymentObservationConsumer` is the startup of the only
    framed crossing the company has, so the refusal must happen there and not
    merely in a helper nobody calls."""
    with pytest.raises(WallProtocolError) as exc:
        PaymentObservationConsumer(posture=DeploymentPosture.PRODUCTION)
    assert exc.value.reason == "STAND_IN_IN_PRODUCTION"
    # NULL CONTROL, on the same line: the default posture constructs, so the
    # test above is measuring the posture and not a broken constructor.
    assert PaymentObservationConsumer() is not None


def test_a_production_build_with_only_REAL_counterparties_starts():
    """The other direction, which is what makes this a check rather than a
    blanket refusal of the word "production": the assertion is about the
    REGISTRY's contents, not about the posture value."""
    assert_registry_fit_for_posture(
        DeploymentPosture.PRODUCTION, registry={"REAL-BANK": _real()}
    )


@pytest.mark.parametrize(
    "posture",
    [
        None,
        "",
        "simulation",  # the bare string: a str-Enum would compare EQUAL to this
        "SIMULATION",
        "simulaton",  # a typo nobody would notice in a config file
        "prod",
        0,
        1,
        [],
        {},
        object(),
        DeploymentPosture,  # the class, not a member
    ],
)
def test_an_UNRECOGNISED_posture_is_read_as_production_and_never_as_simulation(posture):
    """R15 FAIL-OPEN, in the exact place it would hurt. "I could not tell where
    I am" must never be a licence to trust an impersonator, so every value this
    build does not recognise takes the STRICTEST reading. Note `"simulation"`
    in the list: `DeploymentPosture` is a str-Enum, so an equality check would
    have accepted the bare string an unvalidated config read produces."""
    with pytest.raises(WallProtocolError) as exc:
        assert_registry_fit_for_posture(posture)
    assert exc.value.reason == "STAND_IN_IN_PRODUCTION"


@pytest.mark.parametrize("nature", [None, "", "real", "REAL", 0, [], object()])
def test_a_record_that_cannot_say_what_it_is_is_NOT_trusted_in_production(nature):
    """Same fail-closed direction one level down. A row whose `nature` is not a
    `CounterpartyNature` is a row nobody decided about, and absence is never
    agreement in this module. `"real"` is in the list for the str-Enum reason
    above -- the string that compares equal is still not the decision."""
    forged = dataclasses.replace(_real(), nature=nature)
    with pytest.raises(WallProtocolError) as exc:
        assert_registry_fit_for_posture(
            DeploymentPosture.PRODUCTION, registry={"UNDECIDED": forged}
        )
    assert exc.value.reason == "STAND_IN_IN_PRODUCTION"


def test_an_EMPTY_registry_is_not_the_open_end_of_this_check():
    """There is no value of `registry` meaning "skip". Empty passes the posture
    assertion because it has no stand-in to refuse -- and it also accepts
    nobody at all (`test_an_EMPTY_registry_refuses_everything_rather_than_
    accepting_it`), so the safe end and the vacuous end are the same end."""
    assert_registry_fit_for_posture(DeploymentPosture.PRODUCTION, registry={})
    with pytest.raises(WallProtocolError) as exc:
        decode_frame(_frame(), registry={})
    assert exc.value.reason == "UNKNOWN_SENDER"


# --- the declaration cannot be forged --------------------------------------


#: Every world-side tree a counterparty can be impersonated FROM. BOTH are
#: scanned (EP6 pass 61): the payment stand-in lives in `simulation/` and the
#: flex venue operators live in `sim/`, and a scan that knew only the first
#: would have reported the flex rows as un-impersonated -- so relabelling one
#: REAL would have slipped past the cross-check below while the credential it
#: accepts was still a literal in this repository. Named as data rather than
#: inlined, so adding a third world package is one edit in one place.
_WORLD_TREES = ("simulation", "sim")


def _stand_in_credential_fingerprints() -> set[str]:
    """sha256 of every credential literal that actually exists under the
    world-side trees, read off the tree.

    This is the STRUCTURAL fact `nature` is checked against. It is derived from
    a different source than the thing it checks -- the company declares, the
    world trees are measured -- so this is not the R15 TAUTOLOGY pattern.
    """
    import ast
    import pathlib
    from hashlib import sha256

    root = pathlib.Path(__file__).resolve().parents[3]
    found: set[str] = set()
    for tree_name in _WORLD_TREES:
        scanned = 0
        for path in sorted((root / tree_name).rglob("*.py")):
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except SyntaxError:
                continue
            scanned += 1
            for node in ast.walk(tree):
                if not isinstance(node, ast.Assign):
                    continue
                if not isinstance(node.value, ast.Constant) or not isinstance(
                    node.value.value, str
                ):
                    continue
                for target in node.targets:
                    if isinstance(target, ast.Name) and "CREDENTIAL" in target.id.upper():
                        found.add(sha256(node.value.value.encode("utf-8")).hexdigest())
        # An empty scan reports a clean tree, which is the FAIL-SILENT pattern:
        # a rename of a world package would make every row look un-impersonated.
        # Asserted PER TREE, because a total over both would stay non-zero while
        # one of them had silently stopped being scanned at all.
        assert scanned > 0, f"scanned no files under {tree_name}/ -- a failed check, not a pass"
    assert found, "found no credential literals under the world trees -- the scan is broken"
    return found


def _misdeclared(registry) -> set[str]:
    """Participants a module in THIS repository can speak for, which the
    company nonetheless holds as REAL."""
    impersonated = _stand_in_credential_fingerprints()
    return {
        sender
        for sender, record in registry.items()
        if record.credential_sha256 in impersonated
        and record.nature is CounterpartyNature.REAL
    }


def test_the_declared_nature_of_every_row_matches_the_tree():
    """What stops the startup assertion being a config flag: relabelling a row
    to slip past it fails HERE instead of at the seam.

    ASSERTED OVER EVERY ROW, not just the payment one (EP6 pass 61). While the
    registry had a single entry, naming it was the same as quantifying over it;
    the moment the flex operators were added, a check of one row would have left
    two rows carrying a label nothing measured -- and a control that covers the
    row it was written for and not the ones added after it is how a registry
    quietly stops being checked."""
    assert _misdeclared(COUNTERPARTY_REGISTRY) == set()

    impersonated = _stand_in_credential_fingerprints()
    declared_stand_in = {
        sender
        for sender, record in COUNTERPARTY_REGISTRY.items()
        if record.nature is CounterpartyNature.STAND_IN
    }
    # Every shipped row is a stand-in today, and each one's credential is a
    # literal a module in this repository holds -- so the label is a measured
    # fact for all of them and not an assertion about one.
    assert declared_stand_in == set(COUNTERPARTY_REGISTRY)
    for sender in declared_stand_in:
        assert COUNTERPARTY_REGISTRY[sender].credential_sha256 in impersonated, (
            f"{sender!r} is declared STAND_IN and no module under "
            f"{'/, '.join(_WORLD_TREES)}/ holds the credential it accepts"
        )
    assert PARTICIPANT_ID in declared_stand_in


def test_MUTATION_a_scan_of_ONE_world_tree_cannot_see_the_flex_stand_ins(monkeypatch):
    """The widening is load-bearing, proved by narrowing it back.

    With only `simulation/` scanned -- the shape this check shipped in until the
    flex seam was framed -- the two flex operator rows accept credentials no
    measured module holds. Relabelling either REAL would then be invisible here
    AND silent at the startup assertion, which is the exact forgery the pair of
    controls exists to make impossible.

    NULL CONTROL: the payment row is still found under the narrowed scan, so
    this is the missing tree and not a broken scanner."""
    monkeypatch.setattr(
        "tests.company.interfaces.test_wall_protocol._WORLD_TREES", ("simulation",)
    )
    narrowed = _stand_in_credential_fingerprints()

    assert COUNTERPARTY_REGISTRY[PARTICIPANT_ID].credential_sha256 in narrowed
    unseen = {
        sender
        for sender, record in COUNTERPARTY_REGISTRY.items()
        if record.credential_sha256 not in narrowed
    }
    assert unseen == {FLEX_SYSTEM_OPERATOR_SENDER, FLEX_NETWORK_OPERATOR_SENDER}

    # And the forgery the narrowed scan would have missed: flipped to REAL, it
    # passes the startup assertion and `_misdeclared` -- computed against the
    # narrowed fingerprints -- does not flag it either.
    forged = {
        FLEX_SYSTEM_OPERATOR_SENDER: dataclasses.replace(
            COUNTERPARTY_REGISTRY[FLEX_SYSTEM_OPERATOR_SENDER],
            nature=CounterpartyNature.REAL,
        )
    }
    assert_registry_fit_for_posture(DeploymentPosture.PRODUCTION, registry=forged)
    assert _misdeclared(forged) == set()

    # Restored to both trees, the same forgery IS caught.
    monkeypatch.undo()
    assert _misdeclared(forged) == {FLEX_SYSTEM_OPERATOR_SENDER}


def test_MUTATION_a_stand_in_relabelled_REAL_is_CAUGHT_by_the_cross_check():
    """The forgery the assertion alone cannot see. Flip the one shipped row to
    REAL -- the posture assertion is now silent under production, and this is
    what notices, because the credential is still one this repo holds."""
    forged = {
        PARTICIPANT_ID: dataclasses.replace(
            COUNTERPARTY_REGISTRY[PARTICIPANT_ID], nature=CounterpartyNature.REAL
        )
    }
    # The startup assertion has genuinely been defeated -- stated, not implied.
    assert_registry_fit_for_posture(DeploymentPosture.PRODUCTION, registry=forged)
    # And the cross-check catches it.
    assert _misdeclared(forged) == {PARTICIPANT_ID}
    # NULL CONTROL: a participant this repo cannot speak for is not flagged by
    # the same function, so it is measuring the credential and not the label.
    assert _misdeclared({"REAL-BANK": _real()}) == set()


# ===========================================================================
# Q10's REMAINING HALF (EP6 pass 47): THE FIELD SETS ARE KEYED BY VERSION.
#
# Before this pass the module held one flat key set per message kind, applied
# to every version alike. Q10's outstanding item named the consequence exactly:
# "this build understands exactly ONE wire dialect ... the table can currently
# only express WHICH participants are on v1, never run a genuine v1/v2 pair. A
# release weekend cannot be rehearsed until the field sets are keyed by
# version."
#
# What makes the keying non-vacuous is that v1 and v2 have genuinely different
# MESSAGE VOCABULARIES: v2 is the release that added `WallNotification` (pass
# 43) and `WallInterim` (pass 44), and v1 can say neither. The request and
# response key sets are identical across the two, which is a fact about this
# build's release history rather than a gap -- asserted below rather than left
# for a reader to discover, because a version table whose versions are the same
# in every respect WOULD be theatre and should be called that.
# ===========================================================================

from company.interfaces.wall_protocol import (  # noqa: E402
    INTERIM_WIRE_FIELDS,
    INTERIM_WIRE_FIELDS_V3,
    NOTIFICATION_WIRE_FIELDS,
    WIRE_VOCABULARY_BY_VERSION,
    decode_framed_interim,
    decode_framed_notification,
    decode_interim,
    decode_notification,
    encode_interim,
    encode_notification,
)
from interface.contracts.wall_envelope import WallInterim, WallNotification  # noqa: E402

_INTERIM_OBSERVED = dt.datetime(2024, 3, 11, 6, 30)


def _wire_interim(**overrides) -> dict:
    """A hand-authored interim on the wire -- NOT `encode_interim` output, so
    the decoder is never checked against its own arithmetic (R15 TAUTOLOGY)."""
    message = {
        "correlation_id": "INV-9001",
        "leg": 2,
        "interim_type": "bacs.input_report",
        "schema_version": 2,
        "observed_at": "2024-03-11T06:30:00",
        "payload": {"accepted": 41},
    }
    message.update(overrides)
    return message


def _wire_notification(**overrides) -> dict:
    message = {
        "notification_id": "ADDACS-77",
        "notification_type": "addacs.advice",
        "schema_version": 2,
        "sender": PARTICIPANT_ID,
        "sequence": 7,
        "observed_at": "2024-03-11T06:30:00",
        "valid_time": "2024-03-11",
        "payload": {"reason_code": "0"},
    }
    message.update(overrides)
    return message


# ---------------------------------------------------------------------------
# the table is independently checked against the contracts it claims to encode
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "declared, contract",
    [
        (INTERIM_WIRE_FIELDS_V3, WallInterim),
        (NOTIFICATION_WIRE_FIELDS, WallNotification),
    ],
)
def test_each_new_wire_field_set_matches_its_contract_dataclass(declared, contract):
    """R15 INDEPENDENCE: the key set is stated in the protocol module and
    checked here against `dataclasses.fields` of the envelope -- a different
    source. A field added to the contract and forgotten on the wire reds this
    instead of silently never crossing.

    THE SUBJECT IS THE LATEST DIALECT (EP6 pass 60), which is the repair this
    test needed the moment a release changed a field set rather than adding a
    message kind. `INTERIM_WIRE_FIELDS` is v2's set and is now deliberately
    NARROWER than the contract -- v2 cannot say `branch` -- so asserting it
    against the dataclass would demand that a shipped release grow a field
    retrospectively, which is the big-bang cutover this whole table exists to
    avoid. The claim that still has to hold is that SOME dialect can carry every
    field the contract defines, or a field would exist that nothing could ever
    send; the older dialects are checked for containment below instead."""
    assert declared == {f.name for f in dataclasses.fields(contract)}


def test_an_OLDER_dialect_is_a_SUBSET_of_the_contract_and_never_a_stranger_to_it():
    """The other half of the check above, and the one that keeps a superseded
    key set honest. A release may carry FEWER fields than the current contract
    (that is what being older means) but never a field the contract has never
    had -- a key like that could be encoded by nobody and decoded into nothing,
    and would sit in the table looking like a supported dialect.

    NULL CONTROL, so this cannot pass by the sets being equal: v2's interim is
    asserted to be strictly smaller, which is the fact that makes the
    containment test say anything at all."""
    contract_fields = {f.name for f in dataclasses.fields(WallInterim)}
    assert INTERIM_WIRE_FIELDS < contract_fields
    assert INTERIM_WIRE_FIELDS_V3 - INTERIM_WIRE_FIELDS == {"branch"}


def test_the_supported_versions_are_DERIVED_from_the_vocabulary_never_restated():
    """Two independent statements of "which versions exist" could drift apart
    silently, and the drift would be invisible: a version in the constant but
    not the table would KeyError deep in a decode, and one in the table but not
    the constant would be unreachable. So there is one source."""
    assert SUPPORTED_SCHEMA_VERSIONS == frozenset(WIRE_VOCABULARY_BY_VERSION)
    assert all(v for v in WIRE_VOCABULARY_BY_VERSION.values())


def test_the_releases_actually_DIFFER_IN_TWO_WAYS_or_this_whole_table_is_theatre():
    """The honest self-check. Keying field sets by version buys nothing if every
    version maps to the same thing, so the differences are stated as assertions.

    THERE ARE NOW TWO KINDS OF RELEASE IN THIS TABLE, which is what pass 60
    changed and is the stronger version of this test rather than a relaxation of
    it. Until then every difference was a new MESSAGE KIND (v1 -> v2 added the
    interim and the notification), and this test's own docstring said so and
    said why it was not more: "no release here has changed a field on an
    existing message, and inventing one to make the table look busier would be
    fabrication." A real one arrived. v2 -> v3 changes a FIELD SET on a message
    both releases speak -- the interim gains `branch` -- which is the case the
    module's design comment has described since pass 47 and never exercised.

    The invariant that survives both is the one worth pinning: request and
    response have never changed across ANY release here, so a participant that
    only ever transacts those two is unaffected by every cutover this build has
    had. That is asserted rather than narrated, because it is the property that
    makes "no big-bang" true in practice."""
    v1, v2, v3 = (WIRE_VOCABULARY_BY_VERSION[n] for n in (1, 2, 3))

    # a release that adds MESSAGE KINDS
    assert set(v2) - set(v1) == {"interim", "notification"}
    assert set(v1) - set(v2) == set()
    for shared in set(v1) & set(v2):
        assert v1[shared] == v2[shared]

    # a release that changes a FIELD SET on a kind both already spoke
    assert set(v3) == set(v2)
    assert v3["interim"] != v2["interim"]
    assert v3["interim"] - v2["interim"] == {"branch"}

    # and the one thing no release has ever touched
    for untouched in ("request", "response"):
        assert v1[untouched] == v2[untouched] == v3[untouched]


# ---------------------------------------------------------------------------
# the release weekend, rehearsed
# ---------------------------------------------------------------------------

_RELEASE_WEEKEND_REGISTRY = {
    "CUT-OVER": CounterpartyRecord(
        credential_sha256=COUNTERPARTY_REGISTRY[PARTICIPANT_ID].credential_sha256,
        speaks_schema_versions=frozenset({1, 2}),
        nature=CounterpartyNature.STAND_IN,
    ),
    "STILL-ON-V1": CounterpartyRecord(
        credential_sha256=COUNTERPARTY_REGISTRY[PARTICIPANT_ID].credential_sha256,
        speaks_schema_versions=frozenset({1}),
        nature=CounterpartyNature.STAND_IN,
    ),
}


def test_ONE_BUILD_SERVES_BOTH_RELEASES_AT_ONCE_which_is_the_whole_of_Q10():
    """The rehearsal. One build, one registry, two participants on different
    releases, and the difference is OPERATIONAL rather than cosmetic: the
    cut-over participant can report that an exchange is still in progress, and
    the one still on v1 has no way to say it. Both are served; neither is
    upgraded by force; no big-bang cutover."""
    sender, interim = decode_framed_interim(
        _frame(sender="CUT-OVER", envelope=_wire_interim()),
        decode_payload=_dictish,
        registry=_RELEASE_WEEKEND_REGISTRY,
    )
    assert (sender, interim.leg, interim.schema_version) == ("CUT-OVER", 2, 2)

    # The same build, same moment, still transacts request/response with the
    # participant that has not moved -- which is what "no big-bang" means.
    _v1_sender, response = decode_framed_response(
        _frame(sender="STILL-ON-V1", envelope=_wire_response(schema_version=1)),
        decode_payload=_dictish,
        registry=_RELEASE_WEEKEND_REGISTRY,
    )
    assert response.schema_version == 1


def test_a_v1_counterparty_CANNOT_send_an_interim_because_its_release_has_none():
    """The release-weekend refusal, and the reason it is not VERSION_NOT_SPOKEN:
    this is about the DIALECT (v1 defines no such message), not about who is
    speaking it. A build that read it as a participant problem would send
    someone to edit a registry row when the answer is that v1 cannot express
    the concept at all."""
    with pytest.raises(WallProtocolError) as caught:
        decode_interim(_wire_interim(schema_version=1), decode_payload=_dictish)
    assert caught.value.reason == "MESSAGE_TYPE_NOT_IN_VERSION"

    with pytest.raises(WallProtocolError) as notif:
        decode_notification(
            _wire_notification(schema_version=1), decode_payload=_dictish
        )
    assert notif.value.reason == "MESSAGE_TYPE_NOT_IN_VERSION"


def test_TWO_STACKED_VERSION_REFUSALS_are_told_apart_by_their_reason_codes():
    """A framed interim can fail two independent ways and a bare `raises` could
    not tell them apart. The DIALECT refusal fires on a v1-stamped interim from
    anyone; the PARTICIPANT refusal fires on a well-formed v2 interim from a
    sender the registry has on v1 only. Different repairs -- wait for the
    release, versus update the row -- so both codes are asserted."""
    with pytest.raises(WallProtocolError) as dialect:
        decode_framed_interim(
            _frame(sender="CUT-OVER", envelope=_wire_interim(schema_version=1)),
            decode_payload=_dictish,
            registry=_RELEASE_WEEKEND_REGISTRY,
        )
    with pytest.raises(WallProtocolError) as participant:
        decode_framed_interim(
            _frame(sender="STILL-ON-V1", envelope=_wire_interim()),
            decode_payload=_dictish,
            registry=_RELEASE_WEEKEND_REGISTRY,
        )
    assert dialect.value.reason == "MESSAGE_TYPE_NOT_IN_VERSION"
    assert participant.value.reason == "VERSION_NOT_SPOKEN"


def test_MUTATION_a_VERSION_BLIND_table_accepts_the_interim_v1_cannot_have_sent(
    monkeypatch,
):
    """R15: the control fires on its own named defect. The defect IS the state
    this module shipped in until this pass -- one key set per message kind,
    applied to every version alike. Reinstate it by giving v1 v2's vocabulary
    and the refusal above evaporates: a v1 participant's interim decodes
    happily, which is precisely the "understands exactly ONE dialect" reading
    Q10 objected to."""
    import company.interfaces.wall_protocol as wp

    version_blind = {v: wp._V2_VOCABULARY for v in (1, 2)}
    monkeypatch.setattr(wp, "WIRE_VOCABULARY_BY_VERSION", version_blind)

    decoded = wp.decode_interim(_wire_interim(schema_version=1), decode_payload=_dictish)
    assert decoded.schema_version == 1  # accepted -- the defect, reproduced


def test_NULL_CONTROL_the_refusal_is_not_simply_always_red(monkeypatch):
    """The mutation above moves the LAW (what v1 may say). This moves the
    SAMPLE and leaves the law alone: the same interim bytes, stamped with the
    version whose vocabulary does define an interim, decode cleanly. Without
    this, a check that raised on every interim would pass the mutation test and
    still be worthless."""
    decoded = decode_interim(_wire_interim(), decode_payload=_dictish)
    assert (decoded.leg, decoded.interim_type) == (2, "bacs.input_report")


# ---------------------------------------------------------------------------
# the ordering change, which is what makes the table load-bearing
# ---------------------------------------------------------------------------


def test_the_VERSION_is_read_before_the_field_set_it_selects():
    """The deliberate precedence change of pass 47. A message that is both on an
    unknown version and carrying an unknown field now reports the VERSION, not
    the field -- because the field may well be legal in whatever release it came
    from, and this build cannot know. Blaming the field would be an overclaim,
    and would send a reader to the wrong repair."""
    with pytest.raises(WallProtocolError) as caught:
        decode_request(
            _wire_request(schema_version=99, unexpected="x"), decode_payload=_dictish
        )
    assert caught.value.reason == "UNSUPPORTED_VERSION"


def test_an_absent_schema_version_is_still_MISSING_FIELD_and_not_a_crash():
    """The key-set pass can no longer run without a version, so the absence is
    caught explicitly. It must stay MISSING_FIELD: "you did not say what you
    speak" is the original absence-is-never-agreement refusal and callers key
    on it."""
    message = _wire_request()
    del message["schema_version"]
    with pytest.raises(WallProtocolError) as caught:
        decode_request(message, decode_payload=_dictish)
    assert caught.value.reason == "MISSING_FIELD"
    assert "schema_version" in str(caught.value)


def test_MESSAGE_TYPE_NOT_IN_VERSION_is_distinct_from_UNSUPPORTED_VERSION():
    """"That release has no such message" and "I cannot read that release at
    all" are different facts. Collapsing them would hide which of two very
    different repairs is needed."""
    with pytest.raises(WallProtocolError) as known_release:
        decode_interim(_wire_interim(schema_version=1), decode_payload=_dictish)
    with pytest.raises(WallProtocolError) as unknown_release:
        decode_interim(_wire_interim(schema_version=99), decode_payload=_dictish)
    assert known_release.value.reason == "MESSAGE_TYPE_NOT_IN_VERSION"
    assert unknown_release.value.reason == "UNSUPPORTED_VERSION"


# ---------------------------------------------------------------------------
# both directions read the one table
# ---------------------------------------------------------------------------


def test_the_ENCODER_cannot_emit_bytes_this_builds_own_decoder_would_refuse():
    """The fail-open shape this avoids: an encoder that happily stamps an
    interim v1 puts bytes on a wire that are rejected at the far end, where the
    reason is hardest to recover. Both directions consult the same vocabulary,
    so they cannot drift apart."""
    interim = WallInterim(
        correlation_id="INV-9001",
        leg=2,
        interim_type="bacs.input_report",
        schema_version=1,
        observed_at=_INTERIM_OBSERVED,
        payload={"accepted": 41},
    )
    with pytest.raises(WallProtocolError) as caught:
        encode_interim(interim, encode_payload=_dictish)
    assert caught.value.reason == "MESSAGE_TYPE_NOT_IN_VERSION"


@pytest.mark.parametrize("kind", ["interim", "notification"])
def test_a_v2_message_survives_real_json_and_round_trips(kind):
    """Through actual JSON, so what is decoded is bytes that could have come off
    a socket rather than a dict that merely looks like one."""
    if kind == "interim":
        original = WallInterim(
            correlation_id="INV-9001",
            leg=3,
            interim_type="bacs.input_report",
            schema_version=2,
            observed_at=_INTERIM_OBSERVED,
            payload={"accepted": 41},
        )
        wire = json.loads(json.dumps(encode_interim(original, encode_payload=_dictish)))
        assert decode_interim(wire, decode_payload=_dictish) == original
    else:
        original = WallNotification(
            notification_id="ADDACS-77",
            notification_type="addacs.advice",
            schema_version=2,
            sender=PARTICIPANT_ID,
            sequence=7,
            observed_at=_INTERIM_OBSERVED,
            valid_time=_VALUE_DATE,
            payload={"reason_code": "0"},
        )
        wire = json.loads(
            json.dumps(encode_notification(original, encode_payload=_dictish))
        )
        assert decode_notification(wire, decode_payload=_dictish) == original


# ---------------------------------------------------------------------------
# fail-open sweeps on the two new ordinals, and the relay refusal
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad", [None, "", "2", True, 2.0, [], {}])
def test_FAIL_OPEN_sweep_an_unusable_leg_is_never_read_as_an_ordinal(bad):
    """`leg` is the ORDERING claim that makes a conversation more than a bag of
    correlated messages. `True` is in this sweep on purpose: bool is an int
    subclass, so a permissive check reads it as leg 1."""
    with pytest.raises(WallProtocolError) as caught:
        decode_interim(_wire_interim(leg=bad), decode_payload=_dictish)
    assert caught.value.reason == "MALFORMED_FIELD"


@pytest.mark.parametrize("bad", [None, "", "7", True, 7.0, [], {}])
def test_FAIL_OPEN_sweep_an_unusable_sequence_is_never_read_as_a_position(bad):
    with pytest.raises(WallProtocolError) as caught:
        decode_notification(_wire_notification(sequence=bad), decode_payload=_dictish)
    assert caught.value.reason == "MALFORMED_FIELD"


def test_a_leg_below_two_is_refused_by_the_contract_and_never_escapes_raw():
    """Leg 1 is the request, by construction. The envelope's own `__post_init__`
    says so; what this asserts is that the refusal reaches a caller as the ONE
    exception type the seam raises, never as a bare ValueError."""
    with pytest.raises(WallProtocolError) as caught:
        decode_interim(_wire_interim(leg=1), decode_payload=_dictish)
    assert caught.value.reason == "CONTRACT_VIOLATION"


def test_an_AUTHENTICATED_participant_cannot_relay_another_ones_stream_position():
    """`sequence` is a position in ONE counterparty's stream. The frame's sender
    is authenticated against a credential fingerprint; the document's is just
    bytes. A mismatch means a genuine participant is carrying someone else's
    ordering, which would corrupt the very field it is being trusted for."""
    with pytest.raises(WallProtocolError) as caught:
        decode_framed_notification(
            _frame(
                sender="CUT-OVER",
                envelope=_wire_notification(sender="SOMEONE-ELSE"),
            ),
            decode_payload=_dictish,
            registry=_RELEASE_WEEKEND_REGISTRY,
        )
    assert caught.value.reason == "SENDER_MISMATCH"


def test_NULL_CONTROL_the_matching_sender_is_accepted_by_the_same_check():
    """Moves the sample, not the law: identical bytes with the two senders in
    agreement decode cleanly, so the refusal above is measuring the mismatch
    and not simply rejecting every framed notification."""
    sender, notification = decode_framed_notification(
        _frame(sender="CUT-OVER", envelope=_wire_notification(sender="CUT-OVER")),
        decode_payload=_dictish,
        registry=_RELEASE_WEEKEND_REGISTRY,
    )
    assert (sender, notification.sequence) == ("CUT-OVER", 7)


# ---------------------------------------------------------------------------
# THE BRANCHING RELEASE (EP6 pass 60): v3's interim carries `branch`, and v2's
# does not. This is the first release in this build to change a field set on a
# message an earlier release already spoke, so it is also the first exercise of
# the table's own stated rule -- a new row, both dialects still read.
# ---------------------------------------------------------------------------


def _wire_interim_v3(**overrides) -> dict:
    """A hand-authored v3 interim -- again NOT `encode_interim` output, so the
    decoder is never checked against its own arithmetic (R15 TAUTOLOGY)."""
    message = _wire_interim(schema_version=3, branch="objected")
    message.update(overrides)
    return message


def test_a_v3_interim_carries_the_branch_ACROSS_the_wire():
    """The point of the release. A counterparty that has cut over can say which
    continuation an exchange took, and the label survives the crossing."""
    interim = decode_interim(_wire_interim_v3(), decode_payload=_dictish)
    assert (interim.branch, interim.leg, interim.schema_version) == ("objected", 2, 3)


def test_a_v2_interim_decodes_to_the_TRUNK_because_its_release_cannot_diverge():
    """The old dialect is still read, and reading it yields the only truthful
    answer: a participant on v2 has no way to say a path diverged, so every leg
    it sends is one every path shares."""
    interim = decode_interim(_wire_interim(), decode_payload=_dictish)
    assert interim.branch is None
    assert interim.schema_version == 2


def test_a_v2_interim_carrying_a_BRANCH_KEY_is_an_UNKNOWN_FIELD_not_a_bonus():
    """The containment direction. A v2 message with a v3 key is not a helpful
    early adopter -- it is a message whose sender and this build disagree about
    what release they are on, and accepting it would make the version stamp
    decorative."""
    with pytest.raises(WallProtocolError) as caught:
        decode_interim(_wire_interim(branch="objected"), decode_payload=_dictish)
    assert caught.value.reason == "UNKNOWN_FIELD"


def test_a_v3_interim_OMITTING_branch_is_MISSING_FIELD_and_never_a_trunk_leg():
    """THE FAIL-OPEN THIS RELEASE COULD HAVE SHIPPED WITH. An absent field and a
    field agreeing with the default are the same bytes, so a `branch` that could
    be omitted would not be a branch: a counterparty whose encoder dropped the
    key would report every divergence as the trunk, and the company would read a
    contradiction as agreement. On v3 the key is present and NULL on the trunk."""
    wire = _wire_interim_v3()
    del wire["branch"]
    with pytest.raises(WallProtocolError) as caught:
        decode_interim(wire, decode_payload=_dictish)
    assert caught.value.reason == "MISSING_FIELD"


def test_a_v3_interim_with_an_EXPLICIT_NULL_branch_is_a_trunk_leg_and_accepted():
    """NULL CONTROL for the refusal above -- and the shape that makes `branch`
    expressible at all on the new release. Present-and-null is the trunk; only
    ABSENT is refused, so the test above is measuring omission rather than
    rejecting every v3 interim that is not on a branch."""
    interim = decode_interim(_wire_interim_v3(branch=None), decode_payload=_dictish)
    assert interim.branch is None
    assert interim.schema_version == 3


def test_ENCODING_a_branch_onto_a_release_that_cannot_carry_it_is_REFUSED():
    """Not dropped, which is the decision that cost something. Encoding the
    label away would put a well-formed v2 interim on the wire saying the
    exchange was progressing along the trunk when the sender said it had
    diverged -- and the receiver could not tell, because nothing in a valid v2
    message records that a field was removed in transit."""
    with pytest.raises(WallProtocolError) as caught:
        encode_interim(
            WallInterim(
                correlation_id="INV-9001",
                leg=3,
                interim_type="css.objection_raised",
                schema_version=2,
                observed_at=_INTERIM_OBSERVED,
                payload={"reason": "debt"},
                branch="objected",
            ),
            encode_payload=_dictish,
        )
    assert caught.value.reason == "FIELD_NOT_IN_VERSION"


def test_NULL_CONTROL_the_SAME_leg_without_a_branch_encodes_onto_v2_cleanly():
    """Moves the sample, not the law: identical in every respect but the label,
    and it crosses. The refusal above is about the branch and not about leg 3,
    the interim type, or v2 having stopped working."""
    wire = encode_interim(
        WallInterim(
            correlation_id="INV-9001",
            leg=3,
            interim_type="css.objection_raised",
            schema_version=2,
            observed_at=_INTERIM_OBSERVED,
            payload={"reason": "debt"},
        ),
        encode_payload=_dictish,
    )
    assert set(wire) == INTERIM_WIRE_FIELDS
    assert decode_interim(wire, decode_payload=_dictish).branch is None


def test_a_v3_interim_ROUND_TRIPS_through_real_json_with_its_branch_intact():
    """The encoder and decoder are held to one table, through bytes rather than
    through objects -- the same bar `test_a_v2_message_survives_real_json` sets
    for the older dialect."""
    original = WallInterim(
        correlation_id="SWITCH-4471",
        leg=3,
        interim_type="css.objection_raised",
        schema_version=3,
        observed_at=_INTERIM_OBSERVED,
        payload={"reason": "debt"},
        branch="objected",
    )
    restored = decode_interim(
        json.loads(json.dumps(encode_interim(original, encode_payload=_dictish))),
        decode_payload=_dictish,
    )
    assert restored == original
