"""LF001 · texto da cabeça em todas as cenas (pedido do dono: muito mais texto do que ele pensa — vozes da cabeça).

M = pensamento dele (branco, manuscrito) · V = voz interior (laranja, itálico) · Wh = sussurros pequenos.
strike = a voz interior é riscada (a partir da viragem, cena 6). Tempos locais de cada cena; coordenadas de ecrã.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib.thoughts import M, V, Wh  # noqa: E402

CENA1 = [  # gancho: chuva de pensamentos logo no 1.º segundo
    M(0.15, 3.0, "it's 4:20…", 1300, 300),
    V(0.45, 3.4, "just one more video.", 1300, 380),
    M(0.8, 3.8, "I have work at 9.", 120, 760),
    V(1.2, 4.2, "5 more minutes.", 1300, 460),
    M(1.6, 4.6, "why am I still awake?", 620, 190),
    V(2.1, 5.0, "this one's funny.", 1320, 560),
    M(2.6, 5.6, "okay. last one.", 160, 870),
    V(3.1, 6.2, "you deserve this.", 1300, 650),
    M(3.8, 6.6, "tomorrow I'll fix everything.", 520, 115),
    V(4.6, 7.2, "monday. fresh start.", 1250, 300),
    M(5.3, 7.3, "…again?", 1520, 400),
    V(8.0, 10.2, "51 times. so what?", 1150, 300),
    M(10.45, 12.0, "who texts at 4am?", 1250, 330),
    Wh(13.2, 19.8, "you're tired", 180, 300),
    Wh(13.8, 19.8, "you've earned it", 260, 620),
    Wh(14.4, 19.8, "start fresh", 120, 840),
    Wh(15.0, 19.8, "not today", 1350, 860),
    Wh(16.0, 19.8, "later", 1520, 250),
]

CENA2 = [
    M(1.3, 3.7, "this time I'm serious.", 130, 700),
    M(2.4, 3.7, "new week. new me.", 1300, 640),
    M(5.2, 7.6, "6 AM. easy.", 90, 350),
    M(7.8, 10.0, "no more excuses.", 80, 600),
    M(10.2, 12.2, "I can do this.", 90, 850),
    V(15.2, 17.2, "sure it is.", 1450, 880, size=40),
    M(19.2, 21.2, "8 hours of sleep. perfect.", 1250, 300),
    M(22.0, 24.8, "tomorrow everything changes.", 120, 820),
    Wh(24.0, 25.8, "we'll see.", 1200, 880),
]

CENA3 = [
    M(1.0, 3.2, "no…", 1150, 300),
    M(1.7, 3.8, "already?", 1200, 380),
    V(2.6, 4.4, "5 more minutes.", 1150, 480),
    M(3.4, 4.4, "it's freezing.", 250, 800),
    V(5.0, 6.6, "just snooze it.", 1300, 300),
    V(6.9, 7.9, "6:09 is fine.", 1300, 380),
    V(8.3, 10.0, "just check messages.", 150, 820),
    M(10.5, 12.0, "okay. getting up.", 150, 900),
    V(11.3, 12.8, "one video.", 1150, 880),
    V(12.4, 13.9, "the gym is crowded anyway.", 150, 820),
    M(13.2, 14.0, "6:47?!", 1200, 280),
    Wh(14.6, 19.8, "you're tired", 180, 320),
    Wh(15.2, 19.8, "next week is better", 120, 620),
    Wh(15.8, 19.8, "nobody will notice", 200, 880),
    Wh(16.4, 19.8, "stay", 1520, 260),
    M(22.6, 24.9, "next Monday. for real.", 1150, 900),
]

CENA4 = [
    M(0.5, 2.4, "next Monday.", 120, 540),
    V(3.0, 4.9, "it's raining anyway.", 120, 900),
    M(5.9, 7.4, "good for Jake.", 120, 540),
    V(8.0, 9.9, "summer is for relaxing.", 120, 900),
    M(10.9, 12.4, "…good for her.", 120, 540),
    V(13.0, 14.9, "you'll start in september.", 120, 900),
    M(15.9, 17.4, "a marathon? him?", 120, 540),
    V(18.0, 19.9, "too late this year.", 120, 900),
    M(20.9, 22.4, "everyone's moving on.", 120, 540),
    V(23.0, 24.9, "january. new year, new you.", 120, 900),
    M(25.9, 27.4, "24 books…", 120, 540),
    M(28.0, 31.0, "what am I doing?", 120, 540),
    Wh(28.4, 31.0, "tomorrow", 560, 190),
    Wh(28.7, 31.0, "monday", 900, 150),
    Wh(29.0, 31.0, "later", 300, 990),
    Wh(29.3, 31.0, "next week", 1480, 990),
    Wh(29.6, 31.0, "someday", 1650, 720),
    Wh(29.9, 31.0, "not now", 1200, 680),
]

CENA5 = [
    M(0.8, 3.0, "how did a whole year pass?", 1250, 300),
    M(2.2, 4.4, "same room. same bed.", 1250, 380),
    V(3.6, 5.6, "one more video.", 1300, 470),
    M(4.8, 6.4, "I said Monday…", 1300, 560),
    V(7.4, 9.2, "charge it. keep going.", 1330, 300),
    M(8.6, 10.0, "…no.", 1330, 380),
    M(18.2, 21.5, "it was always me.", 1290, 680),
]

CENA6 = [  # a viragem: a voz interior passa a ser riscada
    V(0.4, 1.9, "wait. it's 4am.", 1300, 300, strike=1.4),
    V(0.9, 2.1, "go back to sleep.", 1300, 380, strike=1.75),
    M(5.4, 7.2, "one glass. one step.", 1250, 200),
    V(7.0, 8.9, "this won't last.", 1300, 290, strike=8.0),
    V(9.5, 12.0, "you can't even do 10.", 150, 200, strike=11.4),
    M(12.5, 14.2, "keep going.", 150, 290),
    V(14.0, 16.0, "stop.", 700, 200, strike=15.2),
    M(15.6, 16.9, "one more.", 150, 290),
    M(19.8, 21.8, "huh. the sunrise.", 80, 300),
    M(20.6, 21.9, "I never see this.", 80, 380),
    V(22.4, 24.4, "monday is better.", 900, 180, strike=23.9),
    M(25.0, 27.0, "today.", 900, 260),
]

CENA7 = [
    M(1.0, 3.0, "first step.", 1250, 700),
    M(3.0, 5.0, "nothing fancy.", 1250, 780),
    V(4.0, 5.9, "you'll quit by friday.", 1250, 880, strike=5.0),
]
