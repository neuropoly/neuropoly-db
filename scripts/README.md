### Labels step-by-step guide

This guide takes you from a downloaded BIDS dataset to sidecars annotated with `BodyPartDetails`. For the processing details and limitations, see the [technical reference](../docs/npdb/region_labeling.md).

#### Labels prerequisites

Run the commands below with `uv` and the project's Python environment, which must include `nibabel` and `numpy`. The optional `--run-discslabel-inference` mode also requires the `discslabel_inference` executable in that environment or on `PATH`.

> [!WARNING]
> The script rewrites the `.json` sidecars of the dataset. Work on a copy, or make sure you can revert the changes (for a git repository, `git diff` shows exactly what changed and `git restore` undoes it).

The dataset must follow this layout:

```
<dataset>/
├── sub-01/anat/sub-01_T2w.nii.gz
├── sub-01/anat/sub-01_T2w.json
└── derivatives/labels/sub-01/anat/sub-01_T2w_label-spine_dseg.nii.gz
```

The segmentation name is the image name followed by `_label-spine_dseg`. Images whose name contains `dseg` are skipped. Subject folders are read directly under `sub-*/anat/`; session folders (`ses-*`) are not supported.

#### Step 1: Check the dataset layout

```bash
ls path/to/dataset
ls path/to/dataset/derivatives/labels | head
```

You should see the `sub-*` folders and, under `derivatives/labels`, one folder per subject.

#### Step 2: Check that every image has a segmentation

```bash
# number of images
find path/to/dataset -path '*/sub-*/anat/*.nii.gz' -not -path '*/derivatives/*' -not -name '*dseg*' | wc -l

# number of segmentations
find path/to/dataset/derivatives/labels -name '*_label-spine_dseg.nii.gz' | wc -l
```

The counts are a quick sanity check, but matching counts do not guarantee that each image has its corresponding segmentation: the script pairs files by their exact names. If a matching segmentation is missing, either provide one or use `--run-discslabel-inference` in step 3. This runs disc-label inference to derive vertebral coverage; it does not produce a full vertebral segmentation.

#### Step 3: Run the script

```bash
uv run python scripts/region_label_injection.py path/to/dataset
```

With missing segmentations:

```bash
uv run python scripts/region_label_injection.py path/to/dataset --run-discslabel-inference
```

With a custom label map (see [Label map format](#labels-label-map-format)):

```bash
uv run python scripts/region_label_injection.py path/to/dataset --label-map my_label_map.json
```

#### Step 4: Answer the prompts, if any

When an existing `BodyPartDetails` differs from the computed value, a valid existing value is reported but left unchanged. A non-conforming value triggers a prompt to append, overwrite, or keep it; pressing Enter selects `append`. See [existing-field handling](../docs/npdb/region_labeling.md#labels-existing-field-handling) for details.

#### Step 5: Check the result

```bash
grep -rh '"BodyPartDetails"' --include='*.json' path/to/dataset | sort | uniq -c
```

The command lists each value and how many sidecars carry it. Computed values normally follow the convention, for example `C1,C2,C3` (no spaces, increasing order). If you append to an existing non-conforming value, its original text is retained as a prefix, so the resulting value may not follow the convention. For a git repository, `git diff --stat` shows the sidecars that changed.

### Labels usage

```bash
uv run python scripts/region_label_injection.py <dataset_path> [options]
```

| Argument | Description | Default |
|---|---|---|
| `dataset_path` | Path to a locally downloaded BIDS dataset | required |
| `--run-discslabel-inference` | Infer vertebral coverage for images without a matching segmentation, then annotate their sidecars. This is not a full segmentation pipeline. | off |
| `--label-map FILE` (also `--label_map`) | JSON file mapping existing segmentation label numbers to names, replacing the default map | TotalSpineSeg label map |

#### Labels label map format

The default map is the [TotalSpineSeg label map](https://github.com/neuropoly/totalspineseg/blob/main/totalspineseg/resources/labels_maps/tss_map.json), and it is used when datasets already contains a segmentation. If a dataset contains a segmentation but with a label map that differs from the one of totalspineseg, then you can provide it via the `--label-map` argument. A custom map is a JSON object whose keys are label numbers (as strings) and whose values are names, for instance:

```json
{
    "1": "C0", "2": "C1", "3": "C2", "4": "C3", 
    "5": "C4", "6": "C5", "7": "C6", "8": "C7"
}
```

An entry counts as a vertebra when its name starts with an uppercase `C`, `T`, `L` or `S`, contains no `-` (intervertebral discs are ignored) and is neither `SC` nor `CSF`. A custom map replaces the default map entirely.