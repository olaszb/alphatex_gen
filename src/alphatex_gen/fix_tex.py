import re
import sys

# Regular expressions to match duration tokens
DUR_TOKEN_RE = re.compile(r'^:(1|2|4|8|16|32|64)$')
# Regular expression to match tokens that explicitly set the duration for a single note (e.g., 4.5.4)
HAS_EXPLICIT_DUR_RE = re.compile(
    r'^(?:r|\d+\.\d+(?:\{[^}]+\})?|.*\))\.(1|2|4|8|16|32|64)(?:\{[^}]+\})?$'
)
# Catches the end of a multi-token effect block that has a duration, e.g. "0)}.2"
EFFECT_END_DUR_RE = re.compile(r'\}\.(1|2|4|8|16|32|64)(?:\{[^}]+\})?$')

def fix_alphatex_durations(text: str) -> str:
    section_dur = None
    need_restore = False
    in_chord = False
    fixed_lines = []

    # go line by line
    for line in text.splitlines():
        # strip the line
        stripped = line.strip()
        # if it's empty or a tag, just append it
        if not stripped or stripped.startswith('\\'):
            fixed_lines.append(line)
            continue

        # split the line
        tokens = stripped.split()
        out = []
        brace_depth = 0
        for tok in tokens:
            if tok == '|':
                out.append(tok)
                continue

            # if the token is a time signature we set the section signature and append it
            if brace_depth == 0 and DUR_TOKEN_RE.fullmatch(tok):
                section_dur = tok
                need_restore = False
                out.append(tok)
                continue

            # if we are not in a chord and need to restore the section duration
            if brace_depth == 0 and not in_chord and need_restore and section_dur:
                if not HAS_EXPLICIT_DUR_RE.fullmatch(tok):
                    out.append(section_dur)
                    need_restore = False

            # track brace depth before checking in_chord so "(0 0 3..)" inside a bend doesn't fool the chord tracker
            prev_depth = brace_depth
            brace_depth += tok.count('{') - tok.count('}')

            # if the token is the start of a chord
            if prev_depth == 0 and brace_depth == 0:
                if tok.startswith('(') and ')' not in tok:
                    in_chord = True
                #if the token is the end of a chord
                elif ')' in tok:
                    in_chord = False

            out.append(tok)

            # if the token explicitly sets the duration for a single note (eg. 4.5.4)
            # or if the token is the end of a multi-token effect block that has a duration (eg. 0)}.2)
            if brace_depth == 0:
                if HAS_EXPLICIT_DUR_RE.fullmatch(tok) or EFFECT_END_DUR_RE.search(tok):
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