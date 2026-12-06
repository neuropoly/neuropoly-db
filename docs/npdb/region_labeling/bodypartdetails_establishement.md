# Convention and establishement for BodyPartDetails

This document sets out and explains the convention defined for the ‘BodyPartDetails’ field. It is intended specifically for users who wish to use the `region_label_injection.py` script, to understand how labels are generated and subsequently stored. 

In [this issue](https://github.com/neuropoly/neuropoly-db/issues/73), you will find the discussion on this convention, should you, for example, wish to raise an objection to it.

## The idea

Each MRI image comes with a small information sheet (called a json sidecar). In that sheet, a box named **BodyPartDetails** says which parts of the body appear in the image. In the BIDS standard, this is a permitted field for which the only constraint is that it must be a string. This documentation explains the convention decided to format this string.

## What it is for

It allows to quickly find in a large collection of images, all those that show the neck or the lower back, for example.

## How it is written

We list the visible vertebrae, **from head to feet**, separated by commas, with no spaces.

Example: `C2,C3,C4,C5,C6,C7,T1,T2`

Each code is a letter (the region) followed by a number (the vertebra):

| Letter | Region | Numbers |
|--------|--------|---------|
| C | Cervical | 1 to 7 |
| T | Thoracic | 1 to 12 |
| L | Lumbar | 1 to 5 |
| S | Sacrum | 1 to 5 |

The example above therefore describes an image that runs from the second cervical to the second thoracic vertebra.

## When a vertebra counts

When at least half of its body is visible in the image.

## Who fills in the sidecar

A dedicated [script](../../../scripts/region_label_injection.py) in this repository automates this process, either by identifying an existing segmentation within the dataset or by using a software tool called [`discs-labeling-multicontrast`](https://github.com/ivadomed/discs-labeling-multicontrast), which enables these labels to be identified. Once the labels for each image have been obtained, the script inserts them in the format defined above into the sidecar files of the corresponding images.

## Still to be decided

- **Brain and brainstem**: left out for now. We start with the spine, which is simpler, and avoid ambiguous codes (a "B" could mean "bowel")
- **Who filled in the box** (software or a person): the proposed route is the BIDS `GeneratedBy` field to describe the provenance of the label
- **Animals** (mice, for example): open question, for the moment the convention is focused on human spines