# Steganography versus encryption guide

## Program flow

1. [The entry point](../main.py) selects the default input. The practice entry point selects the second dataset.
2. [The implementation](../src/engine.py) runs the same logic for both datasets.
3. [The local tests](../tests/test_project.py) compare the output against saved results and check the response to an incorrect prediction.

The encrypted envelope includes salt, nonce and tag. The plain LSB layout stores a four-byte length. Only the encrypted variant protects content with a key. No output files are saved.

## Included example files

| File | Default size in bytes | Practice size in bytes |
|---|---:|---:|
| `cover.png` | 645 | 36,161 |
| `sample.txt` | 20 | 5 |

## Change one thing

Try a longer note and compare the constant encryption overhead with the growing number of LSB slots.

## Check your work

The [worked example](../docsreports/report.md) explains the result for the supplied practice input. The [test log](../reports/tests.txt) records exactly which checks ran.

For reproducible results, run the project from its own folder with the required packages installed. The local paths in [README.md](../README.md) assume that working directory.
