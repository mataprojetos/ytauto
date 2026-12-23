# LF002 · storyboard dos caps. 0 e 1 (fase 1, 23/12/2026)

Folha: `out/cap01_storyboard.png` (frames soltos em `out/cap00_sb/`, `out/cap01_sb/`). Motor final, 1920×1080:
`lib2/r3d` + `lib2/dress` + `lib2/sets` + cenários novos em `sets_lf.py`. Script: `lf002.py --cap 0,1 --sb`.
Tempos = vídeo completo. Voz Kokoro `am_michael` 0.95 já gerada para o cap. 1 (`voz/cap01.wav`, 48,0 s, sem
tratamento); as legendas da folha são as reais, sincronizadas frase a frase.
Ethan = azul (portadas/porta azuis), Ryan = vermelho (capuz, portadas vermelhas). 16 anos: ossos ×0,92 e membros
mais finos (`dress.age("16")`), a cabeça fica do mesmo tamanho. Nome no canto só nos planos de uma personagem.

| # | Tempo | Plano / câmara | Ação | Som ambiente (fase 2) |
|---|---|---|---|---|
| 0.1 | 0:00–0:03.6 | Negro | Linha verde do ECG a varrer, bip a ~65 bpm | só o bip |
| 0.2 | 0:03.6–0:06.6 | Quarto de hospital na penumbra, dos pés da cama, aproximação lenta | Homem deitado, cara escondida; luz da lua e verde do monitor | bip + zumbido baixo do hospital |
| 0.3 | 0:06.6–0:10.5 | Mesmo quarto, mais perto | A porta abre-se (luz quente do corredor), um médico de bata entra e pára ao lado da cama, inclina-se; fade a negro | porta, passos leves |
| 0.4 | 0:10.5–0:13 | Negro | Cartão **12 YEARS EARLIER** | silêncio |
| 1.1a | 0:13–0:15.1 | ETHAN · plano médio à porta de casa | Sai de casa e desce o degrau | pássaros, rua calma |
| 1.1b | 0:15.1–0:16.6 | RYAN · no quintal dele, junto à cerca | Acena para o Ethan | idem |
| 1.1c | 0:16.6–0:18.2 | Geral da rua, de lado (a cerca lê-se) | As duas casas lado a lado; o Ethan atravessa o relvado até à cerca | idem |
| 1.2 | 0:18.2–0:24.6 | Baixo, do lado do Ryan, junto ao buraco | O Ethan passa de gatas pelo buraco (estacas partidas), o Ryan agachado estende-lhe a mão, levanta-o e correm | idem + erva |
| 1.3 | 0:24.6–0:27.8 | Por trás, no caminho da escola | Os dois lado a lado, de mochila, entre colegas | vozes de alunos ao longe |
| 1.4 | 0:27.8–0:28.7 | Autocarro por dentro, do corredor | No mesmo banco (Ethan à janela), paisagem a passar | motor do autocarro |
| 1.5 | 0:28.7–0:32.9 | Traseiras da mercearia, fim de tarde | Tabela torta, aro dobrado, rede rasgada; o Ryan lança, a bola bate no aro e ressalta, o Ethan ri-se | bola (ressalto), cidade baixa |
| 1.6 | 0:32.9–0:39.5 | Noite, telhado, por trás e acima | Sentados no parapeito, pernas para fora, a cidade toda acesa | cidade à noite muito baixa, vento leve |
| 1.7 | 0:39.5–0:42.8 | Por cima dos ombros, teleobjetiva a apertar | Ao longe, numa colina: o hospital velho com a cruz vermelha | idem |
| 1.8 | 0:42.8–0:47.6 | ¾ por trás, do lado do Ryan | «One day, we'll be doctors…»: o Ryan aponta para o hospital; o Ethan vira-se | idem |
| 1.9 | 0:47.6–0:54.2 | De frente (cá fora, no ar), os dois virados um para o outro | O Ethan ri-se («You'd faint…»); «Then you'll have to catch me.» e o Ryan estende a mão | idem |
| 1.10 | 0:54.2–1:03 | Por trás, contra a cidade; recua e sobe | **Aperto de mão** (imagem-chave, volta nos caps. 4 e 8); soltam e ficam a olhar a cidade; fade | idem, a apagar |

Notas:
- No telhado, as falas ficam num plano a dois (sem nome no canto): com os dois sentados lado a lado não há
  enquadramento de uma só personagem que não pareça forçado. Os nomes apresentam-se nos planos 1.1a/1.1b.
- No cap. 0 não há nomes nem caras (o homem é o Ryan e o médico o Ethan, só se percebe no cap. 7/8).
- Fase 2: movimento verificado com `--check`, ambiente baixo por código, sem música.
