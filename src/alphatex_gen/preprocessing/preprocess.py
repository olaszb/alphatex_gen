import tokenizer
from fix_tex import fix_alphatex_durations
from pathlib import Path
from collections import Counter
from tqdm import tqdm
import json
import re

tokenizer = tokenizer.Tokenizer()
files = list(Path("../../../data").rglob("*.tex"))

vocab_counter = Counter()
track_lengths = []
failed_files = []

FRET_RE = re.compile(r'^(\d+)\.(\d+)$')

VALID_TOKEN_RE = re.compile(
    r'^(?:\\tempo|\\tuning|\||\(|\)|r|\d+'
    r'|\d+\.\d+'                    # fret.string (e.g., 5.4, 24.7)
    r'|[:.](?:1|2|4|8|16|32|64)'    # duration tokens (:8, .16)
    r'|r\.(?:1|2|4|8|16|32|64)'     # rests with duration (r.8)
    r'|[A-G][b#]?[0-8])$'           # tuning pitches (E5, Bb3, A0)
)

def is_valid_track(track, max_fret=27):
    if len(track) < 10:
        return False
    if "C0" in track:
        return False
    for tok in track:
        if not VALID_TOKEN_RE.match(tok):
            return False
        m = FRET_RE.match(tok)
        if m and int(m.group(1)) > max_fret:
            return False
    return True

with open("../dataset.jsonl", "w", encoding="utf-8") as out_f:
    for tex_path in tqdm(files):
        try:
            raw_tex = tex_path.read_text(encoding="utf-8", errors="ignore")
            fixed_tex = fix_alphatex_durations(raw_tex)
            tracks = tokenizer.tokenize_text(fixed_tex)
        except Exception as e:
            failed_files.append(tex_path)
            continue
        for track in tracks:
            if not is_valid_track(track):
                continue
            track_lengths.append(len(track))
            vocab_counter.update(track)
            out_f.write(json.dumps(track) + "\n")

special_tokens = ["<PAD>", "<UNK>", "<BOS>", "<EOS>"]
vocab = {tok: idx for idx, tok in enumerate(special_tokens + list(vocab_counter.keys()))}

with open("../vocab.json", "w", encoding="utf-8") as vocab_f:
    json.dump(vocab, vocab_f, indent=2)

print(f"Kept tracks: {len(track_lengths)}")
print(f"Failed files: {len(failed_files)}")
print(f"Vocab size: {len(vocab)}")
print("20 rarest tokens:", vocab_counter.most_common()[-20:])