# Sources

## Open Library catalogue

This is the only source in this version.

- Dataset: https://huggingface.co/datasets/open-index/open-library
- Terms, quoted from the dataset page: "Open Library data is released under CC0 1.0 (Public Domain Dedication). You are free to use it for any purpose, commercial or non-commercial, without attribution."
- Read on 2026-12-26.
- The terms page of openlibrary.org itself was not read.
- The data has the state of February 2026. The pack manifest names the source as `openlibrary-file-2026-02` and the date as `2026-02`.

The pack is made from this dataset by `pack/recipe.py`. The recipe downloads the dataset files. The tool itself makes no network request.

Each record links to its Open Library page, in the form `https://openlibrary.org/books/<record key>`. The tool prints this link. It does not open it.

The repository does not contain the dataset, the built catalogue or the full pack. It has a sample of 200 real records, `pack/sample-200.jsonl`. The test packs in `cases/` hold made-up records only.
