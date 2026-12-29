# QR payload inspector · lab report

**Python** · 29 December 2026

## Question

Which practice image holds a non-URL payload?

## Observed result

```text
guide.png URL 26 https://class.example/card
review.png other 16 Inventory tag 27
```

**Answer** — review.png

The second QR symbol contains a plain inventory label. The reader reports other for content without an HTTP or HTTPS prefix.

## Verification

The command-line project was copied to a separate directory and run on Linux x86-64. Both the default run and the practice run matched their saved examples. All **4 local tests passed** using Python 3.12.16.

- [Terminal transcript](../reports/terminal.txt)
- [Test log](../reports/tests.txt)
- [Machine-readable results](../reports/results.json)

The [example](../screenshots/main.png) and [practice](../screenshots/practice.png) images render those captured terminal sessions. The checks cover the command-line programs and their local test inputs. Optional graphical interfaces are outside this verification.

## Follow-up

Run the reader on the two QR images separately. Compare the byte counts with the printable text.
