#!/usr/bin/env python3
"""zawya-sfx — sound effects synthesised in code. No samples, nothing to license.
usage:
  python3 sfx.py cues.json out.wav
  python3 sfx.py cues.json out.wav --voice line1.wav@0.15 --voice line2.wav@4.3   (voice on top, beds ducked under it)
cues.json:
  {"length": 20.0,
   "beds":   [{"kind": "pad", "from": 0, "to": 20}],
   "events": [{"t": 0.05, "kind": "impact"}, {"t": 2.0, "kind": "whoosh", "dur": 0.5}]}
bed kinds:   pad · hum · wind · surf · crickets · fan · quake
event kinds: whoosh · whip · impact · click · tick · chime · sparkle · crackle · splash · thunk · alarm · screech · riser
Optional event keys: g (gain), dur, f / f0 / f1 (Hz), d (decay), pan [start, end] (−1 left … +1 right), n (count).
Requires: numpy. MIT © 2026 ZAWYA (@zawya.td)."""
import json, sys, wave
import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def bandnoise(n, f0, f1, q=0.5):
    """noise through a resonant band-pass whose centre sweeps f0 → f1 → f0"""
    out = np.zeros(n); lp = bp = 0.0; w = rng.uniform(-1, 1, n)
    for i in range(n):
        f = f0 + (f1 - f0) * np.sin(np.pi * i / n); a = 2 * np.sin(np.pi * f / SR)
        lp += a * bp; hp = w[i] - lp - q * bp; bp += a * hp; out[i] = bp
    return out


