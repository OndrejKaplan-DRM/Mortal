"""BVH (CMU, převod cgspeed 2010) bez Blenderu: hierarchie, kanály, světové rotace, delty od T-pózy.

Snímek 0 každého souboru je T-póza (hledí k +Z, Y nahoru). Rotace kloubu = Rz·Ry·Rx v pořadí kanálů.
Výstup je v souřadnicích Blenderu (x, -z, y), aby se dal přímo použít v retarget.py.
"""
import numpy as np

# BVH (x, y, z) -> Blender (x, -z, y): rotace o +90° kolem X
C = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])


def _rot(axis, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    if axis == "X":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "Y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


class Bvh:
    def __init__(self, path):
        self.names, self.parent, self.offset, self.channels = [], [], [], []
        with open(path, encoding="latin-1") as fh:
            tokens = fh.read().split()
        i, stack = 0, []
        while i < len(tokens):
            t = tokens[i]
            if t in ("ROOT", "JOINT"):
                self.names.append(tokens[i + 1])
                self.parent.append(stack[-1] if stack else -1)
                self.offset.append(None)
                self.channels.append([])
                stack.append(len(self.names) - 1)
                i += 2
            elif t == "End":  # End Site { OFFSET x y z }
                depth, i = 0, i + 2
                while True:
                    if tokens[i] == "{":
                        depth += 1
                    elif tokens[i] == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    i += 1
                i += 1
            elif t == "OFFSET" and stack:
                self.offset[stack[-1]] = [float(x) for x in tokens[i + 1:i + 4]]
                i += 4
            elif t == "CHANNELS":
                n = int(tokens[i + 1])
                self.channels[stack[-1]] = tokens[i + 2:i + 2 + n]
                i += 2 + n
            elif t == "}":
                stack.pop()
                i += 1
            elif t == "MOTION":
                break
            else:
                i += 1
        nframes = int(tokens[tokens.index("Frames:") + 1])
        self.frame_time = float(tokens[tokens.index("Time:") + 1])
        start = tokens.index("Time:") + 2
        ncols = sum(len(c) for c in self.channels)
        data = np.array(tokens[start:start + nframes * ncols], dtype=np.float64)
        self.data = data.reshape(nframes, ncols)
        self.index = {n: k for k, n in enumerate(self.names)}

    @property
    def fps(self):
        return 1.0 / self.frame_time

    def world(self, frame):
        """Světové rotace (Blender souřadnice) a poloha kořene pro snímek."""
        row = self.data[frame]
        col, rots, root_pos = 0, [], None
        for j, chans in enumerate(self.channels):
            r = np.eye(3)
            for ch in chans:
                val = row[col]
                col += 1
                if ch.endswith("position"):
                    if root_pos is None:
                        root_pos = np.zeros(3)
                    root_pos["XYZ".index(ch[0])] = val
                else:
                    r = r @ _rot(ch[0], val)
            p = self.parent[j]
            rots.append(r if p < 0 else rots[p] @ r)
        rb = [C @ r @ C.T for r in rots]
        return rb, C @ root_pos

    def positions(self, frame):
        """Světové polohy kloubů (Blender souřadnice, jednotky BVH) pro snímek."""
        row = self.data[frame]
        col, rots, pos = 0, [], []
        for j, chans in enumerate(self.channels):
            r, t = np.eye(3), np.array(self.offset[j], dtype=np.float64)
            for ch in chans:
                val = row[col]
                col += 1
                if ch.endswith("position"):
                    t["XYZ".index(ch[0])] = val
                else:
                    r = r @ _rot(ch[0], val)
            p = self.parent[j]
            if p < 0:
                rots.append(r)
                pos.append(t)
            else:
                rots.append(rots[p] @ r)
                pos.append(pos[p] + rots[p] @ t)
        return np.array([C @ x for x in pos])

    def deltas(self, frame, ref=0):
        """Delta světových rotací vůči referenčnímu snímku (T-póza) a posun kořene."""
        r_ref, p_ref = self.world(ref)
        r_f, p_f = self.world(frame)
        return {n: r_f[k] @ r_ref[k].T for n, k in self.index.items()}, p_f - p_ref
