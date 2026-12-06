# Labels step-by-step guide

This guide is intended for users who wish to include labels in spine BIDS datasets indicating the vertebral coverage of the images. The labels will be generated in the ‘BodyPartDetails’ field of the sidecar files associated with each image. For the convention used, please refer to this [document](../bodypartdetails_establishement.md). 

This documentation is a user guide that will take you from a locally downloaded BIDS dataset to sidecars annotated with `BodyPartDetails`. For the developpers interested in the processing details and limitations of the code, see the [technical reference](../extended.md). The overall labeling pipeline can be summarized as following:

``` mermaid
flowchart TD
    A["INPUT: BIDS Spine Image Dataset"] --> B{"Query: Is segmentation available for each image?"}
    B -- No --> C["Call to discs-labeling-multicontrasts"]
    B -- Yes --> D["Extraction of labels and annotation of BodyPartDetails"]
    C --> D

    linkStyle 1 stroke:#d64545,color:#d64545
    linkStyle 2 stroke:#3d7a1f,color:#3d7a1f
```

#### Labels prerequisites

##### Environment configuration

This guide assume every installation requirement are satisfied. To verify this, you can run the following command:

```
uv --version
uv run python --version
uv run npdb --help
uv run discslabel_inference --help # only for region labeling script
```

If this runs without error, you're all good ! Else for the environment configuration, please refer to [this documentation](../extended.md/#environment-configuration).

> [!WARNING]
> The script rewrites the `.json` sidecars of the dataset. Work on a copy, or make sure you can revert the changes (for a git repository, `git diff` shows exactly what changed and `git restore` undoes it).

##### Dataset structure

The dataset must be a BIDS spine dataset, follow this layout:

```
<dataset>/
├── sub-01/anat/sub-01_[...].nii.gz
├── sub-01/anat/sub-01_[...].json
└── derivatives/labels/sub-01/anat/..
```

#### Step 1: Check the dataset layout

```bash
ls path/to/dataset
ls path/to/dataset/derivatives/labels | head
```

You should see the `sub-*` folders and, under `derivatives/labels`, and see one folder per subject. The layout must follow the structure explained [above](#dataset-structure).

#### Step 2: Check that every image has a segmentation

```bash
# number of images
find path/to/dataset -path '*/sub-*/anat/*.nii.gz' -not -path '*/derivatives/*' -not -name '*dseg*' | wc -l

# number of segmentations
find path/to/dataset/derivatives/labels -name '*_label-spine_dseg.nii.gz' | wc -l
```

The counts are a quick sanity check, but matching counts do not guarantee that each image has its corresponding segmentation: the script pairs files by their exact names. If a matching segmentation is missing, either provide one or use `--run-discslabel-inference` in step 3. This runs disc-label inference to derive vertebral coverage; it does not produce a full vertebral segmentation.

#### Step 3: Run the script

Run the following command, with different options depending on your needs:

```bash
uv run python scripts/region_label_injection.py <dataset_path> [options]
```

| Argument | Description | Default |
|---|---|---|
| `dataset_path` | Path to your locally downloaded BIDS spine dataset | required |
| `--run-discslabel-inference` | Infer vertebral coverage for images without a matching segmentation, then annotate their sidecars. This is not a full segmentation pipeline. If your dataset don't have a segmentation, you will need to turn this option on | off |
| `--label-map <custom_label_map.json>` (also `--label_map`) | JSON file mapping existing segmentation label numbers to names, replacing the default map | TotalSpineSeg label map |

##### Answer the prompts, if any

When an existing `BodyPartDetails` differs from the computed value, a valid existing value is reported but left unchanged. A non-conforming value triggers a prompt to append, overwrite, or keep it. Pressing Enter selects `append`. The detailled handling of such situation is explained in the developper doc: cf. [existing-field handling](../extended.md/#labels-existing-field-handling) for details.

#### Step 4: Check the result

```bash
grep -rh '"BodyPartDetails"' --include='*.json' path/to/dataset | sort | uniq -c
```

The command lists each `BodyPartDetails` value and how many sidecars carry it. Computed values normally follow the convention, for example `C1,C2,C3` (no spaces, increasing order). If you append to an existing non-conforming value, its original text is retained as a prefix, so the resulting value may not follow the convention. For a git repository, `git diff --stat` shows the sidecars that changed.

#### Labels label map format

The default map is the [TotalSpineSeg label map](https://github.com/neuropoly/totalspineseg/blob/main/totalspineseg/resources/labels_maps/tss_map.json), and it is used when datasets already contains a segmentation. If a dataset contains a segmentation but with a label map that differs from the one of totalspineseg, then you can provide it via the `--label-map` argument. A custom map is a JSON object whose keys are label numbers (as strings) and whose values are names, for instance:

```json
{
    "1": "C0", "2": "C1", "3": "C2", "4": "C3", 
    "5": "C4", "6": "C5", "7": "C6", "8": "C7"
}
```

An entry counts as a vertebra when its name starts with an uppercase `C`, `T`, `L` or `S`, contains no `-` (intervertebral discs are ignored) and is neither `SC` nor `CSF`. A custom map replaces the default map entirely.