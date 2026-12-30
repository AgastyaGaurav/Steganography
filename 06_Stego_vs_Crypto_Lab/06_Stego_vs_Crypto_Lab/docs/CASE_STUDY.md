# Channel · engineering case study

## Question

How many extra bytes does the sealed envelope add?

Compare the storage cost of a plain message, a sealed AES-GCM envelope and one-bit RGB embedding. Count how many RGB channel values actually change.

## How to demonstrate it

1. Run `python studio.py` in the project directory. Start with `sample.txt`.
2. Enter text or upload one file. The file option preserves raw bytes. Run the example and download the resulting report.
3. Select **Practice** and make a prediction. Open the practice data to repeat the experiment. Use **Measure cost** to run the engine.
4. Try a longer note and compare the constant encryption overhead with the growing number of LSB slots.

## What the implementation does

| Component | Responsibility |
|---|---|
| [Browser interface](../index.html) | Presents the workspace, practice exercise and guide. The preview uses [saved examples](../web/project.js). |
| [Local server](../studio.py) | Serves a small set of static files on loopback and accepts JSON at `/api/run`. |
| [Input adapter](../src/workspace.py) | Prepares temporary files and passes arguments to `main.py` in the active Python environment. |
| [Engine](../src/engine.py) | Compare message size, encryption overhead and the RGB channels used by a note. |
| [Tests](../tests/test_studio.py) | Exercise valid examples, requests with invalid inputs, browser assets and request boundaries. |

## Observed result

The [practice transcript](../test_data/practice_expected.txt) includes the question, the engine output below and its interpretation.

```text
message bytes 5
sealed bytes 49
LSB slots 72
changed channels 26
```

**44** — A 16-byte salt, 12-byte nonce and 16-byte tag add 44 bytes. The plain LSB example uses its own four-byte length field.

## Design choice and limitations

The number of slots is fixed by the payload length. The number of actual changes depends on which bits already match in this particular carrier.

The encrypted envelope includes salt, nonce and tag. The plain LSB layout stores a four-byte length. Only the encrypted variant protects content with a key. No output files are saved.


## Reproduction and scope

Run `python -m unittest discover -s tests -v` from this folder. The supplied [test log](../reports/tests.txt) records 8 checks, including four dashboard integration tests. The [screenshot](../screenshots/studio.png) shows the local interface with its bundled example.

The server is for one local user. Keep it on loopback. Use fictional or authorized inputs. Uploads total at most 15 MiB per request, and tabular workspaces accept up to 500 data rows. Temporary files are removed after the operation. Downloads remain on your device. A passing demonstration covers the stated fixtures and assertions.
