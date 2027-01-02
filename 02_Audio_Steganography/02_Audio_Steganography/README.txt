Soundmark / Python
Write a note into a PCM waveform and recover it from the saved WAV.

DASHBOARD
Open index.html to explore recorded examples offline. For custom inputs,
install the prerequisites under GET STARTED, then run python studio.py.
The browser opens locally. Press Ctrl+C in the terminal to stop.
Select Encode, choose a carrier and type a note or import a UTF-8 TXT. Save the output. Select Decode and upload that file to recover the note as a TXT.

One bit from each 16-bit sample carries the note. Resampling, normalization or conversion to a lossy format can destroy it.

Read docs/CASE_STUDY.md for the design, evidence and limitations.
This project's suite contains 8 tests, including four HTTP integration checks.

PCM audio steganography
Python • Project 0202

Embed and recover a short message in the lowest bit of each 16-bit PCM sample. The included one-second silent WAV is a reproducible test carrier.

GET STARTED
Use Python 3.10 or newer. This example uses the Python standard library. Run the commands from this project folder.

python main.py
python practice.py

PRACTICE
How many PCM samples carry the nine-byte note including its length?
python practice.py --answer VALUE
python practice.py --explain

CUSTOM INPUT
python main.py hide test_data/silence.wav test_data/sample.txt note.wav
python main.py read note.wav note.txt

LOCAL CHECKS
python -m unittest discover -s tests -v

WORKING FILES
src/engine.py contains the implementation.
test_data/ holds the default inputs and expected results.
assets/ holds the second dataset.
docs/guide.md explains the file formats and limitations.
docsreports/report.md contains a worked exercise and validation summary.
reports/ contains the terminal transcript and test results.
screenshots/ contains rendered captures of the two command-line runs.
