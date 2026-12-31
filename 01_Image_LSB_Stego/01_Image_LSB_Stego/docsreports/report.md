# Image LSB notebook · lab report

**Python** · 29 December 2026

## Question

How many RGB channel slots are needed for this five-byte note including its length?

## Observed result

```text
PNG message recovered 5 bytes
```

**Answer** — 72

The length uses four bytes. Nine bytes times eight bits require 72 channel slots at one bit per channel.

## Verification

A clean copy of the project passed **8 tests** on Linux x86-64 using Python 3.12.16. Four checks exercise the local HTTP interface. The default and practice outputs are preserved in [the transcript](../reports/terminal.txt).

- [Complete test log](../reports/tests.txt)
- [Machine-readable result](../reports/results.json)
- [Browser screenshot](../screenshots/studio.png)
- [Engineering decisions and limitations](../docs/CASE_STUDY.md)

The browser check covered the example action, the practice solution, the guide and the theme switch. This verification is limited to the bundled examples and the local test suite. Optional external interfaces and native Windows builds were outside its scope.
