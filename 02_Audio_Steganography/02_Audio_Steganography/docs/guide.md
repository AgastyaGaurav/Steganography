# PCM audio steganography guide

## Program flow

1. [The entry point](../main.py) selects the default input. The practice entry point selects the second dataset.
2. [The implementation](../src/engine.py) runs the same logic for both datasets.
3. [The local tests](../tests/test_project.py) compare the output against saved results and check the response to an incorrect prediction.

Use little-endian PCM16 WAV with a canonical 44-byte header and no extra chunks. The one-second sample fits 996 message bytes. The first 32 bits hold a big-endian length. The payload is unencrypted and has no checksum. Avoid transcoding and use new output paths.

## Included example files

| File | Default size in bytes | Practice size in bytes |
|---|---:|---:|
| `sample.txt` | 38 | 9 |
| `silence.wav` | 16,044 | 8,044 |

## Change one thing

Replace the note with a single ASCII character. Predict the required number of samples.

## Check your work

The [worked example](../docsreports/report.md) explains the result for the supplied practice input. The [test log](../reports/tests.txt) records exactly which checks ran.

For reproducible results, run the project from its own folder with the required packages installed. The local paths in [README.md](../README.md) assume that working directory.
