Channel / Python
Compare message size, encryption overhead and the RGB channels used by a note.

DASHBOARD
Open index.html to explore recorded examples offline. For custom inputs,
install the prerequisites under GET STARTED, then run python studio.py.
The browser opens locally. Press Ctrl+C in the terminal to stop.
Enter text or upload one file. The file option preserves raw bytes. Run the example and download the resulting report.

The number of slots is fixed by the payload length. The number of actual changes depends on which bits already match in this particular carrier.

Read docs/CASE_STUDY.md for the design, evidence and limitations.
This project's suite contains 8 tests, including four HTTP integration checks.

Steganography versus encryption
Python • Project 0206

Compare the storage cost of a plain message, a sealed AES-GCM envelope and one-bit RGB embedding. Count how many RGB channel values actually change.

GET STARTED
Use Python 3.10 or newer. Install the dependencies in a virtual environment. Run the commands from this project folder.

python -m pip install -r requirements.txt
python main.py
python practice.py

PRACTICE
How many extra bytes does the sealed envelope add?
python practice.py --answer VALUE
python practice.py --explain

CUSTOM INPUT
python main.py test_data/sample.txt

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
