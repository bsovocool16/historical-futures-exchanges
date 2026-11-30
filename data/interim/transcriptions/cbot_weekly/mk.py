"""Parse one hand transcription of a Chicago weekly cash wheat column.

Format: first line is the first week-ended date of the year; then one line per week in order: 'low high',
a single price, or '-' for blank, with an optional '# note'. A line may instead start with its own
YYYY-MM-DD date (sparse years). Prices are cents with fractions written as decimals (79 3/4 -> 79.75).

    python3 mk.py red_1887.txt "No. 2 red winter"   # prints rows and the last week reached
"""
import datetime as dt
import sys


def parse(src):
    lines = [l.rstrip() for l in open(src) if l.strip()]
    d = dt.date.fromisoformat(lines[0]); out = []
    for l in lines[1:]:
        v, _, note = l.partition('#'); v = v.split()
        if v and v[0][:2] in ('18', '19') and '-' in v[0]:
            out.append((v[0], v[1], v[2] if len(v) > 2 else '', note.strip())); continue
        if v and v[0] != '-':
            out.append((d.isoformat(), v[0], v[1] if len(v) > 1 else '', note.strip()))
        d += dt.timedelta(days=7)
    return out, d - dt.timedelta(days=7)


if __name__ == "__main__":
    out, last = parse(sys.argv[1])
    print('last week', last, file=sys.stderr)
    for r in out: print(','.join((r[0], sys.argv[2]) + r[1:]))
