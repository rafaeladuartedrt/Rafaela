# Trilha leve e emocional + efeitos que reforçam cada ação. Frames em tempo das cenas originais (o ajuste de ritmo é aplicado).
import numpy as np, wave, sys, json
SR = 48000; FPS = 30
L = json.loads(sys.argv[2])
S = {'s1': 0}; S['s2'] = L['s1']; S['s3'] = S['s2'] + L['s2']; S['s4'] = S['s3'] + L['s3']; S['s5'] = S['s4'] + L['s4']
TOTAL = S['s5'] + L['s5']; n = int(TOTAL / FPS * SR) + 1
rng = np.random.default_rng(23)
mus = np.zeros((n, 2)); sfx = np.zeros((n, 2))
W = L.get('warp', {})
def src2out(sc, fr):
    out = 0.0; src = 0.0
    for a_, b_, sp_ in W.get(sc, []):
        if fr <= a_: return out + (fr - src)
        out += a_ - src; src = a_
        if fr <= b_: return out + (fr - a_) / sp_
        out += (b_ - a_) / sp_; src = b_
    return out + (fr - src)
G = lambda sc, fr: (S[sc] + src2out(sc, fr)) / FPS

# ---------- síntese ----------
def env(L_, tau, att=0.003):
    t = np.arange(L_) / SR; e = np.exp(-t / tau); a = int(att * SR)
    if a: e[:a] *= np.linspace(0, 1, a)
    return e
def add(buf, t0, sig, pan=0.0, g=1.0):
    i = int(t0 * SR)
    if i >= n or i < 0: return
    sig = sig[: n - i] * g
    l = np.cos((pan + 1) * np.pi / 4) * 1.414; r = np.sin((pan + 1) * np.pi / 4) * 1.414
    buf[i:i + len(sig), 0] += sig * l; buf[i:i + len(sig), 1] += sig * r
midi = lambda m: 440 * 2 ** ((m - 69) / 12)
def lp(x, a):  # passa-baixa de 1 polo (vetorizado em blocos)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc += a * (x[i] - acc); y[i] = acc
    return y
def band_noise(d, f0, f1, q=.35):
    L_ = int(d*SR); out = np.zeros(L_); hop = 1024; win = np.hanning(2048)
    for k in range(0, L_, hop):
        seg = rng.standard_normal(2048)*win; fc = f0 + (f1-f0)*(k/max(L_, 1))
        X = np.fft.rfft(seg); fr = np.fft.rfftfreq(2048, 1/SR); X *= np.exp(-.5*(np.log(fr+1)-np.log(fc))**2/q**2)
        y = np.fft.irfft(X); e = min(k+2048, L_)-k; out[k:k+e] += y[:e]
    return out/(np.max(np.abs(out))+1e-9)
# piano suave: parciais com decaimento diferente e leve desafinação
def piano(f, d=2.4, vel=1.0):
    L_ = int(d*SR); t = np.arange(L_)/SR; s = np.zeros(L_)
    for k, (amp, tau) in enumerate([(1, 1.4), (.45, .8), (.22, .45), (.12, .3), (.06, .2)], start=1):
        fk = f * k * (1 + .0004 * k * k)
        s += amp * np.sin(2*np.pi*fk*t) * np.exp(-t/tau)
    s *= env(L_, 10, .006)
    hammer = .15 * band_noise(.03, 2000, 1500, .6) * env(int(.03*SR), .008, .0005)
    s[:len(hammer)] += hammer
    return s * vel * .5
