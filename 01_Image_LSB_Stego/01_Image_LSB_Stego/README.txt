Bitplane / Python
Store a short note in the lowest RGB bits of a PNG and recover it later.

DASHBOARD
Open index.html to explore recorded examples offline. For custom inputs,
install the prerequisites under GET STARTED, then run python studio.py.
The browser opens locally. Press Ctrl+C in the terminal to stop.
Select Encode, choose a carrier and type a note or import a UTF-8 TXT. Save the output. Select Decode and upload that file to recover the note as a TXT.

A four-byte size prefix makes extraction deterministic for a known carrier. It supplies neither a format identifier nor an integrity guarantee.

Read docs/CASE_STUDY.md for the design, evidence and limitations.
This project's suite contains 8 tests, including four HTTP integration checks.

Image LSB notebook
Python • Project 0201

Write a four-byte length and a short message into the lowest RGB bits of a PNG. Read it back to a separate file.

GET STARTED
Use Python 3.10 or newer. Install the dependencies in a virtual environment. Run the commands from this project folder.

python -m pip install -r requirements.txt
python main.py
python practice.py

PRACTICE
How many RGB channel slots are needed for this five-byte note including its length?
python practice.py --answer VALUE
python practice.py --explain

CUSTOM INPUT
python main.py hide test_data/cover.png test_data/sample.txt output.png
python main.py read output.png recovered.txt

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
