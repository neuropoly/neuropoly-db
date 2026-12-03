# NeuroPoly-DB scripts

Helper scripts of the NeuroPoly database tools. Each script (or group of scripts) has its own section below.

| Section | Scripts | Purpose |
|---|---|---|
| [npdb download validation](#npdb-downloadvalidation-script-step-by-step-guide) | `query_neurobagel.sh`, `validate_neurobagel_download.py` | Query Neurobagel, run `npdb download`, and check that the downloaded data matches the query |
| [Region labeling](#labels-step-by-step-guide) | `region_label_injection.py` | Read segmentation, and format the `BodyPartDetails` field in the sidecars. If no segmentation is available, calls the [`discslabel_inference`](https://github.com/ivadomed/discs-labeling-multicontrast) CLI to generate the discs labels |
| [Testing pipeline](#how-to-test)| Both scripts above | Get a step by step guided pipeline to test both scripts |

---


## `npdb download`validation script step-by-step guide

This guide takes you from an empty terminal to a downloaded and validated cohort using Neurobagel, `npdb` and the `validate_neurobagel_download.py` script.

#### Validation prerequisites

> [!IMPORTANT]
> You need to be on-premises at the lab or behind the VPN, and to set up your [NeuroGitea](https://data.neuro.polymtl.ca) account for automated access, following [these instructions](../docs/neurogitea/account.md#neurogitea-account-setup).

Check that the tools are available, from the root of the repository:

```bash
curl --version
uv --version
uv run python --version
uv run npdb --help
```

All four commands must print something without error. Refer to the [installation documentation](../docs/npdb/install.md) if any command fails.

#### Step 1: Define your cohort and run the query

You have two possibilities:

##### Step 1a: query Neurobagel via the CLI

Use the query script `scripts/query_neurobagel.sh` to download a TSV query result from Neurobagel via the command line. The table below presents the filters available to subset the result, using for example an age range or sex.

| Filter | Option | Example |
|---|---|---|
| Sex | `--sex M`, `--sex F` or `--sex O` | `--sex F` |
| Minimum age (years, decimal values are accepted) | `--min-age` | `--min-age 18` |
| Maximum age (years, decimal values are accepted) | `--max-age` | `--max-age 30` |
| Graph (or node name) | `--graph` | `--graph NeuroPoly` |

Run the query first, without downloading anything, for example:

```bash
scripts/query_neurobagel.sh \
  --sex F --min-age 18 --max-age 30 \
  --output query-results.tsv
```

Expected last line:

```
Wrote <n> subject/session row(s) to query-results.tsv
```

If `<n>` is 0, loosen the filters before going further.

##### Step 1b: query Neurobagel via the web interface

Refers to the [existing documentation](https://neurobagel.org/user_guide/query_tool/) to get a guide on how to query Neurobagel via the web interface.

Then once your query done, you can download the `.tsv` file of the dataset of interest and go to the next step.

##### Recommendations
- When using a federation API, always define a `--graph` to explore, else the query targets all dataset available in public nodes as well and takes a long time.
- For the sex, `M` is for "male", `F` is for "female" and `O` is for "other".
- Maximum and minimum age are in years and decimal values are accepted (eg. 17.75 is valid for 17 years and 9 months). 
- Do not use step 1a for the NeuroPoly node until command-line OAuth support is available. Use the [NeuroPoly web interface](https://data.neuro.polymtl.ca/bagel/?node=NeuroPoly) (you must be connected on the VPN) to export the TSV (refers to the step 1b), then continue at [Step 2](#step-2-inspect-the-result).

#### Step 2: Inspect the result

```bash
head -n 5 query-results.tsv
cut -f1 query-results.tsv | tail -n +2 | sort -u
```

The second command lists the datasets that will be downloaded. Check that the list and the number of rows match your expectations, since the download size depends on them. The columns are described in [Query output columns](#query-output-columns).

#### Step 3: Download and validate

Use the validation script `scripts/validate_neurobagel_download.py` with your TSV query result from step 1 to download the data and validate it:

```bash
uv run python scripts/validate_neurobagel_download.py \
  --query-tsv query-results.tsv \
  --output-dir downloads \
```

The script prints each command it runs (lines starting with `+`), including `uv run npdb download ...`, then runs the validation.
Use a new, empty `--output-dir` for each run. Data left from a previous run triggers `Unexpected subjects` errors.

#### Step 4: Read the verdict

- `DOWNLOAD VALIDATION OK: <n> subject(s), <m> dataset(s)`: every expected subject is on disk and sex and age match. You are done.
- `DOWNLOAD VALIDATION FAILED`: each following line starting with `-` is one error. See the [troubleshooting table](#validation-troubleshooting) for the usual causes.

#### Step 5: Validate again without downloading

After fixing a problem by hand (for instance re-downloading one dataset), re-run only the validation:

```bash
uv run python scripts/validate_neurobagel_download.py \
  --query-tsv query-results.tsv \
  --output-dir downloads \
  --skip-download
```


## Labels step-by-step guide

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

## How to test

### Testing prerequisites

To test both scripts, please do the following tasks on your computer before:

- If this is not already done, clone the [neuropoly-db](https://github.com/neuropoly/neuropoly-db) repository and configure an uv environment as explained in the repository main [documentation](https://github.com/neuropoly/neuropoly-db/blob/main/README.md). 
- Make sure to have Python 3.12+ and `curl` installed in this environment. `curl` is only necessary for the download validation script 
- If you test the region labeling script, in this `uv` environment, install the `discslabel_inference` executable/CLI by following the steps detailed in the repository [documentation](https://github.com/ivadomed/discs-labeling-multicontrast/blob/main/README.md) (you can skip this installation if you are only testing the download validation script)
- You can check that everything is well installed by running the following command in the terminal at the repository root (if they run without error you’re all good): 
```
uv --version
uv run python --version
uv run npdb --help
curl --version # only for the download validation script
uv run discslabel_inference --help # only for region labeling script
```
- Download two spine MRI BIDS datasets, they will be used to test the region labeling script (you can skip this step if you only test the download validation script):
   - [whole-spine](https://openneuro.org/datasets/ds005616/versions/1.1.2/download) (because it already contains a segmentation so it covers this case) , make sure to have enough space on your SSD, the dataset is 10GB large
   - another random dataset that doesn’t have a segmentation (for example [this one](https://openneuro.org/datasets/ds007067/versions/4.0.0/download#), that takes ~4GB and contains no segmentation, so it covers our second case). Before downloading datasets, please make sure they follow the [correct structure](https://github.com/neuropoly/neuropoly-db/tree/main/scripts#labels-step-by-step-guide).
- Place yourself into this branch (`mp-fixing-documentation`) which is primarily made for the doc fixings

### Testing step-by-step pipeline: `npdb download` validation script

Before testing, make sure you have followed every [requirement step](#testing-prerequisites).

For this, you can follow the [5 steps](#npdb-downloadvalidation-script-step-by-step-guide) detailled above: they will guide you through the validation pipeline.

<a href="images/npdb-download-validation-pipeline.png"><img src="images/npdb-download-validation-pipeline.png" alt="Diagram of the NeuroBagel download validation pipeline" width="100%"></a>

### Testing step-by-step pipeline: region labeling script

Before testing, make sure you have followed every [requirement step](#testing-prerequisites) that are necessary for this script. 

To test the script, you can follow the [5 steps](#labels-step-by-step-guide) detailled above. [Step 5](#step-5-check-the-result) will be the validation step to check that your tests passed. 

<a href="images/region-labeling-pipeline.png"><img src="images/region-labeling-pipeline.png" alt="Diagram of the region labeling pipeline" width="100%"></a>