# Stickman: notas para o Claude (projeto SEPARADO do Whatifaholic)

Responde em português de Portugal. Os vídeos são em inglês (só texto curto no ecrã).
**As regras do Whatifaholic (CLAUDE.md da raiz) NÃO se aplicam aqui**, exceto não pôr credenciais no repositório.

## O que é
- Canal: **@ThePsychArena** (marca discreta no canto superior esquerdo, por cima das faixas).
- Canal de Shorts no estilo da trend "quem ganha?": bonecos simples (stickmen) de capuz que representam traços de personalidade
  (Motivation, Discipline, Obsession; às vezes Anger, Ego, Overthinking, Laziness) numa prova até só um vencer.
- Estilo visual livre de cópia direta: bonecos simples são um estilo comum; personagens, provas e títulos são nossos.

## Formato (decisão do dono)
- ~30 s, 1080×1920, **sem voz**. Só animação, texto curto no ecrã e música.
- **Drop da música aos ~17 s**, a coincidir com o momento decisivo.
- Estrutura: 0–2 s título "A vs B vs C" com a prova já a decorrer · 2–10 s alguém fraqueja · 10–16 s crise/tensão máxima ·
  ~17 s momento decisivo (drop) · 17–28 s consequência épica · 28–30 s frase-lição curta e corte seco.

## Estilo aprovado (EP #001 climb, v6)
- Fundo preto; 4 faixas com o nome a vermelho, % + barrinha na cor da personagem; percurso inteiro à vista
  (linha fina de ponta a ponta que anda por baixo de quem avança — "escada rolante"); meta só aparece nos últimos ~2 s.
- Bonecos néon, uma cor por personagem (Anger vermelho, Obsession roxo, Discipline ciano, Motivation laranja), muitas partículas.
- Obstáculos explicam quem pára; quem pára perde o movimento da linha. Vencedor chega ~2 s antes do fim.
- Pensamentos nascem a crescer da cabeça, ficam por cima e caem para trás para o chão.
- Pulsação ao BPM da música (`lib/beats.py` deteta BPM/drop/batidas); drop do vídeo aos 17,0 s.
  **Música: SEMPRE a do Stakillaz** (`music/stakillaz.mp3`) nas pré-visualizações e no cronometrar dos vídeos (pedido do dono, 29/11/2026);
  não usar as faixas de `music_testes/` salvo pedido explícito.
  Música do dono em `music/` (`music/stakillaz.mp3` está no repositório, a pedido do dono: drop no segundo 20,97 → começar aos 3,97 s); o render gera pré-visualização com música e indica o segundo de início.

## Estilo NÉON (opção, pedido do dono, 01/12/2026; #005 crowd)
- Alternativa ao estilo das faixas: uma cena só, fundo preto profundo, chão subtil com **reflexo** dos bonecos,
  bonecos néon com brilho e sombra escura à volta (leem-se sobre luz), uma cor por personagem, **diferente das
  referências** (pedido do dono, v2): YOU verde néon; multidão fria (Fear azul gelo, Doubt índigo, What Will They Think
  prata, Not Good Enough verde-água); aliados quentes (Motivation laranja, Discipline vermelho elétrico, Obsession magenta).
- Luz da porta (v3, aprovado pelo dono): contraluz completo, sem cortes; pela frincha vê-se o "sonho" (céu dourado,
  sol no horizonte, colinas, poeira a subir) e saem raios em leque por trás dos bonecos (explodem no drop).
  Os bonecos leem-se por terem silhueta escura em degradê e por apagarem o brilho à sua volta.
  **Brilho moderado** (v4, pedido do dono): o sonho fica escurecido (~50 % de preto por cima), raios suaves;
  nomes com contorno escuro para se lerem sobre a luz.
- Brilho: usar `fx.add_glow_hq` (vírgula flutuante, halo apertado + largo, com dithering) e `fx.add_grain` no frame
  final; o `add_glow` antigo de 8 bits faz manchas/bandas nas zonas grandes de luz (queixa do dono, v4).
  Com grão, recomprimir no fim (x264 slow, crf 21, `-tune grain`) para o mp4 ficar ~25 MB.
- Drop vistoso (v2): aliado cai do céu num relâmpago, aterra de joelho, onda de choque no chão, riscos radiais,
  tremor, zoom-murro; antes do drop o letreiro apaga-se. Efeitos em `neon.lightning/shockwave/speed_lines`.
- Zooms de câmara (v6, pedido do dono): aproximar devagar na crise (porta quase fechada, ~1,5x na frincha e no YOU
  de joelhos), recuar de golpe para o plano geral ~0,15 s antes do impacto do drop, avançar um pouco em cada solavanco
  do clímax e entrar na luz no fim. Títulos, contador e marca ficam fixos no ecrã (desenhados depois do zoom).
- O drop pode ser mais tarde (ex.: 20,97 s = drop da música → música a começar no 0,00 s), se o dono pedir.
- Frase final introspetiva, validada pelo dono antes (dar-lhe opções), na letra do canal (Oswald Bold).
  Fica AO CENTRO, escrita dentro da luz (`neon.phrase_line`: letras escuras + palavra-chave a cor forte), com a câmara a
  avançar para a porta aberta e a cena viva por trás; nunca sozinha num fundo preto. #005: "THE LOUDEST VOICES / WERE IN YOUR HEAD."
