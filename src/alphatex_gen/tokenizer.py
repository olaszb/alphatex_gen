class Tokenizer:

    def load_data(self, filename):
        with open(filename, "r", encoding="utf-8", errors="ignore") as file:
            return file.read()

    def split_data(self, data):
        tokens = []
        token = ""
        i = 0
        while i < len(data):
            if data[i] in (" ", "\n", "\t"):
                i += 1
                continue
            elif i < len(data) - 1 and data[i:i+2] == "//":
                while i < len(data) and data[i] != "\n":
                    i += 1
                continue
            elif i < len(data) - 1 and data[i:i+2] == "/*":
                while i < len(data) and data[i:i+2] != "*/":
                    i += 1
                i += 2
                continue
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
            elif data[i] == "\"":
                i += 1
                while i < len(data) and data[i] != "\"":
                    if data[i] == "\\":
                        i += 2
                        continue
                    i += 1
                i += 1
                continue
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
        while True:
            try:
                pos = data.index(track, pos+1)
                track_positions.append(pos)
            except:
                break
        if len(track_positions) == 0:
            try:
                instrument_pos = data.index(instrument)
            except ValueError:
                return []
            if instrument_pos+1 < len(data) and data[instrument_pos+1].isdigit() and (24 <= int(data[instrument_pos+1]) <= 31):
                return [data]
            return []
        else:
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
        while i < len(data):
            token = data[i]
            if token.startswith("\\") and token not in wanted_tags:
                i += 1
                if i < len(data) and data[i] == "{":
                    depth = 1
                    i += 1
                    while i < len(data) and depth > 0:
                        if data[i] == "{":
                            depth += 1
                        elif data[i] == "}":
                            depth -= 1
                        i += 1
                else:
                    while i < len(data) \
                        and "." not in data[i] and not data[i].startswith("\\") \
                        and "//" not in data[i] and "(" not in data[i] and "|" not in data[i] \
                        and data[i] != "r" and not data[i].startswith(":") :
                        i += 1
                    continue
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
            elif token == ".":
                i += 1
                continue
            else:
                wanted_tokens.append(token)
                i += 1
                continue
        return wanted_tokens

    def tokenize(self, filename, simplify=True):
        data = self.load_data(filename)
        data = self.split_data(data)
        data = self.remove_unwanted_tracks(data)
        data = [self.remove_unwanted_tags(D, simplify) for D in data]

        return data