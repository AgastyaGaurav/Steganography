"""Run the second dataset, then check a prediction or see the explanation."""
import argparse
from src.engine import run

QUESTION = 'Which practice image holds a non-URL payload?'
ANSWER = 'review.png'
EXPLANATION = 'The second QR symbol contains a plain inventory label. The reader reports other for content without an HTTP or HTTPS prefix.'


def practice():
    parser = argparse.ArgumentParser(description=QUESTION)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--answer", help="Test a prediction about the practice result")
    mode.add_argument("--explain", action="store_true", help="Show the worked solution")
    args = parser.parse_args()
    print(QUESTION)
    run([], practice=True)
    if args.explain:
        print("Answer", ANSWER)
        print(EXPLANATION)
    elif args.answer is not None:
        if args.answer.strip() != ANSWER:
            print("Try again. Run with --explain for the worked solution.")
            return 1
        print("Correct")
    else:
        print("Check your prediction with --answer VALUE or use --explain.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(practice())
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