- Nome pequeno por cima de cada um (em linhas alternadas se houver fila); títulos de narração no topo em letra fina
  espaçada (Inter Light, `core.THIN`), ex.: "FEAR JOINS.", com contador "DAY N" pequeno por baixo; pensamentos curtos em itálico.
- Código: `lib/neon.py` (fundo, chão, `reflect`, `neon_title`, `day_counter`, `name_tag`, `thought`, `push_left`,
  `kneel_push`, `fall_back_right`); `draw_text(..., font=THIN, italic=True)`. Exemplo: `videos/005_crowd.py`
  (porta "YOUR DREAM": a frincha de luz é o placar). Texto fora da coluna dos botões (x ≤ ~905) e acima dos 18% de baixo.
- Vista de FRENTE (#006 worstday, `videos/006_worstday.py`): YOU branco CENTRADO (v3, pedido do dono; antes x≈470) com a
  barra por cima da cabeça; títulos mais abaixo (base y≈470); depois da Discipline a barra sobe e desce aos esticões
  (a sobreviver) e com a Obsession sobe até cima; frases com néon extra por trás (YOU: halo azulado); discos de néon com nome (`neon.Barbell` com flexão/inclinação,
  `neon.plate` = disco a 3/4) encaixam um a um e a barra verga; braços tremem (tremor ∝ nº de discos).
  Poses `neon.front_hold_pose` (joelhos/cotovelos para fora, braços alongados 1,35x) e `neon.front_stand`;
  `neon.figure` = boneco com silhueta escura (antes estava dentro do #005); `neon.god_rays` = raios em leque.
  Aliados atrás do YOU, um de cada lado. **v2 (pedido do dono, 02/12/2026):** letra e néons do CANAL, não os da
  referência: títulos Oswald Bold cinzento + palavra-chave a dourado (`ui.fit_title`, '|' marca o dourado), "DAY N" e
  nomes a vermelho com triângulo (`ui.draw_tag`), pensamentos `ui._neon_thought` (maiúsculas, a vibrar ao BPM);
  bonecos `stick.draw_figure` (traço fino, cabeça a brilhar, sem silhueta escura) nas cores do #001
  (Discipline ciano, Obsession roxo, Motivation laranja). **Sem relâmpago:** o aliado cai a pique com rasto
  (`neon.fall_streak`) e parte o chão de VIDRO (`neon.glass_cracks`: rachas que aparecem e somem em ~1 s + estilhaços).
  **Fim (v4, escolha do dono):** frase introspetiva + pedido de follow ao centro, por baixo do título, com faixa escura
  suave por trás (cena viva): "YOU DON'T NEED MOTIVATION. / YOU NEED A REASON." + "FOLLOW IF YOU'RE STILL LIFTING."
  (dar sempre opções ao dono antes de fazer).

## Produção
- **Tudo por código** (pycairo/numpy + ffmpeg). **Zero créditos do Higgsfield.**
- **Sem música no ficheiro final:** o dono junta o som (do autor que ele escolhe) na app do YouTube. O vídeo sai mudo
  ou só com efeitos sonoros mínimos, cronometrado para o drop cair aos 17 s. Indicar ao dono o segundo da música a usar.
- Nada de automatismos nem envio para o YouTube: o vídeo é entregue ao dono como ficheiro (pasta `stickman/out/`, não versionar mp4 grandes se não for preciso).
- Código partilhado em `stickman/lib/`, um script por vídeo em `stickman/videos/NNN_nome.py`.
- Poses em `lib/stick.py`: subida/pedra, flexões, elevações, picareta, corrida, socos e **peso morto** (`deadlift_pose`/`deadlift_bar`, #005).
  O #005 (`videos/005_lift.py`) tem também títulos que mudam com a história, contador "DAY N", kg por cima de cada um e frase final por cima da ação (sem parar o vídeo, a pedido do dono).

## Entrega final (pedido do dono, 28/11/2026)
Sempre que um vídeo fica fechado e é hora de publicar, entregar SEMPRE, separados e prontos a copiar:
1. **Título** (personagens "A vs B vs C…: <prova>" + emoji + 2–3 hashtags; **máximo 100 caracteres**, contar antes de entregar).
2. **Descrição** (uma linha curta por personagem com o que lhe aconteceu, "Only one…", pergunta final "Which one are you? 👇", hashtags).
3. **Etiquetas** (separadas por vírgulas, incluir "ThePsychArena").
4. **Comentário para fixar** (reflexivo: uma ideia/lição curta sobre o que o vencedor mostra, tom pessoal; não listar as personagens).
Mais: vídeo sem música + pré-visualização com música e o segundo da música a usar na app.
**Capa: só se o dono pedir** (decisão do dono, 02/12/2026); por omissão não fazer capa.
Guardar o texto em `stickman/out/NNN_nome_post.md`. Exemplo: `out/001_climb_post.md`.
