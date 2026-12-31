# Image LSB notebook guide

## Program flow

1. [The entry point](../main.py) selects the default input. The practice entry point selects the second dataset.
2. [The implementation](../src/engine.py) runs the same logic for both datasets.
3. [The local tests](../tests/test_project.py) compare the output against saved results and check the response to an incorrect prediction.

Use static, 8-bit, non-interlaced RGB PNGs under 4 megapixels and 16 MiB for both languages. Use RGB originals for consistent transparency handling. Keep encoded PNGs unchanged. This simple format has no password or integrity check. Use new output paths each time.

## Included example files

| File | Default size in bytes | Practice size in bytes |
|---|---:|---:|
| `cover.png` | 645 | 36,161 |
| `sample.txt` | 38 | 5 |

## Change one thing

Compare the encoded PNG with the carrier. A slot can already have the required bit, so fewer than 72 values may change.

## Check your work

The [worked example](../docsreports/report.md) explains the result for the supplied practice input. The [test log](../reports/tests.txt) records exactly which checks ran.

For reproducible results, run the project from its own folder with the required packages installed. The local paths in [README.md](../README.md) assume that working directory.
