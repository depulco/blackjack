"""Génère les sons WAV dans assets/sounds (bibliothèque standard uniquement)."""
import random, struct, wave
from pathlib import Path

OUT = Path(__file__).parent / "assets" / "sounds"
RATE = 44100


def noise(duration, smooth, attack, decay, volume):
    """Bruit filtré avec une enveloppe : imite un frottement de carton."""
    n, low, out = int(RATE * duration), 0.0, []
    for i in range(n):
        t = i / RATE
        low += smooth * (random.uniform(-1, 1) - low)       # passe-bas
        env = min(t / attack, 1) * (1 - i / n) ** decay
        out.append(low * env)
    peak = max(abs(x) for x in out)
    return [x / peak * volume for x in out]


def silence(duration):
    return [0.0] * int(RATE * duration)


def save(name, samples):
    with wave.open(str(OUT / f"{name}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", int(x * 32767)) for x in samples))


if __name__ == "__main__":
    random.seed(1)
    OUT.mkdir(parents=True, exist_ok=True)
    save("deal", noise(.16, .35, .02, 2.5, .55))            # carte qui glisse
    save("flip", noise(.05, .5, .004, 3, .45) + silence(.04)
                 + noise(.07, .7, .002, 5, .7))             # carte retournée
    riffle = []
    for _ in range(22):                                     # mélange
        riffle += noise(.028, .6, .001, 4, random.uniform(.25, .5)) + silence(.006)
    save("shuffle", riffle)
