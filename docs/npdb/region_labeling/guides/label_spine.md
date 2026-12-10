# Labels step-by-step guide

This guide describes how to automatically label a BIDS datasets with spine related metadata to make them easily searchable in big database (eg. NeuroData or OpenNeuro). It is intended for users who wish to include labels in spine BIDS datasets indicating the vertebral coverage of the images. It shows how to:
- extract **vertebrae labels** (`C1` `C2`, ..., `T1`, `T2`, ...) from a **vertebra levels segmentation** or a **discs segmentation**
- write those information in the BIDS dataset, specifically the `BodyPartDetails` field of each image sidecar (a small file that sits next to a data file and describes it)

> [!TIP]
> The **vertebrae labels** convention used in this guide is described [here](../convention.md). 

The overall labeling pipeline can be summarized as following:

``` mermaid
flowchart LR
    A["INPUT: BIDS Spine Image Dataset"] --> B{"Query: Is segmentation available for each image?"}
    B -- No --> C["Call to `discs-labeling-multicontrasts`, a tool that retrieves the vertebra levels from an image"]
    B -- Yes --> D["Extraction of labels and annotation of BodyPartDetails"]
    C --> D

    linkStyle 1 stroke:#d64545,color:#d64545
    linkStyle 2 stroke:#3d7a1f,color:#3d7a1f
```

#### Labels prerequisites

##### Environment configuration

> [!IMPORTANT]
> This guide expect you have installed `npdb` in a `uv` environment, as described in [the main README](../../../../README.md#installation).
1. Open a terminal where you downloaded the `neuropoly-db` repository. 
2. Install `discslabel_inference` :
```
uv add https://github.com/ivadomed/discs-labeling-multicontrast.git
uv add torch==2.5.1 torchvision==0.20.1 torchaudio==2.5.1
```

To verify everything is well installed, you can run the following command:

```
uv --version
uv run python --version
uv run npdb --help
uv run discslabel_inference --help
```

If this runs without error, you're all good ! Else, please refer to [this documentation](../../../../README.md#installation) (main README).

> [!WARNING]
> The script rewrites the `.json` sidecars of the dataset. Work on a copy, or make sure you can revert the changes (for a git repository, `git diff` shows exactly what changed and `git restore` undoes it).

##### Dataset structure

The guide below can either:
- Use pre-computed vertebrae or discs segmentation in your BIDS dataset derivatives
- Compute discs segmentation automatically, if they are absent

In order for pre-computed segmentations to be recognized, your BIDS dataset must have the following structure:

```
<dataset>/
├── sub-01/anat/sub-01_[...].nii.gz
├── sub-01/anat/sub-01_[...].json
└── derivatives/labels/sub-01/anat/..
```

If you plan to use pre-computed segmentation that are part of your BIDS dataset, go through the validation below. Else, go to [labeling using discslabel_inference](#option-b-compute-labels-with-discslabel-inference). Validate the folder structure of your dataset using the commands below:

```bash
ls path/to/dataset
ls path/to/dataset/derivatives/labels | head
```

As presented above, you should see:
- `sub-*` folders at the root of your dataset, one for each subject
- `sub-*` folders under `derivatives/labels`, also one per subject

With `cd`, go to the root of your dataset, then validate the segmentation files are correctly named using the commands below:

```bash
# number of images
find . -path '*/sub-*/anat/*.nii.gz' -not -path '*/derivatives/*' -not -name '*dseg*' | wc -l

# number of segmentations
find derivatives/labels -name '*_label-spine_dseg.nii.gz' | wc -l
```

The automatic labeling script below only works on specific cases. To use pre-computed segmentations, validate that:
1. The first command outputs valid anatomical files (`T1w`, `T2w`, etc.).
2. The second commands outputs spine segmentations (suffixed `_label-spine_dseg`)
3. The files outputted in `(2)` have the same prefix as the anatomical files in `(1)`. Example:
 
   - Anatomical file: `sub-0123/sub-0123_T1w.nii.gz`
   - Segmentation file: `derivatives/labels/sub-0123/sub-0123_T1w_label-spine_dseg.nii.gz`

#### Option A: Use pre-computed segmentations

1. Open a terminal where you downloaded the `neuropoly-db` repository.
2. Create a labelmap file for the segmentation files in your dataset. That file must be a `json` file and associates voxel values in the segmentation file to vertebrae labels. Example:
   ```json
   {
       "1": "C1",
       "2": "C2",
       "3": "C3",
       ...
   }
   ``` 
3. Launch the label creation on your dataset, using your labelmap file:
   ```bash
   uv run python scripts/region_label_injection.py "<dataset_path>" --label-map <labelmap_path>
   ```
   >[!TIP]
   > This commands returns you the local path to your dataset: `find ~ -type d -name 'dataset_name' 2>/dev/null`

4. Answer the prompts if they appear. By default, the script won't replace the `BodyPartDetails` if it already exists with a value. It will instead ask you to **append** the value, **overwrite** the existing value, or reject the edition. 

#### Option B: Compute labels with `discslabel-inference`

1. Open a terminal where you downloaded the `neuropoly-db` repository.
 
2. Launch the label creation on your dataset, enabling label computing:
   ```
   uv run python scripts/region_label_injection.py <dataset_path> --run-discslabel-inference
   ```
   >[!TIP]
   > This commands returns you the local path to your dataset: `find ~ -type d -name 'dataset_name' 2>/dev/null`
3. Answer the prompts as they appear. By default, the script won't replace the `BodyPartDetails` if it already exists with a value. It will instead ask you to **append** the value, **overwrite** the existing value, or reject the edition.

#### Validate the new `BodyPartDetails` metadata

Run the command below, adjusting `path/to/dataset` for your BIDS dataset location:
```bash
grep -rh '"BodyPartDetails"' --include='*.json' path/to/dataset | sort | uniq -c
```

The command lists each `BodyPartDetails` value and how many sidecars carry it. If everything went well, you should see **comma-separated vertebrae levels** (aka `C1,C2,C3`). If you decided to **append** to an existing value when prompted, you should also see those in the output. If your dataset is a git repository, you can also use `git diff --stat` to shows the filenames of the sidecars that changed.

#### Labels label map format

The default map is the [TotalSpineSeg label map](https://github.com/neuropoly/totalspineseg/blob/main/totalspineseg/resources/labels_maps/tss_map.json), and it is used when datasets already contains a segmentation. If a dataset contains a segmentation but with a label map that differs from the one of totalspineseg, then you can provide it via the `--label-map` argument. A custom map is a JSON object whose keys are label numbers (as strings) and whose values are names, for instance:

```json
{
    "1": "C0", "2": "C1", "3": "C2", "4": "C3", 
    "5": "C4", "6": "C5", "7": "C6", "8": "C7"
}
```

An entry counts as a vertebra when its name starts with an uppercase `C`, `T`, `L` or `S`, contains no `-` (intervertebral discs are ignored) and is neither `SC` nor `CSF`. A custom map replaces the default map entirely.