import importlib.util
import json
from pathlib import Path

import pytest


MODULE_PATH = Path(__file__).parents[1] / "scripts" / "region_label_injection.py"
SPEC = importlib.util.spec_from_file_location("region_label_injection", MODULE_PATH)
region_label_injection = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(region_label_injection)


def process_conflicting_sidecar(tmp_path, monkeypatch, answer):
    sidecar = tmp_path / "sub-01_T2w.json"
    sidecar.write_text(json.dumps({"BodyPartDetails": "Medial parietal lobe"}), encoding="utf-8")

    annotation = region_label_injection.RegionLabelBodyPartDetails(tmp_path)
    monkeypatch.setattr(annotation, "plan_dataset", lambda: [(sidecar, "sub-01", "C1,C2")])
    monkeypatch.setattr("builtins.input", lambda _: answer)
    annotation.process_dataset()

    return json.loads(sidecar.read_text(encoding="utf-8"))["BodyPartDetails"]


@pytest.mark.parametrize("answer", ["", "append"])
def test_conflicting_field_appends_by_default(tmp_path, monkeypatch, answer):
    assert process_conflicting_sidecar(tmp_path, monkeypatch, answer) == "Medial parietal lobe,C1,C2"


def test_conflicting_field_can_be_overwritten(tmp_path, monkeypatch):
    assert process_conflicting_sidecar(tmp_path, monkeypatch, "overwrite") == "C1,C2"


def test_conflicting_field_can_be_kept(tmp_path, monkeypatch):
    assert process_conflicting_sidecar(tmp_path, monkeypatch, "keep") == "Medial parietal lobe"


def test_append_does_not_duplicate_a_value_already_at_the_end(tmp_path, monkeypatch):
    sidecar = tmp_path / "sub-01_T2w.json"
    existing_value = "Medial parietal lobe,C1,C2"
    sidecar.write_text(json.dumps({"BodyPartDetails": existing_value}), encoding="utf-8")

    annotation = region_label_injection.RegionLabelBodyPartDetails(tmp_path)
    monkeypatch.setattr(annotation, "plan_dataset", lambda: [(sidecar, "sub-01", "C1,C2")])
    monkeypatch.setattr("builtins.input", lambda _: "")

    annotation.process_dataset()

    assert json.loads(sidecar.read_text(encoding="utf-8"))["BodyPartDetails"] == existing_value


def test_each_conflicting_group_uses_its_own_answer(tmp_path, monkeypatch):
    first_sidecar = tmp_path / "sub-01_T2w.json"
    second_sidecar = tmp_path / "sub-02_T2w.json"
    first_sidecar.write_text(json.dumps({"BodyPartDetails": "Medial parietal lobe"}), encoding="utf-8")
    second_sidecar.write_text(json.dumps({"BodyPartDetails": "Frontal lobe"}), encoding="utf-8")

    annotation = region_label_injection.RegionLabelBodyPartDetails(tmp_path)
    monkeypatch.setattr(
        annotation,
        "plan_dataset",
        lambda: [(first_sidecar, "sub-01", "C1,C2"), (second_sidecar, "sub-02", "T1,T2")],
    )
    # Groups are displayed in alphabetical order of their existing values.
    answers = iter(["overwrite", "keep"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))

    annotation.process_dataset()

    assert json.loads(first_sidecar.read_text(encoding="utf-8"))["BodyPartDetails"] == "Medial parietal lobe"
    assert json.loads(second_sidecar.read_text(encoding="utf-8"))["BodyPartDetails"] == "T1,T2"


def test_missing_segmentation_is_skipped_with_warning(tmp_path, capsys):
    image = tmp_path / "sub-01" / "anat" / "sub-01_T2w.nii.gz"
    image.parent.mkdir(parents=True)
    image.touch()

    annotation = region_label_injection.RegionLabelBodyPartDetails(tmp_path)

    assert annotation.plan_dataset() == []
    assert "WARNING: no segmentation found" in capsys.readouterr().out
