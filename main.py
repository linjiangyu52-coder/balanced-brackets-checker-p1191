#!/usr/bin/env python3
"""One verdict per line: do its brackets balance and nest properly?

The harness leaves exactly one file in /input, named <id>.in, and
expects /output/<id>.out holding one lowercase word per input line,
"true" or "false", each word followed by a line feed and nothing
else -- the answer is compared byte for byte.

The brief, read literally:

* Only the six characters ( ) [ ] { } mean anything. Quotation marks,
  backslashes, comment markers, angle brackets and the look-alike
  brackets of other scripts are ordinary characters, passed over
  wherever they stand.
* A line ends at a line feed and nowhere else. Vertical tabs, form
  feeds, NEL, U+2028 and U+2029 remain inside their line; an empty
  line is a line of its own and passes, as does a line of blanks or
  any line holding no bracket at all.
* A line passes when every opener is met later on that same line by a
  closer of the same kind, with closers arriving in the exact reverse
  of the opening order. Crossing kinds such as ([)] fail, a closer
  with nothing open fails, and an opener still open at the line feed
  fails. Nothing carries over from one line to the next.

For local checks, two optional arguments name the files directly:
    python3 main.py <input.in> <output.out>
"""

import os
import sys

LF = 0x0A
TRUE = b"true\n"
FALSE = b"false\n"

# The closer each opener waits for, keyed by the opener's byte value.
WAITS_FOR = {0x28: 0x29, 0x5B: 0x5D, 0x7B: 0x7D}  # ( -> )  [ -> ]  { -> }
CLOSERS = frozenset(WAITS_FOR.values())

# Every byte except the six brackets and LF. Deleting these from the
# input in one C-level pass leaves exactly the bytes that can change a
# verdict, in order, with the line feeds that separate the lines.
# Working on bytes rather than decoded text is exact here: the bracket
# bytes and LF are ASCII, and an ASCII byte never occurs inside a
# multi-byte UTF-8 sequence, so no character of any script, emoji,
# byte-order mark or NUL can be mistaken for a bracket or a line end.
KEEP = frozenset(WAITS_FOR) | CLOSERS | {LF}
DELETE = bytes(byte for byte in range(256) if byte not in KEEP)


def judge(data):
    """Turn the input file's bytes into the answer file's bytes.

    One pass over the filtered stream. `waiting` is the stack of
    closers the currently open brackets expect, innermost last; it is
    emptied at every line feed, so lines cannot affect each other.
    Once a line is settled false its remaining brackets are skipped
    without stack work, but its line feed is still honoured. The
    stack is a plain list, so nests thousands of brackets deep cost
    memory proportional to the depth and no recursion at all.
    """
    if not data:
        return b""
    answer = bytearray()
    waiting = []
    settled_false = False
    for byte in data.translate(None, delete=DELETE):
        if byte == LF:
            answer += FALSE if settled_false or waiting else TRUE
            waiting.clear()
            settled_false = False
        elif settled_false:
            continue
        elif byte in WAITS_FOR:
            waiting.append(WAITS_FOR[byte])
        elif not waiting or waiting.pop() != byte:
            settled_false = True
            waiting.clear()
    if not data.endswith(b"\n"):
        # The brief promises a trailing LF, so this is only a guard:
        # a final unterminated line still earns its verdict.
        answer += FALSE if settled_false or waiting else TRUE
    return bytes(answer)


def harness_paths():
    """Find the one input file and name its matching output file."""
    names = sorted(name for name in os.listdir("/input")
                   if name.endswith(".in"))
    if not names:
        raise SystemExit("no .in file in /input")
    stem = names[0][:-len(".in")]
    return (os.path.join("/input", names[0]),
            os.path.join("/output", stem + ".out"))


def main(argv):
    if len(argv) >= 3:
        input_path, output_path = argv[1], argv[2]
    else:
        input_path, output_path = harness_paths()
    with open(input_path, "rb") as handle:
        data = handle.read()
    answer = judge(data)
    directory = os.path.dirname(output_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(output_path, "wb") as handle:
        handle.write(answer)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
