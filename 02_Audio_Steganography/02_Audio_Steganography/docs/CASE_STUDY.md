# Soundmark · engineering case study

## Question

How many PCM samples carry the nine-byte note including its length?

Embed and recover a short message in the lowest bit of each 16-bit PCM sample. The included one-second silent WAV is a reproducible test carrier.

## How to demonstrate it

1. Run `python studio.py` in the project directory. Start with `silence.wav`.
2. Select Encode, choose a carrier and type a note or import a UTF-8 TXT. Save the output. Select Decode and upload that file to recover the note as a TXT.
3. Select **Practice** and make a prediction. Open the practice data to repeat the experiment. Use **Encode audio** to run the engine.
4. Replace the note with a single ASCII character. Predict the required number of samples.

## What the implementation does

| Component | Responsibility |
|---|---|
| [Browser interface](../index.html) | Presents the workspace, practice exercise and guide. The preview uses [saved examples](../web/project.js). |
| [Local server](../studio.py) | Serves a small set of static files on loopback and accepts JSON at `/api/run`. |
| [Input adapter](../src/workspace.py) | Prepares temporary files and passes arguments to `main.py` in the active Python environment. |
| [Engine](../src/engine.py) | Write a note into a PCM waveform and recover it from the saved WAV. |
| [Tests](../tests/test_studio.py) | Exercise valid examples, requests with invalid inputs, browser assets and request boundaries. |

## Observed result

The [practice transcript](../test_data/practice_expected.txt) includes the question, the engine output below and its interpretation.

```text
PCM round trip OK 9 bytes
```

**104** — Four length bytes plus nine data bytes make 104 bits. The encoder stores one bit in each 16-bit sample.

## Design choice and limitations

One bit from each 16-bit sample carries the note. Resampling, normalization or conversion to a lossy format can destroy it.

Use little-endian PCM16 WAV with a canonical 44-byte header and no extra chunks. The one-second sample fits 996 message bytes. The first 32 bits hold a big-endian length. The payload is unencrypted and has no checksum. Avoid transcoding and use new output paths.


## Reproduction and scope

Run `python -m unittest discover -s tests -v` from this folder. The supplied [test log](../reports/tests.txt) records 8 checks, including four dashboard integration tests. The [screenshot](../screenshots/studio.png) shows the local interface with its bundled example.

The server is for one local user. Keep it on loopback. Use fictional or authorized inputs. Uploads total at most 15 MiB per request, and tabular workspaces accept up to 500 data rows. Temporary files are removed after the operation. Downloads remain on your device. A passing demonstration covers the stated fixtures and assertions.
