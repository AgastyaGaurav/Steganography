QR payload inspector
Python • Project 0205

Read QR symbols in a PNG and show their content type, decoded byte length and printable preview.

GET STARTED
Use Python 3.10 or newer. Install the dependencies in a virtual environment. Run the commands from this project folder. Install the required native packages on Debian or Ubuntu with the first command.

sudo apt-get install -y libzbar-dev
python -m pip install -r requirements.txt
python main.py
python practice.py

PRACTICE
Which practice image holds a non-URL payload?
python practice.py --answer VALUE
python practice.py --explain

CUSTOM INPUT
python main.py test_data/guide.png test_data/review.png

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
