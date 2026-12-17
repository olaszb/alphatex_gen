import re
import sys

DUR_TOKEN_RE = re.compile(r'^:(1|2|4|8|16|32|64)$')
HAS_EXPLICIT_DUR_RE = re.compile(
    r'^(?:r|\d+\.\d+|.*\))\.(1|2|4|8|16|32|64)(\{[^}]+\})?$'
)

def fix_alphatex_durations(text: str) -> str:
    section_dur = None
    need_restore = False
    in_chord = False
    fixed_lines = []

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('\\'):
            fixed_lines.append(line)
            continue

        tokens = stripped.split()
        out = []
        for tok in tokens:
            if tok == '|':
                out.append(tok)
                continue

            if DUR_TOKEN_RE.fullmatch(tok):
                section_dur = tok
                need_restore = False
                out.append(tok)
                continue

            if not in_chord and need_restore and section_dur:
                if not HAS_EXPLICIT_DUR_RE.fullmatch(tok):
                    out.append(section_dur)
                    need_restore = False

            if tok.startswith('(') and ')' not in tok:
                in_chord = True

            out.append(tok)

            if ')' in tok:
                in_chord = False

            if HAS_EXPLICIT_DUR_RE.fullmatch(tok):
                need_restore = True

        fixed_lines.append(' '.join(out))

    return '\n'.join(fixed_lines) + '\n'

if __name__ == '__main__':
    in_path = sys.argv[1]
    out_path = sys.argv[2] if len(sys.argv) > 2 else in_path

    with open(in_path, 'r', encoding='utf-8') as f:
        content = f.read()

    fixed = fix_alphatex_durations(content)

    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(fixed)

    print(f'Saved fixed file to {out_path}')