def render(cues, voices=()):
    N = int(cues["length"] * SR); t = np.arange(N) / SR
    L = np.zeros(N); R = np.zeros(N)
    noise = lambda k: np.convolve(rng.uniform(-1, 1, N), np.ones(k) / k, "same")

    def add(at, v, pan=0.0):
        i0 = int(at * SR); n = min(len(v), N - i0)
        if n > 0:
            L[i0:i0 + n] += v[:n] * (1 - max(0, pan)); R[i0:i0 + n] += v[:n] * (1 + min(0, pan))

    beds = {
        "pad": lambda: (np.sin(2*np.pi*65.4*t) + 0.6*np.sin(2*np.pi*98*t) + 0.35*np.sin(2*np.pi*130.8*t + 0.4)) * 0.035 * (0.8 + 0.2*np.sin(2*np.pi*0.2*t)),
        "hum": lambda: np.sin(2*np.pi*100*t) * 0.018 + np.sin(2*np.pi*200*t) * 0.006 + noise(40) * 0.08,
        "wind": lambda: noise(3) * 0.05,
        "surf": lambda: noise(8) * 0.07 * (0.55 + 0.45 * np.clip(np.sin(2*np.pi*t/3.6), 0, 1) ** 2),
        "crickets": lambda: np.sin(2*np.pi*4200*t) * 0.012 * (np.sin(2*np.pi*28*t) > 0.3) * (np.sin(2*np.pi*0.9*t) > -0.2),
        "fan": lambda: noise(12) * 0.06 * (0.7 + 0.3*np.sin(2*np.pi*9*t)),
        "quake": lambda: noise(200) * 1.6 + np.sin(2*np.pi*31*t) * 0.08 * (0.6 + 0.4*np.sin(2*np.pi*3.3*t)),
    }
    for b in cues.get("beds", []):
        a, z = b.get("from", 0), b.get("to", cues["length"]); fade = b.get("fade", 0.6)
        env = np.clip((t - a) / fade, 0, 1) * np.clip((z - t) / fade, 0, 1)
        v = beds[b["kind"]]() * env * b.get("g", 1.0); L += v; R += v * 0.93

    for e in cues.get("events", []):
        at, k, g = e["t"], e["kind"], e.get("g")
        if k in ("whoosh", "whip"):
            dur = e.get("dur", 0.45 if k == "whoosh" else 0.24); n = int(dur * SR); x = np.arange(n) / n
            f0, f1 = (e.get("f0", 300), e.get("f1", 3600)) if k == "whoosh" else (e.get("f0", 900), e.get("f1", 6000))
            v = bandnoise(n, f0, f1) * (g or 0.35) * np.sin(np.pi * x) ** 1.5
            p0, p1 = e.get("pan", [0.6, -0.6]); i0 = int(at * SR); m = min(n, N - i0); p = np.linspace(p0, p1, n)[:m]
            L[i0:i0 + m] += v[:m] * (1 - np.clip(p, 0, None)); R[i0:i0 + m] += v[:m] * (1 + np.clip(p, None, 0))
        elif k == "impact":
            n = int(0.6 * SR); tt = np.arange(n) / SR; ph = np.cumsum(2*np.pi*(38 + e.get("f", 110) * np.exp(-tt*26)) / SR)
            add(at, np.sin(ph) * (g or 0.6) * np.exp(-tt*6) + rng.uniform(-1, 1, n) * 0.16 * np.exp(-tt*55))
        elif k == "click":
            n = int(0.03 * SR); tt = np.arange(n) / SR; add(at, np.sin(2*np.pi*2400*tt) * (g or 0.12) * np.exp(-tt*220))
        elif k == "tick":
            n = int(0.02 * SR); tt = np.arange(n) / SR; add(at, (np.sin(2*np.pi*1700*tt) * 0.6 + rng.uniform(-1, 1, n) * 0.4) * (g or 0.035) * np.exp(-tt*300))
        elif k == "chime":
            d = e.get("d", 0.6); n = int(d * 3 * SR); tt = np.arange(n) / SR; f = e.get("f", 1318.5)
            add(at, (np.sin(2*np.pi*f*tt) + 0.4*np.sin(2*np.pi*f*2.01*tt)) * (g or 0.06) * np.exp(-tt/d) * np.minimum(1, tt/0.004))
        elif k == "sparkle":
            dur, cnt = e.get("dur", 1.5), e.get("n", 10)
            for j in range(cnt):
                f = rng.choice([1318.5, 1568, 1760, 2093, 2349]); n = int(1.05 * SR); tt = np.arange(n) / SR
                add(at + dur * j / cnt, (np.sin(2*np.pi*f*tt) + 0.3*np.sin(2*np.pi*f*2.01*tt)) * (g or 0.03) * np.exp(-tt/0.35) * np.minimum(1, tt/0.004), rng.uniform(-0.7, 0.7))
        elif k == "crackle":
            for _ in range(e.get("n", 30)):
                n = int(0.015 * SR); tt = np.arange(n) / SR; add(at + rng.uniform(0, e.get("dur", 1.5)), rng.uniform(-1, 1, n) * (g or 0.12) * np.exp(-tt*400), rng.uniform(-0.5, 0.5))
        elif k == "splash":
            n = int(0.7 * SR); x = np.arange(n) / n; add(at, bandnoise(n, 400, 2600) * (g or 0.4) * np.exp(-x*4) + np.sin(2*np.pi*90*np.arange(n)/SR) * 0.2 * np.exp(-x*9))
        elif k == "thunk":
            n = int(0.35 * SR); tt = np.arange(n) / SR; add(at, np.sin(2*np.pi*70*tt) * (g or 0.4) * np.exp(-tt*14) + np.sin(2*np.pi*1200*tt) * 0.05 * np.exp(-tt*60))
        elif k == "alarm":
            for j in range(e.get("n", 3)):
                n = int(0.16 * SR); tt = np.arange(n) / SR; add(at + j*0.24, np.sign(np.sin(2*np.pi*e.get("f", 1320)*tt)) * (g or 0.05) * np.minimum(1, tt/0.005) * np.exp(-tt*6))
        elif k == "screech":
            n = int(e.get("dur", 2.5) * SR); x = np.arange(n) / n; tt = np.arange(n) / SR
            add(at, (np.sin(2*np.pi*(2600 + 300*np.sin(2*np.pi*5*tt))*tt) * 0.35 + bandnoise(n, 3000, 4200) * 0.6) * (g or 0.12) * np.sin(np.pi*x) ** 0.6, 0.2)
        elif k == "riser":
            n = int(e.get("dur", 0.9) * SR); x = np.arange(n) / n; tt = np.arange(n) / SR; f = 180 + 900 * x * x
            add(at, (np.sin(2*np.pi*f*tt) * 0.05 + rng.uniform(-1, 1, n) * 0.06 * x) * x * x * ((g or 1) / 1))
        else:
            raise SystemExit(f"unknown event kind: {k}")

    pk = max(np.abs(L).max(), np.abs(R).max(), 1e-9); L *= 0.32 / pk; R *= 0.32 / pk
    if voices:
        V = np.zeros(N)
        for path, at in voices:
            w = wave.open(path); ch, sw = w.getnchannels(), w.getsampwidth()
            a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
            if ch == 2: a = a.reshape(-1, 2).mean(1)
            if w.getframerate() != SR: a = np.interp(np.arange(0, len(a), w.getframerate() / SR), np.arange(len(a)), a)
            w.close(); i0 = int(at * SR); m = min(len(a), N - i0); V[i0:i0 + m] += a[:m]
        V *= 0.89 / max(np.abs(V).max(), 1e-9)
        duck = 1 - 0.35 * np.clip(np.convolve((np.abs(V) > 0.02).astype(float), np.ones(4800) / 4800, "same"), 0, 1)
        L = L * duck + V; R = R * duck + V
    g = min(1, 0.95 / max(np.abs(L).max(), np.abs(R).max(), 1e-9))
    return np.stack([L * g, R * g], 1)


if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    cues = json.load(open(sys.argv[1])); voices = []
    args = sys.argv[3:]
    for i, a in enumerate(args):
        if a == "--voice" and i + 1 < len(args):
            p, _, at = args[i + 1].rpartition("@"); voices.append((p, float(at or 0)))
    mix = render(cues, voices)
    o = wave.open(sys.argv[2], "wb"); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR)
    o.writeframes((mix * 32767).astype(np.int16).tobytes()); o.close()
    print("✓", sys.argv[2], f"{cues['length']:.1f}s")
