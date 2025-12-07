from dataclasses import dataclass
from typing import List, Optional, Tuple
import math


# ======================================================================
# DATA MODELS
# ======================================================================

@dataclass
class ToolpathSegment:
    line_index: int
    raw_line: str
    motion: str              # G0 / G1 / G2 / G3
    start: Tuple[float, float, float]
    end: Tuple[float, float, float]
    feed: Optional[float]
    rapid: bool
    is_cut: bool


@dataclass
class ParseResult:
    segments: List[ToolpathSegment]
    warnings: List[str]


# ======================================================================
# STATE TRACKER
# ======================================================================

class GCodeState:
    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0

        self.motion = "G0"
        self.absolute = True
        self.units_mm = True
        self.feed = None

    def clone_pos(self):
        return (self.x, self.y, self.z)



# ======================================================================
# MAIN PARSER
# ======================================================================

class GCodeParser:

    # ------------------------------------------------------------------
    # GLOBAL SMOOTHNESS CONTROL (SAFE DEFAULTS)
    # ------------------------------------------------------------------
    LINEAR_STEP_MM = 3.0     # one frame every 3 mm → very lightweight
    MIN_LINEAR_STEPS = 2
    MAX_LINEAR_STEPS = 50

    ARC_STEPS_PER_RAD = 30   # arc smoothness factor
    ARC_MIN_STEPS = 20
    ARC_MAX_STEPS = 120

    def __init__(self):
        self.state = GCodeState()

    def reset(self):
        self.state = GCodeState()

    # ------------------------------------------------------------------
    def parse_text(self, text: str) -> ParseResult:
        self.reset()
        segments = []
        warnings = []

        lines = text.splitlines()

        for idx, raw in enumerate(lines):
            clean = self._strip_comments(raw).strip()
            if not clean:
                continue

            try:
                segs = self._parse_line(idx, raw, clean)
                if segs:
                    segments.extend(segs)
            except Exception as e:
                warnings.append(f"Line {idx+1}: {e}")

        return ParseResult(segments, warnings)

    # ------------------------------------------------------------------
    def _strip_comments(self, line: str) -> str:
        # Remove ";" comments
        if ";" in line:
            line = line.split(";", 1)[0]

        # Remove (...) comments
        out = []
        inside = False
        for ch in line:
            if ch == "(":
                inside = True
            elif ch == ")":
                inside = False
            elif not inside:
                out.append(ch)
        return "".join(out)

    # ==================================================================
    # PARSE A LINE
    # ==================================================================
    def _parse_line(self, idx, raw_line, line):
        tokens = line.split()
        if not tokens:
            return None

        s = self.state
        start_pos = s.clone_pos()

        new_x, new_y, new_z = s.x, s.y, s.z
        has_move = False
        local_motion = None

        I = J = R = None

        for tok in tokens:
            code = tok[0].upper()
            val = tok[1:]

            # G-MODES
            if code == "G":
                g = int(float(val))
                if g in (0, 1, 2, 3):
                    s.motion = f"G{g}"
                    local_motion = s.motion
                elif g == 90:
                    s.absolute = True
                elif g == 91:
                    s.absolute = False
                elif g == 20:
                    s.units_mm = False
                elif g == 21:
                    s.units_mm = True
                continue

            # FEEDRATE
            if code == "F":
                f = float(val)
                s.feed = f if s.units_mm else f * 25.4
                continue

            # COORDINATES
            if code in ("X", "Y", "Z"):
                v = float(val) * (25.4 if not s.units_mm else 1)

                if code == "X":
                    new_x = v if s.absolute else s.x + v
                elif code == "Y":
                    new_y = v if s.absolute else s.y + v
                elif code == "Z":
                    new_z = v if s.absolute else s.z + v

                has_move = True
                continue

            # ARC I / J / R
            if code == "I":
                I = float(val)
            if code == "J":
                J = float(val)
            if code == "R":
                R = float(val)

        s.x, s.y, s.z = new_x, new_y, new_z

        if not has_move:
            return None

        motion = local_motion or s.motion

        # ------------------ ARC ------------------
        if motion in ("G2", "G3"):
            return self._arc_segments(idx, raw_line, start_pos, (new_x, new_y, new_z), I, J, R, motion)

        # ------------------ LINEAR ------------------
        return self._linear_segments(idx, raw_line, start_pos, (new_x, new_y, new_z), motion)



    # ==================================================================
    # LINEAR INTERPOLATION (LIGHTWEIGHT)
    # ==================================================================
    def _linear_segments(self, idx, raw_line, start, end, motion):

        sx, sy, sz = start
        ex, ey, ez = end

        dx = ex - sx
        dy = ey - sy
        dz = ez - sz

        dist = math.sqrt(dx*dx + dy*dy + dz*dz)

        # compute number of segments
        steps = max(
            self.MIN_LINEAR_STEPS,
            min(self.MAX_LINEAR_STEPS, int(dist / self.LINEAR_STEP_MM))
        )

        if steps < 1:
            steps = 1

        px, py, pz = sx, sy, sz
        segs = []

        for i in range(1, steps + 1):
            t = i / steps
            nx = sx + dx * t
            ny = sy + dy * t
            nz = sz + dz * t

            segs.append(
                ToolpathSegment(
                    line_index=idx,
                    raw_line=raw_line,
                    motion=motion,
                    start=(px, py, pz),
                    end=(nx, ny, nz),
                    feed=self.state.feed,
                    rapid=(motion == "G0"),
                    is_cut=(motion == "G1")
                )
            )

            px, py, pz = nx, ny, nz

        return segs



    # ==================================================================
    # ARC INTERPOLATION (G2/G3)
    # ==================================================================
    def _arc_segments(self, idx, raw_line, start, end, I, J, R, motion):

        sx, sy, sz = start
        ex, ey, ez = end

        cw = (motion == "G2")

        # Compute center
        if I is not None or J is not None:
            cx = sx + (I if I else 0)
            cy = sy + (J if J else 0)
        elif R is not None:
            dx = ex - sx
            dy = ey - sy
            q = math.hypot(dx, dy)
            r = abs(R)

            midx = (sx + ex) / 2
            midy = (sy + ey) / 2

            h2 = r*r - (q/2)*(q/2)
            h = math.sqrt(max(h2, 0))

            ux = -dy / q
            uy = dx / q

            if (R > 0) ^ cw:
                cx = midx + ux * h
                cy = midy + uy * h
            else:
                cx = midx - ux * h
                cy = midy - uy * h
        else:
            raise ValueError("Invalid arc: Missing I/J or R")

        # angles
        r = math.hypot(sx - cx, sy - cy)
        a0 = math.atan2(sy - cy, sx - cx)
        a1 = math.atan2(ey - cy, ex - cx)

        if cw:
            if a1 >= a0:
                a1 -= 2 * math.pi
        else:
            if a1 <= a0:
                a1 += 2 * math.pi

        sweep = a1 - a0

        # Number of interpolation steps
        steps = max(
            self.ARC_MIN_STEPS,
            min(self.ARC_MAX_STEPS, int(abs(sweep) * self.ARC_STEPS_PER_RAD))
        )

        segs = []
        px, py, pz = sx, sy, sz

        for i in range(1, steps + 1):
            t = i / steps
            ang = a0 + sweep * t
            nx = cx + r * math.cos(ang)
            ny = cy + r * math.sin(ang)
            nz = sz + (ez - sz) * t

            segs.append(
                ToolpathSegment(
                    line_index=idx,
                    raw_line=raw_line,
                    motion=motion,
                    start=(px, py, pz),
                    end=(nx, ny, nz),
                    feed=self.state.feed,
                    rapid=False,
                    is_cut=True
                )
            )

            px, py, pz = nx, ny, nz

        return segs
