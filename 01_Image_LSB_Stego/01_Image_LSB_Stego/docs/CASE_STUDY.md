# Bitplane · engineering case study

## Question

How many RGB channel slots are needed for this five-byte note including its length?

Write a four-byte length and a short message into the lowest RGB bits of a PNG. Read it back to a separate file.

## How to demonstrate it

1. Run `python studio.py` in the project directory. Start with `cover.png`.
2. Select Encode, choose a carrier and type a note or import a UTF-8 TXT. Save the output. Select Decode and upload that file to recover the note as a TXT.
3. Select **Practice** and make a prediction. Open the practice data to repeat the experiment. Use **Encode image** to run the engine.
4. Compare the encoded PNG with the carrier. A slot can already have the required bit, so fewer than 72 values may change.

## What the implementation does

| Component | Responsibility |
|---|---|
| [Browser interface](../index.html) | Presents the workspace, practice exercise and guide. The preview uses [saved examples](../web/project.js). |
| [Local server](../studio.py) | Serves a small set of static files on loopback and accepts JSON at `/api/run`. |
| [Input adapter](../src/workspace.py) | Prepares temporary files and passes arguments to `main.py` in the active Python environment. |
| [Engine](../src/engine.py) | Store a short note in the lowest RGB bits of a PNG and recover it later. |
| [Tests](../tests/test_studio.py) | Exercise valid examples, requests with invalid inputs, browser assets and request boundaries. |

## Observed result

The [practice transcript](../test_data/practice_expected.txt) includes the question, the engine output below and its interpretation.

```text
PNG message recovered 5 bytes
```

**72** — The length uses four bytes. Nine bytes times eight bits require 72 channel slots at one bit per channel.

## Design choice and limitations

A four-byte size prefix makes extraction deterministic for a known carrier. It supplies neither a format identifier nor an integrity guarantee.

Use static, 8-bit, non-interlaced RGB PNGs under 4 megapixels and 15 MiB for both languages. Use RGB originals for consistent transparency handling. Keep encoded PNGs unchanged. This simple format has no password or integrity check. Use new output paths each time.


## Reproduction and scope

Run `python -m unittest discover -s tests -v` from this folder. The supplied [test log](../reports/tests.txt) records 8 checks, including four dashboard integration tests. The [screenshot](../screenshots/studio.png) shows the local interface with its bundled example.

The server is for one local user. Keep it on loopback. Use fictional or authorized inputs. Uploads total at most 15 MiB per request, and tabular workspaces accept up to 500 data rows. Temporary files are removed after the operation. Downloads remain on your device. A passing demonstration covers the stated fixtures and assertions.
