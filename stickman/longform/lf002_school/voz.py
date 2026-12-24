"""LF002 · voz final por capítulo: Kokoro am_michael, speed 0.95, SEM tratamento (decisão do dono, 23/12/2026).

Gera linha a linha como o `gen_draft.py` (0,5 s entre linhas, [SILENCE n] respeitado) e guarda, por capítulo:
  voz/capNN.wav   áudio cru da Kokoro (24 kHz), sem qualquer processamento
  voz/capNN.json  tempos de cada linha e das legendas (frases partidas em blocos curtos, tempo proporcional às letras)

    python3 longform/lf002_school/voz.py 0 1      # só os capítulos 0 e 1
"""
import json
import os
import re
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 24000
GAP = 0.5


def chapters():
    caps, cur = {}, None
    for line in open(os.path.join(HERE, "narracao.txt")):
        line = line.strip()
        if not line:
            continue
        if line.startswith("## "):
            cur = int(line[3:].split()[0])
            caps[cur] = []
            continue
        caps[cur].append(line)
    return caps


def sub_chunks(text, maxc=52):
    """Parte uma linha em legendas curtas (por frase; frases longas pelas vírgulas/reticências)."""
    text = text.replace("a.m.", "a\u2024m\u2024").replace("p.m.", "p\u2024m\u2024")   # não partir «a.m.»
    sents = re.findall(r'[^.!?…]+(?:\.\.\.|[.!?…]+)?["”]?\s*', text)
    sents = [x.replace("\u2024", ".") for x in sents]
    out = []
    for s in (x.strip() for x in sents):
        if not s:
            continue
        if len(s) <= maxc:
            out.append(s)
            continue
        parts = re.split(r'(?<=[,;])\s+|(?<=\.\.\.)\s+', s)
        cur = ""
        for p in parts:
            if cur and len(cur) + len(p) + 1 > maxc:
                out.append(cur)
                cur = p
            else:
                cur = (cur + " " + p).strip()
        if cur:
            out.append(cur)
    # fundir restos minúsculos
    res, carry = [], ""
    for c in out:
        c = (carry + " " + c).strip() if carry else c
        carry = ""
        if len(c) < 12 and c.endswith(","):          # "Sometimes," vai com a frase seguinte
            carry = c
        elif res and len(c) < 12 and len(res[-1]) + len(c) < maxc + 8:
            res[-1] = res[-1] + " " + c
        else:
            res.append(c)
    if carry:
        res.append(carry)
    return res


def main():
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(HERE, "ttsm", "kokoro-v1.0.onnx"), os.path.join(HERE, "ttsm", "voices-v1.0.bin"))
    caps = chapters()
    want = [int(a) for a in sys.argv[1:]] or sorted(caps)
    os.makedirs(os.path.join(HERE, "voz"), exist_ok=True)
    for c in want:
        out, t, lines = [], 0.0, []
        for line in caps[c]:
            m = re.match(r"\[SILENCE ([\d.]+)\]", line)
            if m:
                s = float(m.group(1))
                out.append(np.zeros(int(SR * s), np.float32))
                t += s
                continue
            a, _ = k.create(line, voice="am_michael", speed=0.95, lang="en-us")
            a = a.astype(np.float32)
            # início/fim reais da fala (sem o silêncio que a Kokoro deixa nas pontas)
            env = np.abs(a) > 0.01
            i0 = int(np.argmax(env)) if env.any() else 0
            i1 = len(a) - int(np.argmax(env[::-1])) if env.any() else len(a)
            t0, t1 = t + i0 / SR, t + i1 / SR
            chunks = sub_chunks(line)
            n = sum(len(x) for x in chunks)
            subs, u = [], t0
            for ch in chunks:
                d = (t1 - t0) * len(ch) / n
                subs.append(dict(t0=round(u, 3), t1=round(u + d, 3), text=ch))
                u += d
            lines.append(dict(t0=round(t0, 3), t1=round(t1, 3), text=line, subs=subs))
            out.append(a)
            t += len(a) / SR
            out.append(np.zeros(int(SR * GAP), np.float32))
            t += GAP
        audio = np.concatenate(out) if out else np.zeros(1, np.float32)
        sf.write(os.path.join(HERE, "voz", f"cap{c:02d}.wav"), audio, SR)
        json.dump(dict(cap=c, dur=round(len(audio) / SR, 3), lines=lines),
                  open(os.path.join(HERE, "voz", f"cap{c:02d}.json"), "w"), indent=1, ensure_ascii=False)
        print(f"cap {c}: {len(audio) / SR:.1f} s, {len(lines)} linhas")
        for ln in lines:
            print(f"   {ln['t0']:6.2f}-{ln['t1']:6.2f}  {ln['text'][:70]}")


if __name__ == "__main__":
    main()
