# `npdb download` validation

This documentation is intended for developers who wish to obtain technical specifications for the `npdb download` validation script, including [installation requirements](#validation-requirements), the validation procedure, etc. For a comprehensive user guide, please refer to [this](../../../scripts/README.md) documentation.

These scripts query the Neurobagel API from query filters (for the moment sex and age) on a given Neurobagel node, then call `npdb download` to download locally these datasets and finally checks that the downloaded data match the query results. 

| Script | Role |
|---|---|
| `query_neurobagel.sh` | Queries a Neurobagel API and writes the matching subjects/sessions to a TSV |
| `validate_neurobagel_download.py` | Runs the whole pipeline: query, `npdb download`, then compares the downloaded data with the TSV |

### Validation pipeline

```
Neurobagel API ──(query_neurobagel.sh)──> neurobagel-query.tsv
                                              │
                                    npdb download (via uv)
                                              │
                                              ▼
                                   downloads/<DatasetName>/...
                                              │
                          validate_download() compares TSV vs. disk
                                              │
                                    exit 0 (OK) / exit 1 (FAILED)
```

``` mermaid
flowchart TD
    subgraph G[" "]
        A["API call (get a json file)"] --> B["Convert this json file into a tsv (same format as the tsv returned by the NB query tool web interface)"]
    end
    B --> C["Send this TSV file to npdb download, which downloads the records from the dataset that meet our search criteria"]
    C --> D["Validation of downloaded data by comparing it with the TSV file"]
```

### Validation requirements

Follow the [general repository instructions](../../../README.md) to configure the `uv` environment.

Then, the following requirements are necessary:
- `bash`, `curl`, `python3` (3.9+), `npdb`
- VPN (or on-premises access) and a configured NeuroGitea account, see the [prerequisites](../../../README.md/#prerequisites)

You can verify if you have these requirements already satisfied by running this command in your terminal:
```bash
uv --version
uv run python --version
uv run npdb --help
uv run curl --version
```

If all these commands run without any errors, everything is fine. Otherwise, for any missing installations, please follow the instructions below:

- to install `uv`, please refers to [this documentation](https://docs.astral.sh/uv/getting-started/installation/)
- to install `python`, run this command in your `uv` environment: `uv pip install python`
- to install `npdb`, please refer to the [repository main documentation](../../../README.md)
- `curl` should be already installed on macOS and Windows 10/11, on Debian or Ubuntu (Linux), run `sudo apt install curl`

Both scripts must stay in the same directory: the validator locates `query_neurobagel.sh` next to itself.

> [!NOTE]
> The NeuroPoly NeuroBagel node is available through
> `https://data.neuro.polymtl.ca/bagel/?node=NeuroPoly`. It cannot currently be
> queried with these command-line scripts because it requires GitHub OAuth and
> the scripts do not yet support authenticated API requests. Run the query in
> the web interface, export its TSV, then pass it to the validator with
> `--query-tsv`.

> [!WARNING]
> Until command-line access to the NeuroPoly node is implemented, **do not run
> the validator without `--query-tsv`**. It falls back to the public API, whose
> results can cover a much larger cohort and trigger a long, unintended
> download. Export a deliberately scoped cohort from the NeuroPoly web
> interface first.

### Validation quick start

Export a scoped query TSV from the Neurobagel query tool web interface (see [tutorial](../download/guides/neurobagel_query.md)), then download and validate it at the repository root:

```bash
uv run python scripts/validate_neurobagel_download.py \
  --query-tsv path/to/neurobagel-query.tsv \
  --output-dir downloads \
```

Success ends with:

```
DOWNLOAD VALIDATION OK: <n> subject(s), <m> dataset(s)
```

Failure prints `DOWNLOAD VALIDATION FAILED` followed by one line per error and exits with code 1.

The command with the whole pipeline in one step is not available for the NeuroPoly node yet: it would query the
public API instead of the GitHub-OAuth-protected NeuroPoly node, potentially
producing a very large download. Use the `--query-tsv` workflow above until
command-line OAuth support is implemented.

### `query_neurobagel.sh`

Sends `POST` requests to `<api-url>/datasets` and `<api-url>/subjects` with the same query body, then merges both answers into one TSV (one row per subject/session).

#### Query usage

```bash
scripts/query_neurobagel.sh [options]
```

| Option | Description | Default |
|---|---|---|
| `--api-url URL` | Neurobagel node or federation API base URL | `$NB_API_URL`, else `https://api.neurobagel.org` |
| `--graph NAME` | Query only the node with this name (must match a `NodeName` returned by `<api-url>/nodes`) | all nodes |
| `--sex M\|F\|O\|TERM` | `M`, `F`, `O` are mapped to SNOMED codes (below). Any other value is sent as is | none |
| `--min-age YEARS` | Minimum age in years, fractional values allowed (e.g. `19.5`) | none |
| `--max-age YEARS` | Maximum age in years, fractional values allowed | none |
| `--output FILE` | Output TSV | `query-results.tsv` |
| `-h`, `--help` | Show help | |

Sex mapping:

| Input | Sent to the API |
|---|---|
| `M` / `m` | `snomed:248153007` |
| `F` / `f` | `snomed:248152002` |
| `O` / `o` | `snomed:32570681000036106` |

#### Query behavior to know

- With no filter and no `--graph`, the script asks for confirmation (`[Y/n]`) before querying every dataset, because this takes a long time and a lot of disk space. Without a terminal to answer, the script exits with code 1
- `--min-age` must be a finite, non-negative number and cannot exceed `--max-age`
- If `--graph` does not match any node, the error lists the available names
- Requests retry up to 3 times, with a 120 s limit for `/datasets` and 300 s for `/subjects`
- Temporary files live in a `mktemp` directory removed on exit

#### Query output columns

`DatasetName`, `RepositoryURL`, `NumMatchingSubjects`, `SubjectID`, `SessionID`, `ImagingSessionPath`, `SessionType`, `NumMatchingPhenotypicSessions`, `NumMatchingImagingSessions`, `Age`, `Sex`, `Diagnosis`, `Assessment`, `SessionImagingModalities`, `SessionCompletedPipelines`, `DatasetImagingModalities`, `DatasetPipelines`, `AccessLink`

List-like fields (`Diagnosis`, `Assessment`, `SessionImagingModalities`) are joined with `;`. Pipeline fields are JSON strings. When the API returns no name for a dataset, `DatasetName` falls back to the dataset UUID.

#### Query examples

```bash
# women aged 18 to 30, default API
scripts/query_neurobagel.sh --sex F --min-age 18 --max-age 30 --output women.tsv

# one node of a federation API
scripts/query_neurobagel.sh --api-url https://federation.example.org --graph "My Node"
```

### `validate_neurobagel_download.py`

#### Validator usage

```bash
python3 scripts/validate_neurobagel_download.py [options]
```

| Option | Description | Default |
|---|---|---|
| `--api-url URL` | Forwarded to `query_neurobagel.sh` | script default |
| `--sex`, `--min-age`, `--max-age` | Query filters, forwarded to `query_neurobagel.sh` | none |
| `--query-tsv PATH` | Use an existing query TSV and skip the API query | none |
| `--output-dir DIR` | Directory for the query TSV (`neurobagel-query.tsv`) and the downloaded datasets | `downloads` |
| `--skip-download` | Skip `npdb download` and validate what is already in `--output-dir` | off |

The validator does not forward `--graph`. To restrict the query to one node, run `query_neurobagel.sh --graph ...` yourself and pass the result with `--query-tsv`.

#### Validator common workflows

```bash
# re-validate an existing download without downloading again
python3 scripts/validate_neurobagel_download.py \
  --query-tsv downloads/neurobagel-query.tsv --skip-download --output-dir downloads

# validate a hand-made or previously saved TSV, with a fresh download
python3 scripts/validate_neurobagel_download.py \
  --query-tsv my-query.tsv --output-dir downloads
```

#### Validator exit codes

| Code | Meaning |
|---|---|
| `0` | Validation passed |
| `1` | Query failed, `npdb download` failed, or validation failed |

#### What is validated

`validate_download()` runs 7 steps and collects every error before reporting.

1. **TSV sanity**: the file has a header, at least one row, and the columns `DatasetName` and `SubjectID`.
2. **Expected values**: builds the expected subjects per dataset, plus expected sex and age per subject. Sex values are normalized (`M`, `male`, SNOMED code, or URL ending with the code, all become `male`).
3. **Downloaded data**: reads every `participants.tsv` under the output directory (subject column among `participant_id`, `subject_id`, `subjectid`, `sub_id`; age and sex columns found by name), and collects every `sub-*` directory.
4. **Global subject comparison**: every expected subject was downloaded (`Missing subjects`), and every downloaded subject was expected (`Unexpected subjects`).
5. **Per-dataset check**: `<output-dir>/<DatasetName>/` exists and contains each expected subject, either as a `sub-*` directory or as a row in that dataset's `participants.tsv`.
6. **Metadata**: sex must match exactly after normalization; age must match within 0.001 year. A mismatch or an unparsable age is an error.
7. **Verdict**: any error from steps 1 to 6 means failure.

#### Validation known limitations

- Only sex and age are compared. Diagnosis, assessments and imaging modalities are not checked
- A subject whose `participants.tsv` has no age or sex column skips that metadata check silently
- Subjects are matched by ID across all datasets. The same `SubjectID` in two datasets can hide a missing subject in one of them at step 4 (step 5 checks per dataset)
- Step 4 fails on subjects found in the output directory but absent from the TSV. Reusing an `--output-dir` that holds older downloads produces `Unexpected subjects`; use a clean directory
- Without filters, the query step waits for a `[Y/n]` answer, so a non-interactive run (CI, cron) needs at least one filter, or `--query-tsv`

#### Validation troubleshooting

| Symptom | Likely cause |
|---|---|
| `Neurobagel query failed` | API unreachable, wrong `--api-url`, or invalid filter value. Re-run `query_neurobagel.sh` alone to see the curl error |
| `npdb download failed` | Check that the VPN is active, the NeuroGitea account is set up, `uv` is installed, and `--no-verify-ssl` is passed (required for the NeuroGitea server) |
| `Missing dataset directory: X` | `npdb download` named the folder differently from `DatasetName` in the TSV |
| `Unexpected subjects: ...` | Output directory contains data from a previous run |
| `query TSV missing column(s)` | TSV was not produced by `query_neurobagel.sh`, or its header was edited |
