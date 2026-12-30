const PROJECT = {
  "name": "Channel",
  "id": "0206",
  "title": "Message storage cost",
  "category": "Steganography",
  "kind": "note",
  "pitch": "Compare message size, encryption overhead and the RGB channels used by a note.",
  "action": "Measure cost",
  "label": "Message",
  "color": "#c4b4fd",
  "seed": 15,
  "metric": "",
  "names": [
    "sample.txt"
  ],
  "description": "Compare the storage cost of a plain message, a sealed AES-GCM envelope and one-bit RGB embedding. Count how many RGB channel values actually change.",
  "question": "How many extra bytes does the sealed envelope add?",
  "answer": "44",
  "reason": "A 16-byte salt, 12-byte nonce and 16-byte tag add 44 bytes. The plain LSB example uses its own four-byte length field.",
  "extend": "Try a longer note and compare the constant encryption overhead with the growing number of LSB slots.",
  "language": "Python",
  "guide": "The encrypted envelope includes salt, nonce and tag. The plain LSB layout stores a four-byte length. Only the encrypted variant protects content with a key. No output files are saved.",
  "demos": [
    {
      "report": "message bytes 20\nsealed bytes 64\nLSB slots 192\nchanged channels 98",
      "text": "Learning with Trail\n",
      "sizes": [
        20
      ]
    },
    {
      "report": "message bytes 5\nsealed bytes 49\nLSB slots 72\nchanged channels 26",
      "text": "Trail",
      "sizes": [
        5
      ]
    }
  ]
};