def pad(fs, d, att=.8, rel=1.0):
    L_ = int(d*SR); t = np.arange(L_)/SR; s = np.zeros(L_)
    for f in fs:
        for dt in (1, 1.003, .997): s += np.sin(2*np.pi*f*dt*t + dt*7) + .15*np.sin(4*np.pi*f*dt*t)
    e = np.ones(L_); a = min(int(att*SR), L_//2); r = min(int(rel*SR), L_//2)
    e[:a] = np.linspace(0, 1, a)**2; e[-r:] *= np.linspace(1, 0, r)**2
    return s * e / (len(fs) * 3)
def whoosh(d=.5, f0=500, f1=2600, q=.35):
    s = band_noise(d, f0, f1, q); return s*np.sin(np.linspace(0, np.pi, len(s)))**2
def click():
    L_ = int(.04*SR); t = np.arange(L_)/SR
    return np.sin(2*np.pi*2600*t)*env(L_, .005, .0003) + .4*rng.standard_normal(L_)*env(L_, .0015, .0002)
def pop(f0=380, f1=980, d=.12):
    L_ = int(d*SR); t = np.arange(L_)/SR; f = f0+(f1-f0)*(1-np.exp(-t/.02))
    return np.sin(2*np.pi*np.cumsum(f)/SR)*env(L_, .035, .002)
def thump(low=58, d=.32):
    L_ = int(d*SR); t = np.arange(L_)/SR; f = low+45*np.exp(-t/.02)
    return np.sin(2*np.pi*np.cumsum(f)/SR)*env(L_, .09, .002) + .25*band_noise(d, 220, 160, .4)*env(L_, .03, .001)
def bonk():  # batida de desenho animado na escada
    L_ = int(.35*SR); t = np.arange(L_)/SR; f = 240*np.exp(-t/.08) + 90
    return .8*np.sin(2*np.pi*np.cumsum(f)/SR)*env(L_, .1, .001) + .5*thump(70, .35)
def boing(f0=260, f1=640, d=.28):
    L_ = int(d*SR); t = np.arange(L_)/SR; f = f0 + (f1-f0)*np.sin(np.pi*t/d) * (1 + .08*np.sin(2*np.pi*14*t))
    return np.sin(2*np.pi*np.cumsum(f)/SR)*env(L_, .12, .003)
def chime(f=1318.5, d=1.4):
    L_ = int(d*SR); t = np.arange(L_)/SR
    return (np.sin(2*np.pi*f*t) + .5*np.sin(2*np.pi*f*2.01*t)*np.exp(-t/.3) + .3*np.sin(2*np.pi*f*3*t)*np.exp(-t/.15))*env(L_, .5, .004)
def ding():  # notificação
    a = chime(1760, .9); b = np.concatenate([np.zeros(int(.09*SR)), chime(2349, .8)]); m = max(len(a), len(b))
    return .7*np.pad(a, (0, m-len(a))) + .5*np.pad(b, (0, m-len(b)))
def question():  # "hum?": dois tons subindo
    a = pop(420, 520, .14); b = pop(560, 880, .18)
    return np.concatenate([a, np.zeros(int(.04*SR)), b])
def focus():  # clique de foco de câmera
    return np.concatenate([click()*.8, np.zeros(int(.05*SR)), click()*.6])
def muffle(d=1.4):  # visão perdendo nitidez: ruído grave e ondulante
    s = band_noise(d, 260, 160, .5); t = np.arange(len(s))/SR
    return s * (.6 + .4*np.sin(2*np.pi*2.2*t)) * np.sin(np.linspace(0, np.pi, len(s)))
def blip(f):  # "voz" da conversa
    L_ = int(.07*SR); t = np.arange(L_)/SR; ff = f*(1 + .15*np.sin(2*np.pi*30*t))
    return np.sin(2*np.pi*np.cumsum(ff)/SR)*np.sin(np.pi*t/(.07))*.8
def tapestop(d=.28):  # som de fita parando, termina no corte
    L_ = int(d*SR); t = np.arange(L_)/SR; f = 520*(1 - t/d)**2 + 40
    s = np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*.3 + np.sin(2*np.pi*np.cumsum(f)/SR)
    return s * (1 - t/d) * .5
def typing(k=8, gap=.055):
    out = np.zeros(int((k*gap + .05)*SR))
    for i in range(k):
        c = click()*(.6 + .4*rng.random()); j = int(i*gap*SR + rng.integers(0, 400)); out[j:j+len(c)] += c[: len(out)-j]
    return out
def grumble(d=.45):
    L_ = int(d*SR); t = np.arange(L_)/SR; f = 110 + 20*np.sin(2*np.pi*9*t)
    return np.sin(2*np.pi*np.cumsum(f)/SR) * (.5 + .5*np.sign(np.sin(2*np.pi*12*t))) * np.sin(np.pi*t/d) * .6
def slide_up(d=.7, f0=300, f1=1200):  # assobio subindo (escada vira rampa)
    L_ = int(d*SR); t = np.arange(L_)/SR; f = f0 + (f1-f0)*(t/d)**1.3
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.sin(np.pi*t/d) * .6
def fall(d=.4, f0=1500, f1=400):  # assobio de queda
    L_ = int(d*SR); t = np.arange(L_)/SR; f = f0 + (f1-f0)*(t/d)
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.sin(np.pi*t/d)**.5 * .45
def roll(d=1.2):  # rodas subindo a rampa
    s = band_noise(d, 180, 260, .4); t = np.arange(len(s))/SR
    return s * (.7 + .3*np.sin(2*np.pi*18*t)) * np.sin(np.pi*t/d) * .6
def rumble(d=.9):
    s = band_noise(d, 70, 120, .5); t = np.arange(len(s))/SR
    return s * (.6 + .4*rng.random(len(s))**8) * np.sin(np.linspace(0, np.pi, len(s)))
def crash(d=.8):
    s = band_noise(d, 900, 300, .7) * env(int(d*SR), .18, .002)
    return s + 1.2*thump(52, d)

# ---------- TRILHA (pop leve e animado, 150 BPM no grid de 12 frames) ----------
BEAT = 12 / FPS; E8 = BEAT / 2; E16 = BEAT / 4
OFF = (int(S['s3']) % 12) / FPS
def pluck(f, d=.45, bright=1.0, vel=1.0):  # serra filtrada: harmônicos agudos decaem mais rápido
    L_ = int(d*SR); t = np.arange(L_)/SR; s = np.zeros(L_)
    for k in range(1, 14):
        if f*k > 12000: break
        s += ((-1)**k / k) * np.sin(2*np.pi*f*k*t + .3*k) * np.exp(-t*(6 + 9*k/bright))
    return s * env(L_, d*.6, .002) * vel * .6
def bassn(f, d=.18):
    L_ = int(d*SR); t = np.arange(L_)/SR
    s = np.sin(2*np.pi*f*t) + .35*np.sin(4*np.pi*f*t)*np.exp(-t/.05) + .15*np.sin(6*np.pi*f*t)*np.exp(-t/.03)
    e = np.ones(L_); a = int(.004*SR); r = int(.03*SR); e[:a] = np.linspace(0, 1, a); e[-r:] = np.linspace(1, 0, r)
    return s * e * .7
def kick():
    L_ = int(.3*SR); t = np.arange(L_)/SR; f = 48 + 110*np.exp(-t/.03)
    return np.tanh(1.6*np.sin(2*np.pi*np.cumsum(f)/SR)*env(L_, .13, .001)) + .3*click()[:L_].sum()*0
def clap():
    L_ = int(.22*SR); s = band_noise(.22, 1400, 1200, .5); e = np.zeros(L_)
    for o in (0, .011, .022): i = int(o*SR); e[i:] += env(L_-i, .05 if o == .022 else .006, .0005)
    return s * e * .7
def hat(open_=False):
    d = .2 if open_ else .05; s = band_noise(d, 9000, 9000, .25)
    return s * env(len(s), .07 if open_ else .015, .0005)
def shaker():
    s = band_noise(.07, 6500, 6500, .3); t = np.arange(len(s))/SR
    return s * np.sin(np.pi*t/.07)**2 * .5
CH = {'C': (48, [60, 64, 67]), 'G': (43, [59, 62, 67]), 'Am': (45, [60, 64, 69]), 'F': (41, [60, 65, 69]),
      'Dm': (38, [62, 65, 69]), 'Em': (40, [59, 64, 67])}
BRIGHT = ['C', 'G', 'Am', 'F']; TENSE = ['Am', 'F', 'Dm', 'Em']; FINAL = ['F', 'G', 'Am', 'G', 'F', 'G', 'C', 'C']
problem = [(G('s2', 10), G('s2', 154)), (G('s3', 0), G('s3', L['cut'])), (G('s4', 0), G('s4', 100)), (G('s5', 0), G('s5', 142))]
in_problem = lambda t: any(a <= t < b for a, b in problem)
final_lift = G('s5', 158); sil0 = G('s3', L['cut']); sil1 = G('s3', L['silEnd'])
HOOK = [0, 2, 4, 2, 7, 4, 2, 0, 0, 2, 4, 7, 9, 7, 4, 2]  # graus (semitons a partir da tônica do acorde)
bar = 0; t = OFF
while t < TOTAL/FPS:
    prob = in_problem(t); fin = t >= final_lift
    ch = (FINAL[bar % 8] if fin else TENSE[bar % 4] if prob else BRIGHT[bar % 4]); root, tri = CH[ch]
    for b in range(4):
        tb = t + b*BEAT
        if sil0 - .05 <= tb < sil1: continue
        intro = tb < G('s1', 28)
        # bateria: bumbo 1 e 3 (4 no final), palma 2 e 4, chimbal no contratempo, shaker em semicolcheias
        if not intro:
            if b in (0, 2) or (fin and b in (1, 3)) or (not prob and b == 3 and bar % 2): add(mus, tb, kick(), 0, .55 if not prob else .4)
            if b in (1, 3) and not prob: add(mus, tb, clap(), .05, .32)
            if b in (1, 3) and prob: add(mus, tb, clap(), .05, .16)
            add(mus, tb + E8, hat(b == 3 and not prob), .3, .14)
            for s_ in range(4): add(mus, tb + s_*E16, shaker(), -.35, .05 + .03*(s_ % 2))
        # baixo em colcheias com oitava saltando
        for s_ in range(2):
            m = root + (12 if (s_ == 1 and not prob) else 0)
            add(mus, tb + s_*E8, bassn(midi(m), E8*.85), 0, .42 if not intro else .25)
        # acordes em stab (contratempo) e arpejo pluck
        add(mus, tb + E8, sum(np.pad(p_, (0, 0)) for p_ in [pluck(midi(n), .25, .7, .5) for n in tri]), 0, .26)
        for s_ in range(2):
            n_ = tri[(b*2 + s_) % 3] + 12
            add(mus, tb + s_*E8, pluck(midi(n_), .3, 1.2, .5), (-.4 if s_ else .4), .16 if prob else .2)
    # gancho melódico nas soluções e no final
    if not prob:
        for j in range(8):
            if (bar + j) % 3 == 2 and not fin: continue
            tj = t + j*E8
            if sil0 - .05 <= tj < sil1: continue
            add(mus, tj, pluck(midi(root + 24 + HOOK[(bar*8 + j) % 16]), .4, 1.6, .7), .15, .2 if not fin else .26)
    t += 4*BEAT; bar += 1
add(mus, final_lift - .6, whoosh(.7, 300, 5000, .5), 0, .25)  # subida para o final
# entra no início, volta com um "drop" depois do silêncio, fecha no fim
g = np.ones(n)
a0 = int(.4*SR); g[:a0] = np.linspace(0, 1, a0)**2
i0 = int(sil1*SR); i1 = int((sil1 + .15)*SR); g[i0:i1] = np.linspace(0, 1, i1-i0)
i2 = int((TOTAL/FPS - .9)*SR); g[i2:] = np.linspace(1, 0, n-i2)**2
mus *= g[:, None]

# ---------- EFEITOS (cada um reforça uma ação) ----------
E = []
def e(sc, fr, sig, pan=0., gg=1.): E.append((sc, fr, sig, pan, gg))
# Abertura
for fr in (2, 6, 10): e('s1', fr, pop(700, 950, .07), -.2, .14)
e('s1', 14, whoosh(.45, 300, 1600), 0, .2); e('s1', 28, thump(60), 0, .5)
e('s1', 28, whoosh(.5, 600, 2600), .3, .16)
for i in range(6): e('s1', 38 + i*1.6, pop(900 + i*60, 1100 + i*60, .05), -.4 + i*.15, .07)
e('s1', 50, fall(.33, 1700, 700), .4, .25); e('s1', 60, boing(240, 560), .4, .38); e('s1', 66, boing(300, 520, .18), .4, .2)
e('s1', 60, whoosh(.6, 500, 3000), 0, .14); e('s1', 92, whoosh(.7, 200, 3600, .45), 0, .3)
e('s1', 112, thump(48), 0, .4); e('s1', 116, pop(500, 900), 0, .16); e('s1', 132, click(), -.3, .25)
# Cena 2: visão
e('s2', 0, whoosh(.5, 2200, 600), 0, .14); e('s2', 12, pop(500, 800), 0, .12)
e('s2', 18, muffle(1.6), 0, .45)
e('s2', 72, whoosh(.8, 250, 1500), 0, .22)
for fr in (96, 108, 120): e('s2', fr, question(), .25, .26)
e('s2', 140, ding(), 0, .3)
e('s2', 154, chime(1568, 1.6), 0, .16); e('s2', 154, whoosh(.6, 500, 2800), 0, .16); e('s2', 156, focus(), 0, .45)
e('s2', 172, whoosh(.7, 2200, 500), 0, .14); e('s2', 186, pop(500, 900), 0, .12)
e('s2', 222, click(), -.3, .4); e('s2', 223, pop(600, 1400), -.3, .26)
e('s2', 250, click(), .2, .4); e('s2', 252, chime(1760, .8), .2, .1)
e('s2', 254, whoosh(.5, 1800, 300), 0, .16); e('s2', 260, whoosh(.6, 600, 2200), 0, .14)
e('s2', 300, click(), .3, .3); e('s2', 302, boing(280, 700), .3, .32); e('s2', 316, whoosh(.6, 300, 3400, .45), 0, .26)
# Cena 3: audição
for fr in (6, 12, 18, 24): e('s3', fr, thump(68), -.1, .45)
e('s3', 32, pop(400, 1100), .2, .22)
for i in range(16):  # vozes da conversa no ritmo da onda
    fr = 36 + i * 2.4
    if fr < L['cut'] - 10: e('s3', fr, blip(300 + 260*rng.random()), rng.uniform(-.6, .6), .16)
e('s3', 64, click(), .3, .4); e('s3', 67, fall(.25, 1200, 500), .2, .2)
e('s3', L['cut'] - 8.4, tapestop(.28), 0, .5)  # termina exatamente no corte
e('s3', L['silEnd'], whoosh(.7, 250, 2600), 0, .22)
e('s3', L['silEnd'] + 18, typing(10, .05), 0, .42); e('s3', L['silEnd'] + 28, typing(10, .05), 0, .36)
e('s3', L['silEnd'] + 48, pop(500, 1100), -.2, .2); e('s3', L['silEnd'] + 56, pop(560, 1250), .2, .2)
e('s3', L['silEnd'] + 82, whoosh(.5, 2000, 500), 0, .14)
for i in range(3): e('s3', L['silEnd'] + 96 + i*2, thump(80 + i*12, .22), (i - 1)*.3, .3)
e('s3', L['silEnd'] + 108, whoosh(.7, 300, 2400), 0, .16)
# Cena 4: mobilidade
for fr in (4, 9, 14, 19): e('s4', fr, pop(480, 620, .07), -.2, .12)
e('s4', 14, pop(), .4, .2)
e('s4', 40, whoosh(.2, 600, 1400), -.3, .12); e('s4', 44, bonk(), -.3, .7)
e('s4', 72, whoosh(.2, 600, 1400), -.3, .14); e('s4', 76, bonk(), -.3, .8); e('s4', 94, grumble(), -.3, .4)
e('s4', 100, slide_up(.75), 0, .35); e('s4', 102, whoosh(.8, 300, 2400), 0, .14)
e('s4', 120, roll(1.25), 0, .5)
e('s4', 160, click(), .4, .4); e('s4', 161, ding(), .4, .26); e('s4', 170, boing(320, 760, .3), .2, .22)
e('s4', 228, whoosh(.6, 2400, 600), 0, .16)
# Cena 5: virada
e('s5', 0, whoosh(.6, 400, 2600), 0, .18); e('s5', 18, pop(450, 750), 0, .14); e('s5', 72, pop(450, 750), 0, .12)
e('s5', 90, rumble(1.1), 0, 1.0); e('s5', 130, crash(.9), 0, .55)
e('s5', 142, whoosh(.6, 400, 2800), 0, .18)
e('s5', 158, fall(.42, 1800, 500), 0, .3); e('s5', 170, thump(56), 0, .7); e('s5', 175, boing(220, 480, .3), 0, .22)
e('s5', 178, fall(.25, 1400, 600), 0, .18); e('s5', 185, thump(90, .25), 0, .4)
e('s5', 206, chime(1568, 1.8), 0, .16); e('s5', 228, click(), .3, .42)
for i in range(90):  # curtidas em cascata
    fr = 230 + 42 * (i / 90) ** 0.65
    e('s5', fr, pop(700 + 500*rng.random(), 1400 + 600*rng.random(), .07), rng.uniform(-.85, .85), .055 + .04*(i/90))
e('s5', 262, chime(2093, 1.4), 0, .12)
for sc, fr, sig, pan, gg in E: add(sfx, G(sc, fr), sig, pan, gg)

# leve "ducking": a trilha cede espaço quando há efeitos fortes
envs = np.abs(sfx).max(1); k_ = int(.08*SR)
envs = np.convolve(envs, np.ones(k_)/k_, 'same')
duck = 1 / (1 + 1.6*np.clip(envs, 0, 1))
def lufs_like(x):  # RMS ponderado simples por janelas de 400 ms (só trechos com som)
    w = int(.4*SR); m = (x**2).mean(1)[: len(x)//w*w].reshape(-1, w).mean(1); m = m[m > 1e-7]
    return 10*np.log10(m.mean() + 1e-12)
MUS_DB = L.get('musDb', -15.0)  # trilha X dB abaixo dos efeitos
mus *= 10 ** ((lufs_like(sfx) + MUS_DB - lufs_like(mus)) / 20)
vox = np.zeros((n, 2))
for sc, fr, path in L.get('voice', []):
    with wave.open(path) as w_:
        v_ = np.frombuffer(w_.readframes(w_.getnframes()), '<i2').astype(float) / 32768
    add(vox, G(sc, fr), v_, 0, 1.0)
if L.get('voice'):
    vox *= 10 ** ((lufs_like(sfx) + L.get('voxDb', 4.0) - lufs_like(vox)) / 20)
    ve = np.convolve(np.abs(vox).max(1), np.ones(int(.12*SR))/int(.12*SR), 'same')
    ve = np.convolve((ve > 1e-3).astype(float), np.ones(int(.25*SR))/int(.25*SR), 'same')  # envelope suave da fala
    mus *= (1 - .6*ve)[:, None]   # trilha cede ~8 dB sob a voz
    sfx *= (1 - .3*ve)[:, None]   # efeitos cedem ~3 dB
mix = mus * duck[:, None] + sfx + vox
s0 = int(G('s3', L['cut'])*SR); s1 = int(G('s3', L['silEnd'])*SR)
fd = int(.006*SR); mix[s0-fd:s0] *= np.linspace(1, 0, fd)[:, None]; mix[s0:s1] = 0.0
mix /= np.max(np.abs(mix)) + 1e-9; mix *= .5
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1)*32767).astype('<i2').tobytes())
print('ok', TOTAL/FPS, 's | silêncio', s0/SR, s1/SR)
