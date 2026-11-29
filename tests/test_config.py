"""T02 protocol configuration tests (REQ-001, REQ-036 support).

Expected values are written out here from SPEC.md §§6-8 and D01-D29, so that
they are an oracle independent of both protocol.json and wearsense/config.py.
"""

from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from wearsense.config import (
    APPROVED_PROTOCOL_SHA256,
    ProtocolError,
    canonical_sha256,
    load_protocol,
    validate_protocol,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = REPO_ROOT / "configs" / "protocol.json"
RAW = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))


@pytest.fixture
def data() -> dict:
    return copy.deepcopy(RAW)


def _write(tmp_path: Path, content: object) -> Path:
    path = tmp_path / "protocol.json"
    text = content if isinstance(content, str) else json.dumps(content)
    path.write_text(text, encoding="utf-8")
    return path


def _set(data: dict, dotted: str, value: object) -> None:
    *parents, last = dotted.split(".")
    node = data
    for part in parents:
        node = node[int(part)] if isinstance(node, list) else node[part]
    node[int(last) if isinstance(node, list) else last] = value


def _walk_keys(node: object, prefix: tuple = ()):
    """Yield the path of every object key in the document."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield prefix + (key,)
            yield from _walk_keys(value, prefix + (key,))
    elif isinstance(node, list):
        for i, value in enumerate(node):
            yield from _walk_keys(value, prefix + (i,))


def _at(node, path: tuple):
    for part in path:
        node = node[part]
    return node


# --- Approved values (independent oracle) ------------------------------------

def test_headline_constants() -> None:
    p = load_protocol(PROTOCOL_PATH)
    assert p["classes"]["n_classes"] == 11
    assert p["sensors"]["n_channels"] == 18
    assert p["windowing"]["window_length"] == p["windowing"]["stride"] == 200
    assert p["reproducibility"]["seed"] == 42
    assert p["cohort"]["subjects"] == tuple(range(101, 109))
    assert p["cohort"]["excluded_subjects"] == (109,)


def test_classes_match_spec() -> None:
    mapping = load_protocol(PROTOCOL_PATH).to_dict()["classes"]["mapping"]
    assert [m["activity_id"] for m in mapping] == [1, 2, 3, 4, 5, 6, 7, 12, 13, 16, 17]
    assert [m["class_id"] for m in mapping] == list(range(11))
    assert [m["name"] for m in mapping] == [
        "Lying", "Sitting", "Standing", "Walking", "Running", "Cycling",
        "Nordic walking", "Ascending stairs", "Descending stairs",
        "Vacuum cleaning", "Ironing"]
    assert RAW["classes"]["excluded_activity_ids"] == [0, 24]


def test_channels_match_spec() -> None:
    channels = RAW["sensors"]["channels"]
    assert [c["raw_index"] for c in channels] == [
        4, 5, 6, 10, 11, 12, 21, 22, 23, 27, 28, 29, 38, 39, 40, 44, 45, 46]
    assert [c["name"] for c in channels] == [
        f"{loc}_{mod}_{axis}" for loc in ("hand", "chest", "ankle")
        for mod in ("acc", "gyro") for axis in "xyz"]
    assert RAW["raw_schema"]["n_columns"] == 54


def test_data_rules_match_spec() -> None:
    w, m, n = RAW["windowing"], RAW["missingness"], RAW["normalization"]
    assert (w["max_timestamp_step_s"], w["timestamp_tolerance_s"]) == (0.02, 1e-6)
    assert w["padding"] is False and w["keep_partial_tails"] is False
    assert (m["max_nan_run_per_channel"], m["max_nan_cells_per_window"]) == (5, 36)
    assert m["allow_endpoint_nan"] is False and m["allow_inf"] is False
    assert (n["std_ddof"], n["zero_variance_threshold"], n["zero_variance_scale"]) == (
        0, 1e-12, 1.0)
    assert RAW["rf_features"]["statistics"] == ["mean", "std", "min", "max"]
    assert RAW["rf_features"]["n_features"] == 72


def test_initial_roster_matches_spec() -> None:
    expected = {101: 105, 102: 106, 103: 108, 104: 101, 105: 108,
                106: 105, 107: 101, 108: 106}
    folds = RAW["splits"]["initial_folds"]
    assert {f["test_subject"]: f["validation_subject"] for f in folds} == expected
    for fold in folds:
        held_out = {fold["test_subject"], fold["validation_subject"]}
        assert set(fold["train_subjects"]) == set(range(101, 109)) - held_out
        assert len(fold["train_subjects"]) == 6


def test_model_grids_match_spec() -> None:
    models = RAW["models"]
    assert [c["max_depth"] for c in models["rf"]["candidates"]] == [10, 20, None]
    assert models["rf"]["fixed"] == {
        "n_estimators": 200, "min_samples_leaf": 2, "max_features": "sqrt",
        "bootstrap": True, "class_weight": "balanced", "random_state": 42}
    assert [c["filters"] for c in models["cnn"]["candidates"]] == [
        [32, 64], [64, 128], [128, 256]]
    cnn, lstm = models["cnn"], models["lstm"]
    assert (cnn["kernel_size"], cnn["conv_stride"], cnn["padding"], cnn["pool_size"],
            cnn["dropout"]) == (5, 1, 2, 2, 0.3)
    assert [c["hidden_size"] for c in lstm["candidates"]] == [32, 64, 128]
    assert (lstm["num_layers"], lstm["bidirectional"], lstm["dropout"]) == (1, False, 0.3)


def test_training_selection_and_budget_match_spec() -> None:
    nn = RAW["training"]["nn"]
    assert nn["optimizer"] == "torch.optim.Adam"
    assert (nn["learning_rate"], nn["weight_decay"], nn["batch_size"]) == (0.001, 0.0001, 64)
    assert (nn["grad_clip_global_l2_norm"], nn["max_epochs"],
            nn["early_stopping_patience"], nn["lr_scheduler"]) == (1.0, 60, 10, None)
    selection = RAW["selection"]
    assert selection["metric"] == "validation_macro_f1"
    assert selection["epoch_tie"] == "earliest_epoch"
    assert selection["retrain_after_selection"] is False
    budget = RAW["fit_budget"]
    assert 8 * 3 * 3 == budget["total_primary_fits"] == 72
    assert (budget["fits_per_family"], budget["neural_histories"],
            budget["fold_scalers"], budget["selected_models"]) == (24, 48, 8, 24)


def test_scoring_importance_timing_match_spec() -> None:
    s, i, e = RAW["scoring"], RAW["importance"], RAW["efficiency"]
    assert s["primary_metric"] == "pooled_oof_macro_f1"
    assert s["labels"] == list(range(11)) and s["zero_division"] == 0
    assert s["top_confusions"]["n_pairs"] == 3
    assert (i["n_repeats"], i["total_repeat_scores"]) == (5, 8 * 18 * 5)
    assert (e["warmup_passes"], e["timed_passes"], e["max_inference_batch_size"]) == (1, 5, 64)
    assert e["model_size_bytes_per_mb"] == 1_000_000


# --- Hash and immutability ---------------------------------------------------

def test_hash_is_canonical_and_matches_pin() -> None:
    reference = hashlib.sha256(json.dumps(
        RAW, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")).hexdigest()
    assert load_protocol(PROTOCOL_PATH).sha256 == reference == APPROVED_PROTOCOL_SHA256


def test_canonical_serialization_known_form() -> None:
    expected = hashlib.sha256(b'{"a":[1.0,null],"b":true}').hexdigest()
    assert canonical_sha256({"b": True, "a": [1.0, None]}) == expected


def test_hash_ignores_formatting_and_key_order(tmp_path: Path) -> None:
    reordered = dict(reversed(list(RAW.items())))
    path = _write(tmp_path, json.dumps(reordered, indent=7))
    assert load_protocol(path).sha256 == APPROVED_PROTOCOL_SHA256


def test_loaded_protocol_is_read_only() -> None:
    p = load_protocol(PROTOCOL_PATH)
    with pytest.raises(TypeError):
        p.data["reproducibility"]["seed"] = 1
    with pytest.raises(TypeError):
        p["models"]["rf"]["candidates"][0]["max_depth"] = 5
    with pytest.raises(AttributeError):
        p.sha256 = "x"
    copy_ = p.to_dict()
    copy_["reproducibility"]["seed"] = 1
    assert p["reproducibility"]["seed"] == 42
    assert canonical_sha256(p.to_dict()) == p.sha256


# --- Negative paths ----------------------------------------------------------

def test_every_missing_key_is_rejected() -> None:
    paths = list(_walk_keys(RAW))
    assert len(paths) > 200
    for path in paths:
        broken = copy.deepcopy(RAW)
        del _at(broken, path[:-1])[path[-1]]
        with pytest.raises(ProtocolError, match="missing keys"):
            validate_protocol(broken)


def test_unknown_key_is_rejected_in_every_object() -> None:
    objects = [()] + [p for p in _walk_keys(RAW) if isinstance(_at(RAW, p), dict)]
    for path in objects:
        broken = copy.deepcopy(RAW)
        _at(broken, path)["unexpected"] = 1
        with pytest.raises(ProtocolError, match="unknown keys"):
            validate_protocol(broken)


def _leaves(node: object, prefix: tuple = ()):
    if isinstance(node, (dict, list)):
        items = node.items() if isinstance(node, dict) else enumerate(node)
        for key, value in items:
            yield from _leaves(value, prefix + (key,))
    else:
        yield prefix, node


def _changed(value: object) -> object:
    if isinstance(value, bool):
        return not value
    if isinstance(value, int):
        return value + 1
    if isinstance(value, float):
        return value * 2
    if isinstance(value, str):
        return value + "_changed"
    return 1  # null


def test_every_single_value_change_is_rejected(tmp_path: Path) -> None:
    for path, value in _leaves(RAW):
        broken = copy.deepcopy(RAW)
        _at(broken, path[:-1])[path[-1]] = _changed(value)
        with pytest.raises(ProtocolError):
            load_protocol(_write(tmp_path, broken))


@pytest.mark.parametrize("dotted,value", [
    ("reproducibility.seed", "42"),
    ("reproducibility.seed", 42.0),
    ("windowing.window_length", True),
    ("windowing.max_timestamp_step_s", "0.02"),
    ("training.nn.grad_clip_global_l2_norm", 1),
    ("training.nn.lr_scheduler", "step"),
    ("cohort.subjects", []),
    ("cohort.subjects", "101-108"),
    ("models.rf.candidates.0.max_depth", 10.0),
    ("protocol_version", ""),
    ("normalization.zero_variance_scale", float("inf")),
    ("sensors", None),
])
def test_wrong_types_are_rejected(data: dict, dotted: str, value: object) -> None:
    _set(data, dotted, value)
    with pytest.raises(ProtocolError):
        validate_protocol(data)


@pytest.mark.parametrize("dotted,value,message", [
    ("classes.n_classes", 12, "0..n_classes-1"),
    ("classes.mapping.10.activity_id", 24, "excluded activity"),
    ("classes.mapping.10.class_id", 11, "class_id"),
    ("models.n_outputs", 12, "n_outputs"),
    ("scoring.labels", list(range(12)), "scoring.labels"),
    ("cohort.excluded_subjects", [108], "overlaps"),
    ("sensors.n_channels", 17, "n_channels"),
    ("sensors.channels.0.raw_index", 7, "raw column layout"),
    ("raw_schema.n_columns", 53, "IMU blocks"),
    ("windowing.stride", 100, "nonoverlapping"),
    ("windowing.timestamp_tolerance_s", -1e-6, "tolerance"),
    ("missingness.max_nan_cells_per_window", 37, "fraction"),
    ("missingness.max_nan_run_per_channel", -1, "max_nan_run"),
    ("splits.initial_folds.0.validation_subject", 101, "disjoint"),
    ("splits.initial_folds.0.train_subjects", [101, 103, 104, 106, 107, 108], "disjoint"),
    ("splits.initial_folds.1.test_subject", 101, "exactly once"),
    ("rf_features.n_features", 71, "n_features"),
    ("models.cnn.input_shape", [200, 18], "cnn.input_shape"),
    ("models.lstm.input_size", 17, "lstm"),
    ("models.cnn.dropout", 1.0, "dropout"),
    ("models.cnn.candidates.0.filters", [32], "filters"),
    ("models.rf.candidates.0.max_depth", 0, "max_depth"),
    ("training.nn.learning_rate", 0.0, "out of range"),
    ("training.nn.early_stopping_patience", 61, "patience"),
    ("models.rf.fixed.random_state", 0, "random_state"),
    ("selection.test_data_used", True, "validation-only"),
    ("selection.config_tie_order.cnn", ["CNN-3", "CNN-2", "CNN-1"], "config_tie_order"),
    ("models.lstm.candidates.1.id", "LSTM-1", "unique"),
    ("fit_budget.total_primary_fits", 71, "fit_budget"),
    ("importance.total_repeat_scores", 719, "total_repeat_scores"),
    ("efficiency.timed_passes", 0, "positive"),
    ("provenance.engineering_conventions", ["windowing.nope"], "unknown setting"),
])
def test_inconsistent_values_are_rejected(
    data: dict, dotted: str, value: object, message: str
) -> None:
    _set(data, dotted, value)
    with pytest.raises(ProtocolError, match=message):
        validate_protocol(data)


def test_consistent_but_unapproved_change_is_rejected(
    data: dict, tmp_path: Path
) -> None:
    data["reproducibility"]["seed"] = 43
    data["models"]["rf"]["fixed"]["random_state"] = 43
    data["importance"]["rng_seed"] = 43
    validate_protocol(data)  # internally consistent ...
    with pytest.raises(ProtocolError, match="differs from the approved"):
        load_protocol(_write(tmp_path, data))  # ... but not the approved study


def test_legacy_twelve_class_protocol_is_rejected(data: dict, tmp_path: Path) -> None:
    data["classes"]["mapping"].insert(
        11, {"class_id": 11, "activity_id": 24, "name": "Rope jumping"})
    data["classes"]["n_classes"] = 12
    data["classes"]["excluded_activity_ids"] = [0]
    data["models"]["n_outputs"] = 12
    data["scoring"]["labels"] = list(range(12))
    with pytest.raises(ProtocolError):
        load_protocol(_write(tmp_path, data))


@pytest.mark.parametrize("text,message", [
    ('{"a": 1, "a": 2}', "duplicate JSON key"),
    ('{"a": NaN}', "non-finite"),
    ('{"a": Infinity}', "non-finite"),
    ('{"a": 1', "cannot read"),
    ("[]", "expected an object"),
    ("{}", "missing keys"),
])
def test_malformed_files_are_rejected(tmp_path: Path, text: str, message: str) -> None:
    with pytest.raises(ProtocolError, match=message):
        load_protocol(_write(tmp_path, text))


def test_duplicate_key_in_real_protocol_is_rejected(tmp_path: Path) -> None:
    text = PROTOCOL_PATH.read_text(encoding="utf-8")
    broken = text.replace('"seed": 42,', '"seed": 7,\n    "seed": 42,')
    assert broken != text
    with pytest.raises(ProtocolError, match="duplicate JSON key"):
        load_protocol(_write(tmp_path, broken))


def test_missing_file_and_bad_encoding_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(ProtocolError, match="cannot read"):
        load_protocol(tmp_path / "absent.json")
    path = tmp_path / "latin1.json"
    path.write_bytes(b'{"a": "\xff"}')
    with pytest.raises(ProtocolError, match="cannot read"):
        load_protocol(path)


# --- Command-line smoke ------------------------------------------------------

def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "wearsense.config", *args],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
    )


def test_command_succeeds_on_approved_protocol() -> None:
    result = _run("configs/protocol.json")
    assert result.returncode == 0, result.stderr
    assert APPROVED_PROTOCOL_SHA256 in result.stdout


def test_command_fails_nonzero(data: dict, tmp_path: Path) -> None:
    del data["windowing"]
    result = _run(str(_write(tmp_path, data)))
    assert result.returncode == 1
    assert "INVALID protocol" in result.stderr and "windowing" in result.stderr
    assert _run().returncode == 2
