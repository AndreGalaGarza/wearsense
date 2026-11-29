"""Load and validate the single frozen protocol configuration (REQ-001, REQ-036).

``configs/protocol.json`` is the only source of the scientific constants; this
module supplies no defaults. A file is accepted only if it passes, in order:

1. strict JSON parsing (no duplicate keys, no non-finite numbers);
2. the schema: exactly the required keys, with exact types;
3. range and cross-field consistency checks;
4. equality of its canonical SHA-256 with :data:`APPROVED_PROTOCOL_SHA256`.

Changing any value therefore requires an explicitly reviewed protocol revision
(SPEC REQ-036/037): new ``protocol_version``, new pinned hash and a log entry.

Usage: ``python -m wearsense.config configs/protocol.json``
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

APPROVED_PROTOCOL_SHA256 = (
    "3f3699db18e98d18e71327ec9d79f98bf2fa8afcb498768e7e96a281f9069012"
)


class ProtocolError(ValueError):
    """The protocol file is missing, malformed, inconsistent or unapproved."""


# --- Schema -----------------------------------------------------------------
# dict: exactly these keys. [spec]: non-empty list of spec. type: exact type
# (bool is not int, int is not float). tuple: any one of the given specs.

_INT, _FLOAT, _BOOL, _STR, _NULL = int, float, bool, str, type(None)
_INTS, _STRS = [int], [str]
_FAMILIES = ("rf", "cnn", "lstm")

_SCHEMA: dict[str, Any] = {
    "protocol_version": _STR,
    "paths": dict.fromkeys(
        ["data_root", "protocol_dir", "source_file_pattern", "loso_folds_file",
         "results_dir", "models_dir"], _STR),
    "cohort": {"subjects": _INTS, "excluded_subjects": _INTS,
               "include_optional_sessions": _BOOL},
    "classes": {
        "n_classes": _INT,
        "mapping": [{"class_id": _INT, "activity_id": _INT, "name": _STR}],
        "excluded_activity_ids": _INTS,
        "excluded_rows_are_segment_boundaries": _BOOL,
    },
    "raw_schema": {
        "n_columns": _INT, "timestamp_index": _INT, "activity_index": _INT,
        "heart_rate_index": _INT,
        "imu_block_start_index": {"hand": _INT, "chest": _INT, "ankle": _INT},
        "imu_block_length": _INT,
        "modality_offset": {"acc": _INT, "gyro": _INT},
        "allowed_missing_token": _STR,
    },
    "sensors": {
        "n_channels": _INT, "locations": _STRS, "modalities": _STRS, "axes": _STRS,
        "accelerometer_range_g": _INT,
        "units": {"acc": _STR, "gyro": _STR},
        "channels": [{"channel_id": _INT, "name": _STR, "raw_index": _INT}],
    },
    "windowing": {
        "window_length": _INT, "stride": _INT, "nominal_sampling_rate_hz": _INT,
        "max_timestamp_step_s": _FLOAT, "timestamp_tolerance_s": _FLOAT,
        "require_strictly_increasing_timestamps": _BOOL,
        "segment_boundaries": _STRS, "padding": _BOOL, "resampling": _BOOL,
        "keep_partial_tails": _BOOL, "signal_dtype": _STR,
    },
    "missingness": {
        "max_nan_run_per_channel": _INT, "max_nan_cells_per_window": _INT,
        "max_nan_fraction_per_window": _FLOAT, "allow_endpoint_nan": _BOOL,
        "allow_inf": _BOOL, "interpolation": _STR, "rejection_precedence": _STRS,
    },
    "splits": {
        "scheme": _STR, "n_folds": _INT, "n_train_subjects": _INT,
        "n_validation_subjects": _INT, "n_test_subjects": _INT,
        "initial_folds": [{"fold": _INT, "test_subject": _INT,
                           "validation_subject": _INT, "train_subjects": _INTS}],
        "train_requires_all_classes": _BOOL,
        "validation_requires_all_classes": _BOOL,
        "min_test_windows": _INT,
        "validation_contingency": dict.fromkeys(
            ["id", "trigger", "candidates", "eligibility", "objective",
             "tie_break", "if_infeasible"], _STR),
    },
    "normalization": {
        "method": _STR, "fit_scope": _STR, "scalers_per_fold": _INT,
        "shared_across_model_families": _BOOL, "std_ddof": _INT,
        "accumulation_dtype": _STR, "zero_variance_threshold": _FLOAT,
        "zero_variance_scale": _FLOAT, "output_dtype": _STR,
    },
    "rf_features": {
        "statistics": _STRS, "std_ddof": _INT, "order": _STR, "n_features": _INT,
        "dtype": _STR, "additional_scaling": _BOOL,
    },
    "models": {
        "n_outputs": _INT,
        "rf": {
            "input_shape": _INTS,
            "fixed": {
                "n_estimators": _INT, "min_samples_leaf": _INT, "max_features": _STR,
                "bootstrap": _BOOL, "class_weight": _STR, "random_state": _INT,
            },
            "candidates": [{"id": _STR, "max_depth": (_INT, _NULL)}],
        },
        "cnn": {
            "input_shape": _INTS, "block": _STRS, "n_blocks": _INT,
            "kernel_size": _INT, "conv_stride": _INT, "padding": _INT,
            "pool_size": _INT, "global_pool_output_length": _INT, "dropout": _FLOAT,
            "candidates": [{"id": _STR, "filters": _INTS}],
        },
        "lstm": {
            "input_shape": _INTS, "input_size": _INT, "num_layers": _INT,
            "batch_first": _BOOL, "bidirectional": _BOOL, "representation": _STR,
            "reset_state_between_windows": _BOOL, "dropout": _FLOAT,
            "candidates": [{"id": _STR, "hidden_size": _INT}],
        },
    },
    "training": {
        "class_weight_source": _STR,
        "nn": {
            "loss": _STR, "class_weight_formula": _STR,
            "validation_loss_uses_training_weights": _BOOL,
            "epoch_loss_reduction": _STR, "optimizer": _STR,
            "learning_rate": _FLOAT, "weight_decay": _FLOAT, "batch_size": _INT,
            "keep_final_partial_batch": _BOOL, "grad_clip_global_l2_norm": _FLOAT,
            "lr_scheduler": _NULL, "max_epochs": _INT,
            "early_stopping_patience": _INT, "shuffle_train": _BOOL,
            "shuffle_validation_and_test": _BOOL, "dataloader_num_workers": _INT,
        },
    },
    "selection": {
        "metric": _STR, "metric_weighted": _BOOL, "epoch_improvement": _STR,
        "epoch_tie": _STR,
        "config_tie_order": dict.fromkeys(_FAMILIES, _STRS),
        "retrain_after_selection": _BOOL, "test_data_used": _BOOL,
    },
    "reproducibility": {
        "seed": _INT, "seeded_components": _STRS,
        "deterministic_kernels_where_supported": _BOOL,
        "record_nondeterminism_exceptions": _BOOL,
    },
    "fit_budget": {
        "model_families": _STRS, "configs_per_family": _INT, "fits_per_family": _INT,
        "total_primary_fits": _INT, "neural_histories": _INT, "fold_scalers": _INT,
        "selected_models": _INT,
    },
    "scoring": {
        "primary_metric": _STR, "labels": _INTS, "average": _STR,
        "zero_division": _INT, "secondary_pooled_metric": _STR,
        "subject_metric": _STR, "identical_test_windows_across_families": _BOOL,
        "comparison": _STR, "confusion_normalization": _STR, "zero_support_row": _STR,
        "top_confusions": {"n_pairs": _INT, "ranking": _STR, "tie_break": _STR},
    },
    "importance": {
        "model_family": _STR, "method": _STR, "data": _STR,
        "features_per_channel": _INT, "shared_row_permutation_within_channel": _BOOL,
        "n_repeats": _INT, "total_repeat_scores": _INT, "metric": _STR, "delta": _STR,
        "clip_negative_deltas": _BOOL, "refit": _BOOL, "rng_seed": _INT,
        "subject_weighting": _STR, "location_summary": _STR,
        "feeds_back_into_design": _BOOL,
    },
    "efficiency": {
        "fit_time_scope": _STR, "search_cost": _STR, "inference_device": _STR,
        "warmup_passes": _INT, "timed_passes": _INT, "max_inference_batch_size": _INT,
        "statistic": _STR, "rf_includes_feature_extraction": _BOOL,
        "excludes_shared_preprocessing": _BOOL, "model_size_bytes_per_mb": _INT,
        "complexity": {"neural": _STR, "rf": _STR},
    },
    "provenance": {
        "instructor_mandates": _STRS, "team_decisions": _STR,
        "engineering_conventions": _STRS,
    },
}


def _check_schema(value: Any, spec: Any, where: str) -> None:
    if isinstance(spec, dict):
        if type(value) is not dict:
            raise ProtocolError(f"{where}: expected an object")
        missing = sorted(set(spec) - set(value))
        unknown = sorted(set(value) - set(spec))
        if missing or unknown:
            raise ProtocolError(f"{where}: missing keys {missing}, unknown keys {unknown}")
        for key, child in spec.items():
            _check_schema(value[key], child, f"{where}.{key}")
    elif isinstance(spec, list):
        if type(value) is not list or not value:
            raise ProtocolError(f"{where}: expected a non-empty list")
        for i, item in enumerate(value):
            _check_schema(item, spec[0], f"{where}[{i}]")
    else:
        allowed = spec if isinstance(spec, tuple) else (spec,)
        if type(value) not in allowed:
            names = " or ".join(t.__name__ for t in allowed)
            raise ProtocolError(f"{where}: expected {names}, got {type(value).__name__}")
        if type(value) is float and not math.isfinite(value):
            raise ProtocolError(f"{where}: number must be finite")
        if type(value) is str and not value:
            raise ProtocolError(f"{where}: string must not be empty")


# --- Range and cross-field checks -------------------------------------------

def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ProtocolError(message)


def _unique(items: list) -> bool:
    return len(set(items)) == len(items)


def _check_consistency(p: dict[str, Any]) -> None:
    classes, sensors, raw = p["classes"], p["sensors"], p["raw_schema"]
    window, missing = p["windowing"], p["missingness"]
    models, nn = p["models"], p["training"]["nn"]
    budget, splits = p["fit_budget"], p["splits"]
    seed = p["reproducibility"]["seed"]

    # Cohort and classes.
    subjects = p["cohort"]["subjects"]
    _require(_unique(subjects) and subjects == sorted(subjects),
             "cohort.subjects must be unique and ascending")
    _require(not set(subjects) & set(p["cohort"]["excluded_subjects"]),
             "cohort.excluded_subjects overlaps cohort.subjects")
    k = classes["n_classes"]
    ids = [m["class_id"] for m in classes["mapping"]]
    activities = [m["activity_id"] for m in classes["mapping"]]
    _require(k > 1 and ids == list(range(k)),
             "classes.mapping class_id values must be exactly 0..n_classes-1")
    _require(_unique(activities) and activities == sorted(activities),
             "classes.mapping activity_id values must be unique and ascending")
    _require(not set(activities) & set(classes["excluded_activity_ids"]),
             "an excluded activity ID appears in classes.mapping")
    _require(models["n_outputs"] == k, "models.n_outputs must equal classes.n_classes")
    _require(p["scoring"]["labels"] == list(range(k)),
             "scoring.labels must equal 0..n_classes-1")

    # Sensor channels against the raw column layout.
    c = sensors["n_channels"]
    expected = [
        (f"{loc}_{mod}_{axis}",
         raw["imu_block_start_index"].get(loc, -1)
         + raw["modality_offset"].get(mod, -1) + a)
        for loc in sensors["locations"]
        for mod in sensors["modalities"]
        for a, axis in enumerate(sensors["axes"])
    ]
    channels = sensors["channels"]
    _require(c == len(channels) == len(expected), "sensors.n_channels is inconsistent")
    _require([ch["channel_id"] for ch in channels] == list(range(c)),
             "sensors.channels channel_id values must be exactly 0..n_channels-1")
    _require([(ch["name"], ch["raw_index"]) for ch in channels] == expected,
             "sensors.channels names/raw_index disagree with the raw column layout")
    _require(all(0 <= index < raw["n_columns"] for _, index in expected),
             "a sensor raw_index is outside the raw columns")
    starts = raw["imu_block_start_index"]
    _require(starts["chest"] - starts["hand"] == raw["imu_block_length"]
             and starts["ankle"] - starts["chest"] == raw["imu_block_length"]
             and starts["ankle"] + raw["imu_block_length"] == raw["n_columns"],
             "raw_schema IMU blocks must be contiguous and end at n_columns")

    # Windowing and missingness.
    t = window["window_length"]
    _require(t > 0 and window["stride"] == t,
             "windowing.stride must equal window_length (nonoverlapping)")
    _require(window["max_timestamp_step_s"] > 0
             and 0 <= window["timestamp_tolerance_s"] < window["max_timestamp_step_s"],
             "windowing timestamp threshold/tolerance out of range")
    fraction = missing["max_nan_fraction_per_window"]
    _require(0 <= fraction < 1, "missingness.max_nan_fraction_per_window out of range")
    _require(0 <= missing["max_nan_run_per_channel"] <= t - 2,
             "missingness.max_nan_run_per_channel out of range")
    _require(missing["max_nan_cells_per_window"] == math.floor(fraction * t * c + 1e-9),
             "missingness.max_nan_cells_per_window disagrees with the fraction")

    # Splits.
    folds = splits["initial_folds"]
    n_folds = splits["n_folds"]
    _require(n_folds == len(folds) == len(subjects), "splits.n_folds is inconsistent")
    _require([f["fold"] for f in folds] == list(range(1, n_folds + 1)),
             "splits fold numbers must be 1..n_folds")
    _require(sorted(f["test_subject"] for f in folds) == subjects,
             "every cohort subject must be the test subject exactly once")
    _require(splits["n_validation_subjects"] == 1 and splits["n_test_subjects"] == 1,
             "splits require exactly one validation and one test subject")
    for f in folds:
        roster = f["train_subjects"] + [f["validation_subject"], f["test_subject"]]
        _require(len(f["train_subjects"]) == splits["n_train_subjects"]
                 and _unique(roster) and sorted(roster) == subjects,
                 f"fold {f['fold']}: train/validation/test must be disjoint and "
                 "cover the cohort")

    # Features, models and inputs.
    features = p["rf_features"]
    n_features = c * len(features["statistics"])
    _require(_unique(features["statistics"]) and features["n_features"] == n_features,
             "rf_features.n_features must equal n_channels * number of statistics")
    _require(models["rf"]["input_shape"] == [n_features],
             "models.rf.input_shape is inconsistent")
    cnn, lstm, rf = models["cnn"], models["lstm"], models["rf"]
    _require(cnn["input_shape"] == [c, t], "models.cnn.input_shape must be [C, T]")
    _require(lstm["input_shape"] == [t, c] and lstm["input_size"] == c,
             "models.lstm input shape/size must be [T, C] and C")
    _require(0 <= cnn["dropout"] < 1 and 0 <= lstm["dropout"] < 1,
             "dropout must be in [0, 1)")
    _require(cnn["n_blocks"] > 0 and all(
        len(x["filters"]) == cnn["n_blocks"] and min(x["filters"]) > 0
        for x in cnn["candidates"]), "CNN filters must be positive, one per block")
    _require(all(x["hidden_size"] > 0 for x in lstm["candidates"]),
             "LSTM hidden_size must be positive")
    _require(all(x["max_depth"] is None or x["max_depth"] > 0
                 for x in rf["candidates"]), "RF max_depth must be positive or null")
    _require(rf["fixed"]["n_estimators"] > 0 and rf["fixed"]["min_samples_leaf"] > 0,
             "RF tree count and leaf size must be positive")

    # Training, selection, seed.
    _require(nn["learning_rate"] > 0 and nn["weight_decay"] >= 0
             and nn["batch_size"] > 0 and nn["grad_clip_global_l2_norm"] > 0,
             "training.nn numeric settings out of range")
    _require(0 < nn["early_stopping_patience"] <= nn["max_epochs"],
             "early_stopping_patience must be in 1..max_epochs")
    _require(nn["dataloader_num_workers"] >= 0, "dataloader_num_workers out of range")
    _require(0 <= seed < 2**32, "reproducibility.seed out of range")
    _require(rf["fixed"]["random_state"] == seed and p["importance"]["rng_seed"] == seed,
             "RF random_state and importance rng_seed must equal reproducibility.seed")
    _require(p["selection"]["retrain_after_selection"] is False
             and p["selection"]["test_data_used"] is False,
             "selection must be validation-only with no retraining")

    # Candidates and fit budget.
    families = budget["model_families"]
    _require(families == list(_FAMILIES), "fit_budget.model_families must be rf, cnn, lstm")
    for family in families:
        candidate_ids = [x["id"] for x in models[family]["candidates"]]
        _require(_unique(candidate_ids)
                 and len(candidate_ids) == budget["configs_per_family"],
                 f"{family}: candidate IDs must be unique, configs_per_family of them")
        _require(p["selection"]["config_tie_order"][family] == candidate_ids,
                 f"{family}: config_tie_order must list candidates simplest first")
    per_family = n_folds * budget["configs_per_family"]
    _require(budget["fits_per_family"] == per_family
             and budget["total_primary_fits"] == per_family * len(families)
             and budget["neural_histories"] == per_family * 2
             and budget["fold_scalers"] == n_folds * p["normalization"]["scalers_per_fold"]
             and budget["selected_models"] == n_folds * len(families),
             "fit_budget counts are inconsistent with folds and candidates")

    # Importance and efficiency.
    importance = p["importance"]
    _require(importance["features_per_channel"] == len(features["statistics"]),
             "importance.features_per_channel is inconsistent")
    _require(importance["n_repeats"] > 0 and importance["total_repeat_scores"]
             == n_folds * c * importance["n_repeats"],
             "importance.total_repeat_scores must equal folds * channels * repeats")
    efficiency = p["efficiency"]
    _require(all(efficiency[key] > 0 for key in (
        "warmup_passes", "timed_passes", "max_inference_batch_size",
        "model_size_bytes_per_mb")), "efficiency counts must be positive")

    # Every declared engineering convention must point at a real setting.
    for dotted in p["provenance"]["engineering_conventions"]:
        node: Any = p
        for part in dotted.split("."):
            _require(isinstance(node, dict) and part in node,
                     f"provenance.engineering_conventions: unknown setting {dotted!r}")
            node = node[part]


# --- Public interface --------------------------------------------------------

def validate_protocol(data: Any) -> None:
    """Check schema, ranges and cross-field consistency (not the approved hash)."""
    _check_schema(data, _SCHEMA, "protocol")
    _check_consistency(data)


def canonical_sha256(data: Any) -> str:
    """SHA-256 of key-sorted compact UTF-8 JSON; independent of file formatting."""
    text = json.dumps(data, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _freeze(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({k: _freeze(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(v) for v in value)
    return value


def _thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {k: _thaw(v) for k, v in value.items()}
    if isinstance(value, tuple):
        return [_thaw(v) for v in value]
    return value


@dataclass(frozen=True)
class Protocol:
    """Validated, read-only protocol. Objects are mappings; lists are tuples."""

    data: Mapping[str, Any]
    sha256: str

    def __getitem__(self, key: str) -> Any:
        return self.data[key]

    def to_dict(self) -> dict[str, Any]:
        """Independent mutable copy of the values, e.g. for a run manifest."""
        return _thaw(self.data)


def _reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ProtocolError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _reject_constant(token: str) -> None:
    raise ProtocolError(f"non-finite JSON number {token!r}")


def load_protocol(path: str | Path) -> Protocol:
    """Load the approved protocol or raise :class:`ProtocolError`."""
    try:
        data = json.loads(
            Path(path).read_text(encoding="utf-8"),
            object_pairs_hook=_reject_duplicates,
            parse_constant=_reject_constant,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ProtocolError(f"cannot read protocol {path}: {error}") from error
    validate_protocol(data)
    digest = canonical_sha256(data)
    if digest != APPROVED_PROTOCOL_SHA256:
        raise ProtocolError(
            f"protocol {path} differs from the approved protocol: canonical SHA-256 "
            f"{digest}, expected {APPROVED_PROTOCOL_SHA256}. Changing a value needs "
            "a reviewed protocol revision."
        )
    return Protocol(data=_freeze(data), sha256=digest)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or args[0] in ("-h", "--help"):
        print("usage: python -m wearsense.config PROTOCOL_JSON", file=sys.stderr)
        return 0 if args in (["-h"], ["--help"]) else 2
    try:
        protocol = load_protocol(args[0])
    except ProtocolError as error:
        print(f"INVALID protocol: {error}", file=sys.stderr)
        return 1
    print(f"VALID protocol {protocol['protocol_version']} sha256={protocol.sha256}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
