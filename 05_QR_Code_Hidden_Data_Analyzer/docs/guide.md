# QR payload inspector guide

## Program flow

1. [The entry point](../main.py) selects the default input. The practice entry point selects the second dataset.
2. [The implementation](../src/engine.py) runs the same logic for both datasets.
3. [The local tests](../tests/test_project.py) compare the output against saved results and check the response to an incorrect prediction.

Use static, 8-bit, non-interlaced RGB PNGs under 4 megapixels and 16 MiB for both languages. Use RGB originals for consistent transparency handling. Keep encoded PNGs unchanged. Install ZBar (on Debian/Ubuntu, libzbar0). The sample QR codes contain reserved demonstration addresses. No links are followed. ZBar may normalize encodings when it decodes a symbol. Preview output is limited to 100 bytes and replaces non-ASCII and control bytes with dots. The results describe the decoded QR content only.

## Included example files

| File | Default size in bytes | Practice size in bytes |
|---|---:|---:|
| `guide.png` | 1,838 | 1,240 |
| `review.png` | 1,804 | 1,263 |

## Change one thing

Run the reader on the two QR images separately. Compare the byte counts with the printable text.

## Check your work

The [worked example](../docsreports/report.md) explains the result for the supplied practice input. The [test log](../reports/tests.txt) records exactly which checks ran.

For reproducible results, run the project from its own folder with the required packages installed. The local paths in [README.md](../README.md) assume that working directory.
