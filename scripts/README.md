# NeuroPoly-DB scripts

Helper scripts of the NeuroPoly database tools. Each script (or group of scripts) has its own section below.

| Section | Scripts | Purpose |
|---|---|---|
| [npdb download validation](#npdb-downloadvalidation-script-step-by-step-guide) | `query_neurobagel.sh`, `validate_neurobagel_download.py` | Query Neurobagel, run `npdb download`, and check that the downloaded data matches the query |
| [Region labeling](#labels-step-by-step-guide) | `region_label_injection.py` | Read segmentation, and format the `BodyPartDetails` field in the sidecars. If no segmentation is available, calls the [`discslabel_inference`](https://github.com/ivadomed/discs-labeling-multicontrast) CLI to generate the discs labels |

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
