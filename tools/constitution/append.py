"""Recreate constitution/constitucion/notes.json: the reform notes of the Asamblea Legislativa's consolidated text.

    python -X utf8 tools/constitution/append.py <constitucion.txt>

<constitucion.txt> is the text layer of the Asamblea Legislativa's consolidated Constitution (SOURCE), written page
by page with any PDF text extractor. The consolidation marks each reformed provision with the number of the reform
in parentheses, "(29)", and ends with an "ÍNDICE LEGISLATIVO": the list "REFORMA: (1) D. L. ...; D. O. ..." up to
(34), two "NOTA: DISPOSICIÓN TRANSITORIA" texts (D. L. 371/2025: the presidential term begun on 1 June 2024 ends on
1 June 2027; D. L. 481/2025: the term of the Tribunal Supremo Electoral ends on 1 July 2027) and two general notes.
The script writes notes.json with: every reform entry, quoted; the reform numbers marked in each article, with the
entries they point to; the transitional provisions and general notes, quoted. It adds one line about notes.json to
constitution/constitucion/README.md and prints "N/N" for quotes found in the source. Standard library only.
Commit with Kind: documentation.
"""
import json
import re
import sys
from pathlib import Path

SOURCE = ('https://www.asamblea.gob.sv/sites/default/files/2026-05/1.%20CONSTITUCI%C3%93N%20DE%20LA%20REP%C3%9ABLICA'
          '.pdf')
SHA256 = '6ac00cf92c5721d377086ed5d15defac08565417fa7e2daca7ee448b72a0f5c8'
BASE = Path(__file__).resolve().parents[2] / 'constitution' / 'constitucion'
LINE = ('Reform notes of the Asamblea Legislativa consolidation (ÍNDICE LEGISLATIVO, reform marks per article, the '
        'transitional provisions of D. L. 371/2025 and 481/2025): [notes.json](notes.json).')
HEADER = re.compile(r'ASAMBLEA LEGISLATIVA - REPÚBLICA DE EL SALVADOR\s*_+\s*(?:_+\s*)*(?:ÍNDICE LEGISLATIVO\s*\d+)?')


def flat(s):
    return re.sub(r'\s+', ' ', s).strip()


def main():
    t = HEADER.sub('\n', Path(sys.argv[1]).read_text(encoding='utf-8').replace('\r\n', '\n'))
    cut = t.index('REFORMA:')
    body, index = t[:cut], t[cut:]
    entries = {}
    for m in re.finditer(r'\((\d+)\) (D\. L\. .*?)(?=\n\s*\n|\n\s*NOTA|\Z)', index, re.S):
        entries[int(m.group(1))] = flat(m.group(2))
    trans = [flat(m.group(1)) for m in re.finditer(r'NOTA: DISPOSICIÓN TRANSITORIA\.\s*(.*?)(?=\n\s*\n)', index, re.S)]
    trans_of = {}
    for m in re.finditer(r'\((\d+)\) D\. L\.[^\n]*\n[^\n]*\n\s*NOTA: DISPOSICIÓN TRANSITORIA', index):
        trans_of[int(m.group(1))] = len(trans_of)
    gen = flat(index[index.index('NOTAS:') + 6:])
    gen = [flat(x) for x in re.findall(r'(\d\.- .*?)(?=\s\d\.- |\s[A-Z]{2,3}/|$)', gen)]
    marks = {}
    for p in re.split(r'(?m)^(?=Art\. ?\d+[A-Z-]*\.?-)', body)[1:]:
        art = re.match(r'Art\. ?(\d+[A-Z-]*)', p).group(1)
        for k in re.findall(r'\((\d{1,2})\)\s*(?:\n|$)', p):
            if int(k) not in marks.setdefault(art, []):
                marks[art].append(int(k))
    quotes = list(entries.values()) + trans + gen
    src = flat(index)
    ok = sum(1 for q in quotes if q in src)
    print('%d/%d quotes found; %d reform entries, %d articles marked' % (ok, len(quotes), len(entries), len(marks)))
    if ok != len(quotes) or len(entries) != max(entries):
        sys.exit(1)
    notes = []
    for art, ks in marks.items():
        for k in ks:
            notes.append({'provision': 'Art. %s' % art, 'note': 'Reforma (%d): %s' % (k, entries[k]),
                          'source': SOURCE})
    for k, i in trans_of.items():
        notes.append({'provision': 'Disposición transitoria de la reforma (%d), %s' % (k, entries[k].split(';')[0]),
                      'note': 'NOTA: DISPOSICIÓN TRANSITORIA. ' + trans[i], 'source': SOURCE})
    notes.append({'provision': 'Índice legislativo', 'note': 'REFORMA: ' + ' '.join(
        '(%d) %s' % (k, v) for k, v in sorted(entries.items())), 'source': SOURCE})
    for g in gen:
        notes.append({'provision': 'Notas', 'note': g, 'source': SOURCE})
    (BASE / 'notes.json').write_text(json.dumps({'status': [], 'notes': notes}, ensure_ascii=False, indent=2) + '\n',
                                     encoding='utf-8', newline='\n')
    readme = BASE / 'README.md'
    s = readme.read_text(encoding='utf-8')
    if LINE not in s:
        readme.write_text(s.rstrip('\n') + '\n\n' + LINE + ' Source PDF sha256 ' + SHA256 + '.\n', encoding='utf-8',
                          newline='\n')


if __name__ == '__main__':
    main()
