from pathlib import Path

class Tokenizer:

    def load_data(self, filename):
        # read the raw file text, ignoring invalid utf-8 bytes
        with open(filename, "r", encoding="utf-8", errors="ignore") as file:
            return file.read()

    def split_data(self, data):
        tokens = []
        token = ""
        i = 0
        # walk through the raw string character by character
        while i < len(data):
            # skip whitespace
            if data[i] in (" ", "\n", "\t"):
                i += 1
                continue
            # skip single-line comments until newline
            elif i < len(data) - 1 and data[i:i+2] == "//":
                while i < len(data) and data[i] != "\n":
                    i += 1
                continue
            # skip multi-line block comments until closing */
            elif i < len(data) - 1 and data[i:i+2] == "/*":
                while i < len(data) and data[i:i+2] != "*/":
                    i += 1
                i += 2
                continue
            # keep bar lines and grouping delimiters as separate tokens
            elif data[i] == "|":
                tokens.append("|")
                i += 1
                continue
            elif data[i] == "(":
                tokens.append("(")
                i += 1
                continue
            elif data[i] == ")":
                tokens.append(")")
                i += 1
                continue
            elif data[i] == "{":
                tokens.append("{")
                i += 1
                continue
            elif data[i] == "}":
                tokens.append("}")
                i += 1
                continue
            # skip quoted strings (and handle escaped quotes inside them)
            elif data[i] == "\"":
                i += 1
                while i < len(data) and data[i] != "\"":
                    if data[i] == "\\":
                        i += 2
                        continue
                    i += 1
                i += 1
                continue
            # read a regular token until whitespace, a delimiter, or a second dot (eg. 0.6.16)
            else:
                start = i
                dots = 0
                while (
                    i < len(data)
                    and data[i] not in (" ", "\n", "\t", "(", ")", "|", "{", "}", "\"")
                    and (i == start or data[i] not in (":", "\\", "\""))
                ):
                    
                    if data[i] == ".":
                        dots += 1
                    if dots >= 2:
                        break
                    i += 1
                token = data[start:i]
                tokens.append(token)
        return tokens

    def remove_unwanted_tracks(self,data):
        track = "\\track"
        instrument = "\\instrument"
        track_positions = []
        good_track_ranges_start = []
        good_track_ranges_end = []
        new_data = []
        pos = -1
        instrument_pos = -1
        # find all \track positions in the token list
        while True:
            try:
                pos = data.index(track, pos+1)
                track_positions.append(pos)
            except:
                break
        # if there is no \track tag, treat the whole file as a single track
        if len(track_positions) == 0:
            try:
                instrument_pos = data.index(instrument)
            except ValueError:
                return []
            # keep it only if the instrument ID is a guitar (24-31)
            if instrument_pos+1 < len(data) and data[instrument_pos+1].isdigit() and (24 <= int(data[instrument_pos+1]) <= 31):
                return [data]
            return []
        else:
            # check each track range for a guitar instrument ID (24-31)
            for i in range(len(track_positions)):
                try:
                    end = track_positions[i + 1] if i < len(track_positions) - 1 else len(data)
                    instrument_pos = data.index(instrument, track_positions[i], end)
                    if instrument_pos+1 < len(data) and data[instrument_pos+1].isdigit() and (24 <= int(data[instrument_pos+1]) <= 31):
                        good_track_ranges_start.append(track_positions[i])
                        good_track_ranges_end.append(end)
                except ValueError:
                    continue
            if not good_track_ranges_start:
                return []
            # prepend the global song header to each kept track as its own list
            for (start,end) in zip(good_track_ranges_start, good_track_ranges_end):
                new_track = []
                new_track.extend(data[:track_positions[0]])
                new_track.extend(data[start:end])
                new_data.append(new_track)
            return new_data

    def remove_unwanted_tags(self, data, simplify=True):
        wanted_tags = ["\\tuning", "\\ts", "\\tempo"]
        wanted_tokens = []
        i = 0
        # filter tokens for a single track
        while i < len(data):
            token = data[i]
            # if the token is a tag we don't want, skip it and its arguments
            if token.startswith("\\") and token not in wanted_tags:
                i += 1
                # if the tag has a { ... } option block, skip until the matching }
                if i < len(data) and data[i] == "{":
                    depth = 1
                    i += 1
                    while i < len(data) and depth > 0:
                        if data[i] == "{":
                            depth += 1
                        elif data[i] == "}":
                            depth -= 1
                        i += 1
                # otherwise skip plain arguments until the next note, rest, duration, bar line, or tag
                else:
                    while i < len(data) \
                        and "." not in data[i] and not data[i].startswith("\\") \
                        and "//" not in data[i] and "(" not in data[i] and "|" not in data[i] \
                        and data[i] != "r" and not data[i].startswith(":") :
                        i += 1
                    continue
            # if simplify is enabled, strip inline { ... } note/bar effect blocks
            elif simplify and token == "{":
                depth = 1
                i += 1
                while i < len(data) and depth > 0:
                    if data[i] == "{":
                        depth += 1
                    elif data[i] == "}":
                        depth -= 1
                    i += 1
                    continue
            # skip the standalone "." separator between the header and the music
            elif token == ".":
                i += 1
                continue
            # keep everything else (wanted tags, notes, chords, rests, durations, bar lines)
            else:
                wanted_tokens.append(token)
                i += 1
                continue
        return wanted_tokens

    def tokenize(self, filename, simplify=True):
        # run the full pipeline and return a list of cleaned tracks
        data = self.load_data(filename)
        data = self.split_data(data)
        data = self.remove_unwanted_tracks(data)
        data = [self.remove_unwanted_tags(D, simplify) for D in data]

        return data

    def tokenize_text(self, text, simplify=True):
        # run the full pipeline on text and return a list of cleaned tracks
        data = self.split_data(text)
        data = self.remove_unwanted_tracks(data)
        data = [self.remove_unwanted_tags(D, simplify) for D in data]

        return data


    def detokenize(self, tokens, filename):
        out_dir = Path("detokenized")
        out_dir.mkdir(parents=True, exist_ok=True)
        filename = out_dir / filename
        i = 0
        with open(filename, "w", encoding="utf-8") as file:
            # write the header
            file.write(f"\\title \"{filename.stem}\"\n")
            file.write(f"\\instrument 0\n")
            while i < len(tokens):
                token = tokens[i]
                # tuning needs to be in parentheses in the new alphatab format, 
                # so we collect all the tuning tokens until the next tag or bar line
                if token == "\\tuning":
                    file.write(f"{token} (")
                    i += 1
                    tuning_tokens = []
                    while i < len(tokens) and not tokens[i].startswith(":") \
                        and not tokens[i].startswith("\\") and not tokens[i].startswith("|") \
                        and not tokens[i].startswith(".") and not tokens[i].startswith("(") and not tokens[i][:1].isdigit():
                        tuning_tokens.append(tokens[i])
                        i += 1
                    file.write(" ".join(tuning_tokens))
                    file.write(")\n")
                    continue
                if token == "|":
                    file.write("|\n")
                    i += 1
                    continue
                # omit spaces when we run into chord openings and closings, or when we have a duration token after a note or rest
                elif i+1 < len(tokens) and token == "(":
                    file.write(f"({tokens[i+1]} ")
                    i += 2
                    continue
                elif i+1 < len(tokens) and tokens[i+1].startswith("."):
                    file.write(f"{token}{tokens[i+1]} ")
                    i += 2
                    continue
                elif i+1 < len(tokens) and tokens[i+1] == ")":
                    if i+2 < len(tokens) and tokens[i+2].startswith("."):
                        file.write(f"{token}{tokens[i+1]}{tokens[i+2]} ")
                        i += 3
                        continue
                    else:
                        file.write(f"{token}) ")
                        i += 2
                        continue
                else:
                    file.write(f"{token} ")
                    i += 1
                    continue
            file.write("\n")

                

