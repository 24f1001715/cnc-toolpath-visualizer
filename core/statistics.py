import math

def extract_spindle_speed(gcode_text):
    spd = 0
    for line in gcode_text.splitlines():
        line = line.strip().upper()
        parts = line.split()
        for p in parts:
            if p.startswith("S") and len(p) > 1:
                try:
                    spd = float(p[1:])
                except:
                    pass
    return spd


def compute_gcode_statistics(segments, gcode_text):

    spindle = extract_spindle_speed(gcode_text)

    if not segments:
        return {
            "Total Time": "0.00 s",
            "Total Distance": "0.00 mm",
            "Feed Distance": "0.00 mm",
            "Rapid Distance": "0.00 mm",
            "Avg Feedrate": "0 mm/min",
            "Max Feedrate": "0 mm/min",
            "Min Feedrate": "0 mm/min",
            "Spindle Speed": f"{spindle:.0f} RPM",
            "G-Code Lines": str(len(gcode_text.splitlines())),
            "Total Moves": "0",
        }

    total_dist = 0
    feed_dist = 0
    rapid_dist = 0
    feedrates = []
    total_time_sec = 0

    for seg in segments:
        (x1, y1, z1) = seg.start
        (x2, y2, z2) = seg.end

        dist = math.dist((x1, y1, z1), (x2, y2, z2))
        total_dist += dist

        if seg.motion == "G0":
            rapid_dist += dist
            rapid_speed = 20000  # assumed rapid speed
            total_time_sec += (dist / rapid_speed) * 60

        else:
            feed_dist += dist
            if seg.feed and seg.feed > 0:
                feedrates.append(seg.feed)
                total_time_sec += (dist / seg.feed) * 60

    avg_feed = sum(feedrates) / len(feedrates) if feedrates else 0
    max_feed = max(feedrates) if feedrates else 0
    min_feed = min(feedrates) if feedrates else 0

    return {
        "Total Time": f"{total_time_sec:.2f} s",
        "Total Distance": f"{total_dist:.2f} mm",
        "Feed Distance": f"{feed_dist:.2f} mm",
        "Rapid Distance": f"{rapid_dist:.2f} mm",
        "Avg Feedrate": f"{avg_feed:.0f} mm/min",
        "Max Feedrate": f"{max_feed:.0f} mm/min",
        "Min Feedrate": f"{min_feed:.0f} mm/min",
        "Spindle Speed": f"{spindle:.0f} RPM",
        "G-Code Lines": str(len(gcode_text.splitlines())),
        "Total Moves": str(len(segments)),
    }
