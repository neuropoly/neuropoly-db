# NEUROPOLY DATABASE EXPLORATION AND STANDARDIZATION TOOLS

This repository hosts a collection of tools to interact with **metadata contained in the several NEUROPOLY databases**.

- Streamlined setup of [NeuroBagel](https://neurobagel.org) nodes
- Parsing and standardization of [BIDS](https://bids.neuroimaging.io) datasets
- Automatic conversion of BIDS datasets to [NeuroBagel](https://neurobagel.org)
- Automated download from [NeuroBagel](https://neurobagel.org) queries
  - Support `http(s)`, `git` and `git-annex` protocols

## Contents

- [`npdb` command line tool](#npdb-command-line-tool)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Usage guides](#usage-guides)
  - [Commands](#commands)
  - [Developer guide](#developer-guide)
    - [Developer installation](#developer-installation)
    - [Components](#components)

## `npdb` command line tool

The **N**euro**P**oly **D**atabase **B**rowser is a python command line tool that **simplifies interaction** with the many databases and **hosting technologies** ([NeuroGitea](https://data.neuro.polymtl.ca), [NeuroBagel](https://neurobagel.org), etc.) used at NeuroPoly and their associated **data standards** ([DICOM](https://www.dicomstandard.org), [Nifti](https://nifti.nimh.nih.gov), [BIDS](https://bids.neuroimaging.io/index.html), etc.). It offers, among others, the following functionalities :

- [Standardization of BIDS datasets](#npdb-standardize-bids-options-bids_dir) to a common NeuroPoly vocabulary and structure.
- [Download of datasets from NeuroGitea](#npdb-download-options-query-resultstsv) using NeuroBagel queries.
- [Conversion of local BIDS datasets — or datasets fetched from NeuroGitea/Forgejo — to NeuroBagel](#npdb-convert-bagel-local-options-input_dir-online_url-output) format for ingestion in a NeuroBagel graph database.

All `npdb` commands are **interactive by default** and require user input to proceed. However, most of them also offer **assisted** and **automated** modes to reduce (even replace) user interaction and speed up the process. Refer to the [commands descriptions](#commands) below for more details.

> [!IMPORTANT]
> **New users are strongly encouraged to read the [usage guides](#usage-guides) before using the CLI.**

### Prerequisites

- Install [Python 3.12+](https://www.python.org/downloads/)
- Install [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Install [git-annex](https://git-annex.branchable.com/install/)

### Installation

> [!IMPORTANT]
> **To use the `download` functionalities, you'll need to query from the [NeuroPoly Neurobagel Node](https://data.neuro.polymtl.ca/bagel), accessible on-premises or via the VPN**.

0. If not done already, **clone or download this repository** to your local machine. Then, **open a terminal** and navigate to its root.

   ```bash
   git clone https://github.com/neuropoly/neuropoly-db.git
   cd neuropoly-db/
   ``` 

1. Create a **new virtual environment** locally to host the CLI dependencies and libraries :

   ```bash
   uv venv .venv
   ```

   Answer `yes` if you see : **`A virtual environment already exists at .venv. Do you want to replace it?`**

2. **Synchronize the virtual environment** with the CLI dependencies :

   ```bash
   uv sync --active
   ```

3. (Recommended) If you intend on using the **assisted or automated modes** for BIDS standardization and conversion to NeuroBagel (see commands below), you need to **install additional dependencies**. Run the following commands to install them :

    ```bash
    uv sync --active --quiet --extra annotation-automation
    uv run playwright install --with-deps chromium
    ```

### Usage guides

[This guide](./docs/npdb/download/guides/neurobagel_query.md) explains how to :
  
- **query datasets** using the `NeuroBagel` web interface,
- **save the selected datasets** to file and interpret them,
- **download the data** from `NeuroGitea` using `npdb`

[This guide](./docs/npdb/ingestion.md) explains how to :

- **convert a local BIDS dataset** with `npdb convert bagel local` when the dataset is already on disk,
- **convert a NeuroGitea/Forgejo-hosted dataset** with `npdb convert bagel gitea` when the dataset must be fetched from a forge first,
- **continue to the annotation and standardization modes** used by both workflows.

[This guide](./docs/npdb/region_labeling/guides/label_spine.md) explains how to : 

- extract **vertebrae labels** (`C1` `C2`, ..., `T1`, `T2`, ...) from a **vertebra levels segmentation** or a **discs segmentation**
- **write those information in the BIDS dataset**, specifically the `BodyPartDetails` field of each image sidecar (a small file that sits next to a data file and describes it)

### Commands

#### `npdb standardize bids [options] <bids_dir>`

##### [🢖 Standardization options and customization](./docs/npdb/standardize/bids/extended.md)

![Standardize BIDS datasets](./docs/assets/npdb/npdb_standardize_bids.png)

#### `npdb download [options] <query-results.tsv>`

##### [🢖 **Guide**: download from NeuroBagel queries](./docs/npdb/download/guides/neurobagel_query.md)

![Download datasets from NeuroBagel](./docs/assets/npdb/npdb_download.png)

#### `npdb convert bagel local [options] <input_dir> <online_url> <output>`

![Local BIDS to NeuroBagel](./docs/assets/npdb/npdb_convert_bagel_local.png)

##### [🢖 **Guide**: ingest a local dataset into NeuroBagel](./docs/npdb/ingestion.md#local-bids-datasets-default-when-the-dataset-is-already-on-disk)

#### `npdb convert bagel gitea [options] <dataset> <output>`

![NeuroGitea or Forgejo to NeuroBagel](./docs/assets/npdb/npdb_convert_bagel_gitea.png)

##### [🢖 **Guide**: ingest a NeuroGitea/Forgejo dataset into NeuroBagel](./docs/npdb/ingestion.md#datasets-hosted-on-neurogiteaforgejo)

##### Which command should I use?

- Use `npdb convert bagel local` when the dataset is **already available locally**.
- Use `npdb convert bagel gitea` when the dataset must be **resolved from NeuroGitea/Forgejo**.

##### [🢖 Annotation and standardization modes](./docs/npdb/gitea2bagel/extended.md)

### Developer guide

#### Developer installation

First, run the [installation procedure above](#installation). Then, install the full development environment using :

```bash
uv sync --active --quiet --all-extras
```

#### Components

- **Database exploration**
  
  Complete and structured deployment of a local [NeuroBagel](https://github.com/neurobagel) node, extended with NeuroPoly-specific imaging modality vocabulary :

  - [NeuroBagel deployment](./docs/neurobagel/install.md)
  - [NeuroBagel extensions](./docs/neurobagel/extensions.md)
  - [NeuroBagel management](./docs/neurobagel/manage.md)

- **Database ingestion**

  A set of command line tools (under `npdb`) to ingest local or NeuroGitea/Forgejo-hosted BIDS datasets into a local _NeuroBagel_ node:

  - [Local and NeuroGitea/Forgejo database ingestion](./docs/npdb/ingestion.md)

- **Metadata standardization**
  
  A set of command line tools (under `npdb standardize`) to manipulate common standards (e.g. BIDS, Bagel).

  - [BIDS datasets standardization](./docs/npdb/standardization.md)
