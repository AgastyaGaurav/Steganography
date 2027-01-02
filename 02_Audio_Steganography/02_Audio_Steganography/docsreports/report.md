# PCM audio steganography · lab report

**Python** · 29 December 2026

## Question

How many PCM samples carry the nine-byte note including its length?

## Observed result

```text
PCM round trip OK 9 bytes
```

**Answer** — 104

Four length bytes plus nine data bytes make 104 bits. The encoder stores one bit in each 16-bit sample.

## Verification

A clean copy of the project passed **8 tests** on Linux x86-64 using Python 3.12.16. Four checks exercise the local HTTP interface. The default and practice outputs are preserved in [the transcript](../reports/terminal.txt).

- [Complete test log](../reports/tests.txt)
- [Machine-readable result](../reports/results.json)
- [Browser screenshot](../screenshots/studio.png)
- [Engineering decisions and limitations](../docs/CASE_STUDY.md)

The browser check covered the example action, the practice solution, the guide and the theme switch. This verification is limited to the bundled examples and the local test suite. Optional external interfaces and native Windows builds were outside its scope.
