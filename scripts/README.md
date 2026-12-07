# `npdb download`validation script user guide

This guide is intended for developers who use or contribute to `npdb download`, the tool for retrieving and downloading BIDS datasets from a Neurobagel server (such as the NeuroPoly Neurobagel node). It presents a validation script that checks whether a download is complete and matches the original dataset, and explains how to run it. Use it after modifying the tool, or at any time when you wish to ensure that a download has gone as expected. To find out more about `npdb download` or the technical specifications of this script, see [this documentation](../docs/npdb/download/validation.md/#validation-requirements).

```mermaid
flowchart TD
    A["Search the database, as in the web interface"] --> B["Save the search results as a table"]
    B --> C["Download the matching data with npdb download"]
    C --> D["Check that the downloaded data matches the table"]
```

#### Validation prerequisites

> [!IMPORTANT]
> You need to be on-premises at the lab or behind the VPN, and to set up your [NeuroGitea](https://data.neuro.polymtl.ca) account for automated access, following [these instructions](../docs/neurogitea/account.md#neurogitea-account-setup).

This guide assume every installation requirement are already satisfied. To verify this, you can run the following command:

```bash
curl --version
uv --version
uv run python --version
uv run npdb --help
```

If this runs without error, you're all good ! Else for the environment configuration, please refer to [this documentation](../docs/npdb/install.md)

#### Step 1: Define your cohort and run the query

You have two possibilities:

##### Step 1a: query Neurobagel via the CLI

Use the query script `scripts/query_neurobagel.sh` to download a TSV query result from Neurobagel via the command line (this will not download the datasets returned by the query):

``` bash
scripts/query_neurobagel.sh [options]
```

The table below presents the options available to run the query, using for example an age range or sex.

| Filter | Option | Example |
|---|---|---|
| Sex | `--sex M`, `--sex F` or `--sex O` | `--sex F` |
| Minimum age (years, decimal values are accepted) | `--min-age` | `--min-age 18` |
| Maximum age (years, decimal values are accepted) | `--max-age` | `--max-age 30` |
| Neurobagel API url | `--api-url` | `--api-url "https://query.neurobagel.org/" |
| Output query results (TSV file), default: `query_results.tsv` | `--output` | `--output query-results.tsv` |
| Graph (or node name) | `--graph` | `--graph NeuroPoly` |

For example:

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

Refers to this [documentation](../docs/npdb/download/guides/neurobagel_query.md) to get a guide on how to query Neurobagel using the web interface.

Then once your query done, you can download the `.tsv` file of the dataset of interest and go to the next step.

##### Recommendations
- When using a federation API (`--api-url`), always define a `--graph` to explore, else the query targets all dataset available in public nodes as well and takes a long time.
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

Use the validation script `scripts/validate_neurobagel_download.py` with your TSV query result from step 1 to download the data and validate it. You must provide the query results (tsv file) you got at step 1:

```bash
uv run python scripts/validate_neurobagel_download.py [options]
```

Here is the list of useful options for this step:

| Option | Mandatory ? | Description |
|---|---|---|
| `--query-tsv` | Yes | Provide the path to your query results (must be a TSV file, obtained at [step 1](#step-1-define-your-cohort-and-run-the-query)) |
| `--output-dir` | Yes | Provide the directory where the datasets will be downloaded. Please provide an empty directory for each run, else validation will fail because of unexpected data (`Unexpected subjects` errors) |
| `--no-verify-ssl` | No | Sometimes necessary, especially when the datasets you're about to download are hosted on NeuroData. For more details about this option, please refer to [this documentation](../docs/npdb/download/extended.md) | 

For example:

```bash
uv run python scripts/validate_neurobagel_download.py \
  --query-tsv query-results.tsv \
  --output-dir downloads \
```

The script prints each command it runs (lines starting with `+`), including `uv run npdb download ...`, then runs the validation.

#### Step 4: Read the verdict

- `DOWNLOAD VALIDATION OK: <n> subject(s), <m> dataset(s)`: every expected subject is on disk and sex and age match. You are done.
- `DOWNLOAD VALIDATION FAILED`: each following line starting with `-` is one error. See the [troubleshooting table](#validation-troubleshooting) in the technical documentation for the usual causes.

 Validate again without downloading

> [!NOTE] 
> If any validation failed, after fixing a problem by hand (for instance re-downloading one dataset), re-run only the validation (using the argument `--skip-download`):
> ```bash
> uv run python scripts/validate_neurobagel_download.py \
>  --query-tsv query-results.tsv \
>  --output-dir downloads \
>  --skip-download
> ```