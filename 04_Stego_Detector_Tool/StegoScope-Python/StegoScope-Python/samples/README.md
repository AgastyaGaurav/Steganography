# Demonstration images
Synthetic, locally generated test assets. No external image assets or real secrets.

| File | Known ground truth |
| --- | --- |
| clean.png | No deliberately added message |
| hidden-text.png | RGB LSB (32-bit big-endian byte length): "StegoScope demo: this text was hidden in image pixels." |
| encoded-text.png | RGB LSB (32-bit big-endian byte length): Base64 for "Encoding is not encryption." |
| metadata.png | Standard PNG iTXt textual metadata, no deliberate pixel embedding |
| trailer.png | Text appended after PNG IEND, no deliberate pixel embedding |

A heuristic scan can still flag an innocent image. These are reproducible smoke-test fixtures, not a benchmark of real-world accuracy.
