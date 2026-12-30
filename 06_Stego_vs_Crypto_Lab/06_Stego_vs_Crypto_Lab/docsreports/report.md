# Steganography versus encryption · lab report

**Python** · 29 December 2026

## Question

How many extra bytes does the sealed envelope add?

## Observed result

```text
message bytes 5
sealed bytes 49
LSB slots 72
changed channels 26
```

**Answer** — 44

A 16-byte salt, 12-byte nonce and 16-byte tag add 44 bytes. The plain LSB example uses its own four-byte length field.

## Verification

A clean copy of the project passed **8 tests** on Linux x86-64 using Python 3.12.16. Four checks exercise the local HTTP interface. The default and practice outputs are preserved in [the transcript](../reports/terminal.txt).

- [Complete test log](../reports/tests.txt)
- [Machine-readable result](../reports/results.json)
- [Browser screenshot](../screenshots/studio.png)
- [Engineering decisions and limitations](../docs/CASE_STUDY.md)

The browser check covered the example action, the practice solution, the guide and the theme switch. This verification is limited to the bundled examples and the local test suite. Optional external interfaces and native Windows builds were outside its scope.
