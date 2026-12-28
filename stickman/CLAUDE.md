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
- **Drop flexível** (decisão do dono, 02/12/2026): não tem de ser aos 17 s. Cada vídeo escolhe o momento do drop conforme a história (mais cedo ou mais tarde) e a música escolhida; o drop coincide sempre com o momento decisivo. ~17 s é só a referência habitual.
- Estrutura: 0–2 s título "A vs B vs C" com a prova já a decorrer · 2–10 s alguém fraqueja · 10–16 s crise/tensão máxima ·
  momento decisivo = drop (por omissão ~17 s; ajustar à história) · 17–28 s consequência épica · 28–30 s frase-lição curta e corte seco.

## Estilo aprovado (EP #001 climb, v6)
- Fundo preto; 4 faixas com o nome a vermelho, % + barrinha na cor da personagem; percurso inteiro à vista
  (linha fina de ponta a ponta que anda por baixo de quem avança — "escada rolante"); meta só aparece nos últimos ~2 s.
- Bonecos néon, uma cor por personagem (Anger vermelho, Obsession roxo, Discipline ciano, Motivation laranja), muitas partículas.
- Obstáculos explicam quem pára; quem pára perde o movimento da linha. Vencedor chega ~2 s antes do fim.
- Pensamentos nascem a crescer da cabeça, ficam por cima e caem para trás para o chão.
- **Pulsação visível ao ritmo da música em TODOS os vídeos** (regra do dono, 04/12/2026): usar as batidas reais de
  `lib/beats.py` (`BeatSync.from_audio`; instalar `librosa` se faltar) e fazer a batida notar-se nos gráficos o vídeo todo:
  brilho dos bonecos/objetos/títulos a pulsar em cada batida, zoom-murro leve (1–3 %) no tempo forte, riscos de velocidade
  e luzes do cenário a piscar ao ritmo; contida antes do drop, muito mais forte no drop e depois (flash curto, tremor no
  tempo forte, partículas em cada batida). Nada epilético: flashes curtos e moderados. Referência: `videos/008_dream.py`.
- Pulsação ao BPM da música (`lib/beats.py` deteta BPM/drop/batidas); drop do vídeo no segundo escolhido para esse vídeo (indicar sempre ao dono o segundo do vídeo e o segundo de início da música na app).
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
- **Corrida dos sonhos (#008 dream, `videos/008_dream.py`)**: néon em 4 faixas horizontais com cidade em parallax
  (`lib/city.py`: prédios com aro néon, janelas em 2 grupos a piscar em batidas alternadas, candeeiros a bater, riscos de
  velocidade); estrela dourada com asas e "DREAM" (`neon.dream_star`) que foge à frente de cada um, medidor "GAP 12 m";
  poses `stick.hands_on_knees_pose`, `arms_up`, `reach_arm`, `hold_front`, `reflect_pose` (reflexo na estrada).
  v2/v3 (pedido do dono): **cores e letras do #005 lift** (Ego rosa-vermelho, Motivation amarelo, Discipline ciano,
  Obsession roxo; nomes a vermelho em Oswald, valores grandes na cor da personagem com néon, título Oswald metalizado
  prata + palavra-chave dourada, pensamentos em Oswald na cor da personagem); **foco de luz de teatro** (cone de cima +
  elipse no chão, resto da faixa escurece) em quem diz uma frase; **imagem descida** (título a começar ~y 240, faixas
  505–1570) porque o topo fica tapado em muitos telemóveis. Final v3 (32 s): zoom a mergulhar na cabeça da Obsession ->
  **cena em primeira pessoa** (`lib/fpv.py`: estrada néon em perspetiva, braços a balançar, candeeiros/riscos a bater,
  visão em túnel) com a mensagem ao fundo da estrada a crescer; as linhas **somam-se** (nenhuma sai):
  "MORE WILL NEVER / BE ENOUGH. / WHICH ONE ARE YOU?" e depois pop-up LIKE -> LIKED e FOLLOW -> FOLLOWING ✓.
  Stakillaz a começar aos 3,97 s (drop 17,00 s).
- **Formato FPV 3D (#009 jump, `videos/009_jump_fpv.py`)**: o espectador É a personagem. `lib/cam3d.py` = câmara
  3D reutilizável (mundo em metros, yaw/pitch/roll, `project` vetorizado, `line/polyline/poly` com recorte no plano
  próximo, `billboard` para pôr bonecos 2D no mundo, `head_motion` respiração/balanço, `shake`, `step_bob`).
  Cena: telhados como caixas (`Box`: faces escuras, janelas em 2 grupos a piscar à batida, aro néon), cidade em grelha
  60 m abaixo (ruas, candeeiros, carros), skyline em anel, estrelas; pernas/pés em 3D, braços no ecrã (`arm_2d`),
  mãos no chão em 3D. Superfícies opacas apagam o brilho por trás (`occlude`), senão as luzes atravessam paredes.
  Canais da câmara por chaves `pchip` (YAW/PITCH/ROLL/LEAN/FOCAL); rolar = pitch a dar 360°. Render em paralelo
  (segmentos por processo, tudo função de t) ~3,5 min. Texto desenhado depois do zoom-murro.
  Cores: Motivation azul, Fear roxo, Ego azul elétrico, Discipline dourado. Frase: "WOULD YOU RISK IT ALL / FOR YOUR DREAM?".
  v2 (pedido do dono): **sem olhar para trás durante o salto** (a câmara olha para o vazio e depois para a aterragem);
  **prédios mais bem feitos**: janelas em grelha por andar (`Box`; `detail=True` nos prédios perto = janelas 3D com
  caixilho, vidros apagados, linhas de andar e cornija), faces laterais mais escuras e degradê vertical, faixas néon
  nos cantos, andares recuados e antenas com luz vermelha a piscar à batida; prédio de destino com muro baixo de aro
  rosa, juntas no chão, ar condicionado com ventoinha (`Fan`), depósito de água (`Prism`), antena e letreiro vertical
  "HOTEL" (`Sign`). Sapatilhas vistas de cima (`_shoe_pts`) e calças como faixas; braços no salto a abanar ao vento.
  v3 (pedido do dono): **selfie** depois de aterrar (24,15–26,15 s): a câmara vira-se para a personagem principal
  (boneco branco, braço esticado para a câmara, a outra mão a acenar), Discipline a acenar do outro lado,
  texto "THANK YOU, / DISCIPLINE."; frase final mais cedo (26,44 s e 27,22 s, logo a seguir à porta abrir).
  v4 (pedido do dono): gancho "DON'T LOOK DOWN." **vermelho, a tocar como alarme** (abanões rápidos em rajadas,
  a piscar, triângulo de aviso por cima: `warning`, `label(rot=...)`); frase final **centrada** em W/2 (não deslocar
  para a esquerda) e mais pequena (80) para caber com o crescimento.
  v5 (pedido do dono: o vídeo coerente com a capa `videos/009_jump_thumb.py`): **corpo coerente** — braços como
  mangas escuras com contorno branco fino (`sleeve`, `open_hand`, `fist`), iguais às calças; tronco visto de cima
  quando se olha para baixo (`draw_torso`); gancho enquadrado como a capa (a pique, pés na beira, cantos vermelhos)
  com seta tracejada até à estrada e "60 m" lá em baixo (`depth_marker`). Capa: mesma cena + "DON'T / LOOK DOWN".
- **FPV no ringue (#010 getup, `videos/010_getup_fpv.py`)**: X-COOL a começar no 0 (drop 14,69 s). `lib/ring.py` =
  ringue de boxe néon 3D reutilizável (`Arena`: treliça com latas de luz a piscar em 2 grupos, cubo pendurado,
  bancadas em anel com cabeças/telemóveis/flashes, varanda néon, lona e cordas néon, feixes dos holofotes e poças de
  luz com alvos que mudam à batida) + corpo próprio no estilo do #009 (`glove` luva vista por trás com traço branco,
  `forearm`, `open_hand`, `count_hand` n dedos), `lean_figure`/`lean_pose` (boneco inclinado sobre ti visto do chão:
  a cabeça cai no ponto dado, braços quase esticados), `label`, `burst` (faíscas), `shards`/`shatter_text` (número a
  estilhaçar), `dizzy` (visão desfocada/dupla) e `vignette`. Tempo "esticado" (`amb`) na contagem em câmara lenta.
  Luta coreografada por batidas (`FIGHT`: socos teus no tempo forte, bloqueios, esquivas com a câmara a inclinar).
  Cores: EXCUSES vermelho-escuro, Fear roxo, Ego azul elétrico, Drugs verde ácido (só luz verde, nada de drogas reais),
  Motivation azul, Discipline dourado. Frase: "HOW MANY TIMES / WOULD YOU / GET UP?". Render ~4 min (4 processos).
  v2 (pedido do dono): **um personagem de cada vez**: deitado, a câmara vira a cabeça para cada voz (`SHOTS`: FEAR à
  esquerda, EGO à direita, DRUGS aos pés, MOTIVATION fora das cordas com zoom; árbitro só quando olhas para cima),
  vozes em 3D (billboards) com reflexo na lona, arrasto de movimento nas viragens (`ring.smear`).
  **Bonecos de capuz preenchidos** (`lib/hoodie.py`): corpo cheio, capuz com a cara na sombra e olhos, **nome no
  peito** como camisola (em vez de etiqueta por cima). Estilo escolhido pelo dono: **"flat" = sem néon** (cor sólida
  + contorno escuro; `HD.STYLE = "flat"`; há também "soft" e "neon"). **Árbitro de boxe** (`hoodie.referee`: camisa
  clara de manga curta, laço preto, calças e sapatos pretos, sem capuz). As tuas luvas brancas e mangas escuras,
  sem néon. **Plateia e ringue com mais pormenor** (escolha do dono): camisolas de cores, braços no ar a festejar
  (mais depois do drop), painéis "THE PSYCH ARENA" na saia do ringue, 3 almofadas por poste.
  v3 (pedido do dono): **gancho** 0–1,25 s (`render_hook`): grande plano lateral em câmara lenta da luva do EXCUSES
  (`ring.glove_side`, de perfil) a acertar-te na cara (tu = capuz cinzento "YOU"), congela no impacto (flash, onda
  de choque, raios, faíscas, suor `ring.sweat`), a cabeça vai para trás e cais para o FPV deitado.
  **Contagem a começar no 1** (`COUNTS`: 1…9 com intervalos cada vez maiores, o 9 aos 12,3 s). Árbitro conta sem
  cruzar os braços: 1–5 uma mão, 6–9 duas, cada braço do seu lado, cotovelos para fora (`neon._outer_joint`).
  **Luta dinâmica**: a câmara roda à volta do EXCUSES (órbita lenta + balanço), avança e roda os ombros em cada soco
  teu (zoom no impacto), recua e baixa a cabeça nos bloqueios, cabeça a balançar ao ritmo; soco final com a câmara
  a inclinar e a dar a volta devagar.
  v4 (pedido do dono): no gancho **tu de perfil a sério** (`hoodie.profile`: tronco e capuz de lado, um olho, guarda
  em baixo, "YOU" no tronco); nome do EXCUSES também no **cinto dos calções** (`hoodie.draw(..., belt=True)`) para se
  ler mesmo com as luvas à frente do peito; a tua guarda mais baixa. **Tarjas "LIKE & FOLLOW!!"** na bancada
  (`ring.banner`: pano a ondular em tiras com texto afim, paus nas pontas), duas atrás do adversário (x ±2,9 m).
  Frase final trocada (pedido do dono): **"DON'T MAKE / EXCUSES. / YOU'VE GOT THIS!"** (linhas a somar, ≤760 px).
- **Boss final (#011 boss, `videos/011_boss.py`)**: o dono rejeitou a v1 (cena única néon com boss gigante) e
  pediu o **estilo das 4 faixas do #004 run** (cidade, candeeiros, pista, nome no canto, contador por baixo do chão),
  com os **bonecos `stick.draw_figure` do #004** e um **monstro pequeno** em cada faixa (~1,5x a altura do boneco).
  v2: cada personagem contra o seu FAILURE (`lib/boss.py`, escala 0,20; `crack_top=True` para a racha se ver por
  cima do braço); barra de vida "FAILURE ██ %" no lugar das milhas; título "WHO DEFEATS THE / FINAL BOSS?" +
  marcador "ROUND 1" -> "FINAL ROUND" no drop; no fim o título troca para "WHAT'S YOUR / FINAL BOSS?".
  Cores: EGO azul elétrico (em vez do Anger), Obsession dourado-laranja, Discipline dourado calmo, Motivation azul.
  Drop 17,00 s (Stakillaz aos 3,97 s): Discipline (à espera a observar) bloqueia e bate no mesmo ponto um golpe por
  batida (`hop`); Obsession esquiva-se e bate em contratempo; golpe final em dupla -> explodem; monstro "MORE"
  maior surge na faixa da Obsession, "FINALLY." e corte seco a meio do salto dela. Render paralelo ~4 min.
- **#011 v3 (pedido do dono, 07/12/2026: "pouca ação, vai um de cada vez")**: os 4 lutam AO MESMO TEMPO desde o
  frame 0 até ao fim; nunca há faixas paradas (o monstro de quem caiu bate no peito/ri-se ao ritmo, `TAUNT`).
  Golpes por eventos (`ATK`: jab/cross/kick/upper/spin/slam/fast) com antecipação, impacto e recuperação
  (`attack_pose`), **pausa de impacto** 2–3 frames (`hitstop`), monstro a piscar a branco (`boss_flash`), riscos de
  impacto, faíscas e **números de dano** "-3%"; contra-ataques do monstro (`COUNTERS`: patada/esmagar) com reações
  (`REACT`: voar para trás, bloquear, agachar). Pergunta "WHO WINS? COMMENT ⬇" aos 2,4–6,4 s. Fundo escolhido pelo
  dono: **masmorra** (`lib/lanes_bg.py`: ARENA / DUNGEON / SYNTH / TEMPLE; a cidade do #004 continua como CITY).
  O #010 (FPV ringue) teve maus números (<2 000 visualizações): preferir este formato de 4 faixas com ação contínua.
- **#011 v4/v5 (pedido do dono, 08/12/2026)**: boss chama-se **FEARS**; MOTIVATION aguenta até ~15 s (não volta);
  EGO perde aos ~22,6 s (boss a 10 %): pancada, voa para trás e fica **partido** no chão (néon a falhar, falhas nos
  membros, X nos olhos, "K.O."); OBSESSION destrói o FEARS aos ~23,5 s e **o percurso avança** enquanto corre
  (`scroll_o`, masmorra com `scroll`) até ao 2.º boss **DREAMS** (MESMO tamanho, só muda a cor e o nome);
  DISCIPLINE só destrói o FEARS aos ~28,1 s. Fala da OBSESSION ao levantar-se no drop: "NOT DONE YET.".
  Zooms nos momentos-chave existem (`ZOOMS`) mas **v5: o dono prefere SEM zooms, só pulsação** (`USE_ZOOMS = False`).
  **Quem desiste não volta à ação** (v5: a MOTIVATION fica sentada até ao fim). Braços dos
  monstros sempre contínuos (`base_hand` + `counter_hand`; nada de poses trocadas à batida, que parecia bug).
- **CENTRAR TUDO NO ECRÃ (o dono já avisou VÁRIAS vezes; 10/12/2026, #014)**: texto e cena centrados em
  **x = W/2 = 540**, nunca puxados para a esquerda por causa da coluna dos botões. Antes de entregar, verificar
  sempre numa folha com uma **linha vertical em x = 540** por cima de cada frame (início, meio e fim de cada cena) que
  o conjunto da cena (bonecos + objetos + palavras) fica equilibrado à volta dela; se uma cena muda de largura (ex.:
  uma letra sai), deslizar o resto para o centro. No #013/#014 v1–v2 o texto estava em x 500 e as cenas à volta de
  x 470 (errado); o #014 corrige com `CX = W / 2` e um deslocamento por cena (`DX`).
- **Margens laterais (pedido do dono, 07/12/2026)**: o YouTube corta as laterais dos Shorts em alguns ecrãs (no
  #004 os nomes das faixas ficavam cortados: "NGER"). Nomes, textos e barras dentro de x ≈ 60..880; nada colado
  às bordas.
- **Regras gerais vindas do #008** (pedido do dono, 04/12/2026): mensagem/frase moral 2–3 s antes do fim a crescer;
  quando há várias frases finais, ir somando linhas no ecrã em vez de trocar; foco de teatro em quem fala;
  manter títulos abaixo de ~y 230 (zona tapada pelos telemóveis).

- **Formato MINI-LIÇÕES (#013 lessons, `videos/013_lessons.py`, pedido do dono 09/12/2026)**: 6 mini-lições de vida
  de ~5,4 s (7,5 batidas da X-COOL), estilo **minimalista**: fundo preto puro, bonecos brancos simples (`lib/mini.py`:
  poses por ângulos, `blend`, IK de 2 ossos com `reach` para mãos a agarrar pontos, `hop` em arco, `light_pool`,
  `balloon` sem texto, `block`, `sparkle`, `halo`), frase curta em cima em Inter Light ~42 px (centro x = W/2 = 540, y 400; o 500 do #013 estava errado),
  brilho subtil `add_glow_hq` fraco, pulsação ligeira (zoom 0,6 % antes do drop, 1,2 % depois). Transições por fade
  rápido a preto (0,14 s). **Loop perfeito**: depois da lição 6 volta à cena 1 e o último frame é o frame 0.
  Lições: Talker vs Doer · comfort zone (círculo de luz maior) · big leaps vs small steps (chegada ao topo no drop
  14,69 s) · your circle (puxado vs levantado em ombros) · quit before the reward (diamante) · focus (lanterna e bandeira).
  33,3 s, render ~1 min (4 processos).
- **#014 lessons2 (sequela do #013, `videos/014_lessons2.py`, 09/12/2026)**: o dono rejeitou a v1 (lições
  "busy vs productive", "view vs climb"…: pouco visuais) e pediu **lições mais visuais e trocadilhos com palavras**.
  v2 (seleção aprovada pelo dono): icebergue (gancho: a câmara desce e revela FAILURES / LATE NIGHTS / DOUBT /
  PRACTICE; "They see the success. / Not the road to get there.") · IMPOSSIBLE -> I'M POSSIBLE (apóstrofo encaixa) ·
  escada na parede errada -> parede certa com nascer do sol · NOWHERE -> NOW HERE (letras rebentam no drop 17,00 s) ·
  ampulheta (areia sobe, parte o vidro; contador 0:04→0:01) · CAN'T -> CAN (T gigante tomba com um pontapé).
  **Palavras como blocos físicos**: Oswald Bold esticada na vertical (`glyph(..., sy=2)`, enchimento escuro + contorno
  branco, `lit` acende a dourado), `layout`/`fit` para medir. O dono rejeitou um trocadilho fora do tema do canal
  (STRESSED -> DESSERTS): os trocadilhos têm de ser de mindset/disciplina. Stakillaz aos 3,97 s, 11,5 batidas por
  lição (~5,34 s), 32,5 s. Novos em `lib/mini.py` (v1): `run`, `trip`, `fall_fwd`, `flag`, `firework`.
- **#015 scale (sequela do #005 crowd, `videos/015_scale.py`, 11/12/2026)**: estilo néon do #005 com uma **balança
  gigante** (`lib/scale.py`: `Balance` com poste, mostrador cujo ponteiro inclina para quem ganha, braço, cordas e
  pratos com letreiro; `spotlight` cone de teatro). Prato "YOUR DREAM" dourado com YOU pendurado na borda (de pé a
  puxar quando o prato desce), prato "EXCUSES" vermelho-escuro; a inclinação é o placar (`TILT` pchip + impulsos
  `KICKS` a oscilar depois de cada aterragem; pratos baloiçam em pêndulo). Inimigos saltam para o prato (Fear vermelho,
  Doubt roxo, Laziness cinzento deitado, What Will They Think rosa); Motivation azul ajuda e salta fora; Discipline
  dourado cai num relâmpago no drop 17,00 s, Obsession dourado intenso aos ~21 s, PUSH batida a batida, aos ~27 s o
  prato do sonho bate no chão, os inimigos são catapultados e "YOUR DREAM." fica ao centro na luz dourada.
  Stakillaz aos 3,97 s. Render ~6 min (1 processo).
  v2 (pedido do dono: o YOU "agarrado à balança parecia muito default"): **corda presa à borda do prato** e YOU em
  **cabo de guerra** (`scale.tug_pose`: de lado, pé da frente cravado, anca atrás e baixa, corpo deitado ~42° para
  trás, braços esticados ao longo da corda, a tremer, suor e risquinhos de esforço `strain_marks`; puxão em cada
  batida no PUSH). Quando o prato sobe, a corda põe-no em bicos de pés e depois levanta-o: fica **pendurado na ponta**
  (`scale.rope_hang_pose`: a baloiçar, a espernear, escorregões secos, uma mão a soltar-se). `scale.draw_rope`.
  Afinações v2: nomes dos inimigos em linhas sem sobreposição, cena 8 % maior (`BASE_Z`), clarão do drop mais
  suave, véu de luz dourada atrás da frase final e câmara presa ao cenário (sem faixas pretas).
  v3 (pedido do dono): **frase final simples, não dourada nem cheia de efeitos**, em forma de pergunta que toca a
  pessoa (o dono rejeitou "YOUR DREAM." e as opções fracas tipo "EXCUSES WEIGH NOTHING…"; pediu algo como
  "Também já estiveste por um fio do fim?"): **"HAVE YOU EVER BEEN / HANGING BY A THREAD?"** em Inter Light branca
  (54 px), centrada no espaço vazio por cima da balança (y ~410/490), linhas a somar; câmara fica no plano geral e a
  luz dourada da vitória é curta e contida.
  v4 (pedido do dono): **os aliados têm de fazer força, não ficar parados**: Discipline **calca o prato** em cada
  batida (`neon.stomp_pose`: um pé de cada vez, punhos a bombear; no PUSH salta a pés juntos) e Obsession **de joelhos
  martela o prato com os dois punhos** em contratempo (`neon.pound_pose`); cada pancada = faíscas, anel no prato e o
  prato afunda um pouco (`hit_phase`). **Brilho contido** (o dono: "as iluminações estão a estourar a imagem"):
  ganho do glow ~0,75, clarões ≤0,1, raios e relâmpago mais fracos. **Cabeças com contorno nítido** e sem bola de
  néon (`neon.figure(..., head="ring")`: aro na cor + interior escuro + brilho fraco só no aro).
  v5 (pedido do dono): **relâmpagos das entradas mais discretos** (alfa ~0,4, traço fino, raios/ondas/riscos
  mais fracos, clarão 0,05).

- **#016 boulder (série "YOU vs.", `videos/016_boulder.py`, 12/12/2026)**: estilo néon do #005/#015 com uma
  **encosta** a subir para a direita até ao cume "THE TOP" (bandeira dourada) e uma **pedra enorme** (`lib/boulder.py`:
  `Hill` com cantos arredondados e chão por baixo para o reflexo, `draw_boulder` contorno irregular que roda,
  `summit_flag`, `push_right`/`push_left` = empurrar numa encosta com o terreno espelhado, `kneel_push_slope`,
  `on_boulder` = mãos no ponto da pedra mais perto do pescoço, `back_point` = fila em que cada um empurra as costas
  do da frente). A posição da pedra (`BX` pchip + `KICKS`) é o placar. Inimigos em fila do lado de cima (Doubt roxo,
  Tired cinzento, Not Today laranja, Fear vermelho); aliados em fila atrás de ti com o **nome por baixo dos pés**
  (não chocar com o YOU). Discipline cai no drop 17,00 s, Obsession ~21 s, PUSH por batida, aos ~27 s a pedra passa
  o cume e os inimigos voam; YOU salta para o cume, "THE TOP." dourado e corte seco. Cuidado: `draw_text` deixa um
  ponto corrente no cairo → `new_path()` antes de `neon.shockwave` (senão aparece uma linha perdida).
- **#018 walls (série "YOU vs.", `videos/018_walls.py`, 14/12/2026; o dono deu liberdade criativa total)**: vista de
  FRENTE, YOU branco no centro de braços abertos a travar DUAS PAREDES de tijolos néon que deslizam para dentro
  (`lib/walls.py`: `Wall` com tijolos a desvanecer para o escuro em cima e arestas néon, `hand_print` = marcas de
  mãos néon na cor de cada inimigo, `CrackTree` fissuras, `GoldCrack` = racha dourada com fio de luz desde o DAY 1
  (loop aberto visual; a parede rebenta por ali), `draw_shards` = tijolos de luz a voar, `front_brace_pose`,
  `xbrace_pose`, `open_arms_pose`; HUD `meter` com algarismos em células fixas (não dançam a correr) + `dimension`
  = cota ◀▶ entre as faces interiores, projetada pela câmara; `draw_ecg`; `grade`/`vignette`; `golden_world`).
  Inimigos por FORA das paredes (Stress e Deadlines à direita, Bills e Expectations à esquerda, o 2.º empurra as
  costas do 1.º). Gancho: "SPACE LEFT 2.00 m" a descer desde o frame 0, pó já a cair (pré-simulação de 2 s).
  **Aliados entram por cima e ficam EM X entre as paredes, por cima do YOU** (mãos e pés nas faces interiores): com
  os braços curtos dos bonecos não há espaço ao lado do YOU; o X só se lê com a fenda entre ~88 e ~125 px (abaixo
  parece um "I", acima pernas em espargata), por isso a fenda e o medidor são duas curvas com as mesmas chaves.
  Drop 17,00 s: Discipline num raio pela fenda, paredes param em seco, medidor congela a 0.31 m dourado; Obsession
  no regresso do baixo depois do mini-break da Stakillaz (20,72 s), medidor a subir; PUSH por batida; a parede
  esquerda rebenta pela racha, o medidor gira até "∞" e a câmara recua para um espaço dourado imenso ("ROOM TO
  GROW." com o espaçamento a crescer; aliados baixam os braços para o YOU de braços abertos ser o centro).
  Guião de cor: frio → 8–17 s vermelho/dessaturado com vinheta e batimento (ECG discreto em baixo) → drop branco
  (1 frame, 0,12) → ouro. Câmara: push-in lento, crise apertada (1,85x) com dutch tilt, recuo de golpe 0,14 s
  antes do drop + murro de zoom, recuo final. Texto do mundo limitado à zona segura DO ECRÃ (converter pela câmara;
  com zoom, um limite em coordenadas do mundo deixa nomes sair para a coluna dos botões). Depois do drop as paredes
  ficam neutras e mais apagadas (douradas competiam com os aliados). Som: efeitos mínimos sintetizados
  (`lib/sfx.py`: raspar contínuo que segue a velocidade das paredes, batimento, boom no drop, estilhaçar), versão
  final com SFX + versão muda + pré-visualização com música. Render paralelo (4 processos; cada um simula desde
  o frame 0 e só desenha o seu troço; aleatório de desenho por frame) ~4 min. Revisão v1: gancho com as paredes a
  entrar depressa e o YOU a agarrá-las aos 0,45 s (joelhos, pó, tremor), coice de 8 px por batida no PUSH com lascas
  de tijolo a cair, estilhaços para os lados e a cair depressa (céu limpo para a frase final).

## Estilo 2 (natural) — `lib2/` (#019 distraction, 15/12/2026, pedido do dono)
Base visual NOVA, sem nada do néon nem das 4 faixas nem dos títulos de narração. Primeiro vídeo: `videos/019_distraction.py`.
- **Bonecos naturais** (`lib2/rig.py`): proporções humanas (cabeça, pescoço, peito/cintura/anca, membros que afinam),
  IK de 2 ossos (mãos relativas ao ombro no referencial do tronco, pés relativos à bacia), pose = dicionário que se
  mistura (`rig.blend`), `rig.arm`/`rig.leg` para ângulos. Desenho em união sem costuras: contorno escuro limpo,
  degradê de luz de cima + realce, membros do lado de lá mais escuros, `contact_shadow` no degrau. Cores: `WHITE`
  (Discipline), `RED` (Distraction, tom avermelhado pedido pelo dono; olhos amarelos pequenos), raparigas com rabo de
  cavalo e vestido (`ponytail`, `dress`).
- **Movimento** (`lib2/motion.py`): `climb(s)` = subida de escadas credível (um degrau sim um não, arco por cima do
  nariz, levantar do calcanhar, bacia a subir no apoio, braços em oposição, cabeça com atraso); `backward=True` sobe de
  costas. Easing (`back_out` overshoot, `spring`, `wobble`), poses de ação (`punch`, `windup`, `uppercut`, `swat_*`,
  `flex_burst`, `strain`, `trip_fall`, `kick_leg`). Golpes com antecipação -> golpe -> segura -> volta (`strike` no
  script) e rasto de movimento (`smear`).
- **Cenário** (`lib2/stage.py`): escadaria infinita em 3/4 (profundidade para cima-esquerda; bonecos a meio da largura
  com `translate(*CHAR_OFF)` e `ground(x)`), câmara `Cam`. Escolhas do dono: **fundo palácio** (`wall_tile`: colunas,
  cortinas pesadas, apliques; parallax periódico para o loop) e **escadaria F** = `StairsV("cream_carpet")`
  (mármore claro + passadeira azul-noite com varões dourados). **Sem feixes de luz pelo ecrã todo** (só brilho quente
  no canto de cima, `top_light(rays=False)`) e **sem corrimão**. Outras opções prontas: fundos `library_tile`,
  `void_tile`, céu (`sky_back`+`cloud_tile`); escadas `Stairs` (mármore escuro), `carpet`, `floating`, `cream`, `wood`.
- **Tentações** (`lib2/props.py`, ilustração plana com contorno): telemóvel a vibrar, ecrã "NEXT EPISODE IN 5…",
  hambúrguer + batatas (camadas separam-se), comando, cama "5 MORE MINUTES", slot "777" + moedas, mesa de garrafas,
  carrinho "SALE -70%", corações/balões de like, porta de festa com luzes, fantasmas FEAR/DOUBT; `Shards`,
  `impact`, `smoke_puff`.
- **Roteiro por batidas** (regra do dono): a Distraction apresenta numa batida e a Discipline desfaz na batida
  seguinte; **um golpe diferente por tentação** (costas da mão, soco, pontapé frontal/lateral/giratório, apanhar e
  esmagar, tropeçar e saltar por cima, onda de choque, gancho, travar com o pé e chutar de volta, jabs a meio-tempo,
  palmas, cotovelada, cabeçada, joelhada, martelo de punhos, revés, atravessar o FEAR a andar, ombro, projeção de
  judo). O objeto encosta ao membro que bate (`hit_point` usa a pose do golpe). Antes de animar, escrever o roteiro
  (`out/019_distraction_roteiro.md`) e mostrar ao dono. Loop: o último frame é o frame 0 (S(DUR)-S(0) par, eventos
  com cópias a ±DUR). X-COOL a começar no 0, 34,31 s. Render 4 processos ~2 min; `--sheet` faz só a folha.
- **v2 (pedido do dono)**: a v1 estava "muito rápida" e repetia tentações. Agora **uma tentação a cada 3 batidas**
  (aparece por cima da mão da Distraction com fumo -> atira -> golpe), **nenhuma repetida**, e cada uma com
  **legenda grande** ao centro (y 430): "DISTRACTION THROWS" pequeno a vermelho + nome da tentação (SOCIAL MEDIA,
  BINGE WATCHING, JUNK FOOD, VIDEO GAMES, SLEEPING IN, EVERYTHING AT ONCE, ALCOHOL, SHOPPING, PARTIES, VALIDATION,
  GAMBLING). Depois de ver a referência (`ref/distraction/`): a legenda é uma **etiqueta pequena por cima da
  própria tentação**, no estilo dos nomes (como FEAR/DOUBT na referência; `collect_labels`), e as tentações
  **aparecem por magia**: a Distraction carrega energia vermelha na mão, lança uma bola com rasto (`draw_orbs`,
  `ORB` 0,32 s) que rebenta em fumo à frente da Discipline e a tentação materializa-se aí (`spawn_pt`). A legenda
  grande ao centro (`captions`) ficou desligada. **Final obrigatório**: depois de atirar a Distraction escada
  abaixo, a Discipline **chega ao topo** (patamar: `stage.TOP` deixa a escadaria plana a partir de um degrau) e
  entra num **foco de luz dourado** que já se vê à espera e acende de vez na batida forte (32,13 s); fica de pé a
  olhar para a luz até ao fim (sem loop). Referência do dono em `ref/distraction/` (frames + vídeo).

- **#020 escadas (`videos/020_escadas.py`, 17/12/2026, referência em `ref/escadas/`)**: TALENT (escada rolante) vs
  OBSESSION vs DISCIPLINE, **sem drop e sem pulsação** (decisão do dono para este vídeo: só enredo, nada
  sincronizado com música), **sem títulos nem moral no ecrã**: só nomes e 5 falas curtas. Três escadas paralelas em
  diagonal ¾ sobre cortinas escuras; câmara (média pesada dos bonecos, suavizada) a acompanhar a subida.
  As escadas da DISCIPLINE e da OBSESSION são iguais (só degraus) e **acendem-se** a bege-dourado por onde o boneco
  passa; a de cima fica escura. Final: DISCIPLINE no patamar, escada toda acesa (onda de luz de baixo para cima)
  e feixe dourado a cair de cima; "Wait... you WALKED?" e corte seco 1,5 s depois (22,75 s).
  Peças novas reutilizáveis:
  - `lib2/flights.py`: `LitStairs(z0, wd)` (escadaria lado a lado à profundidade z0; `lit(n)`/`boost(n)` por degrau,
    `end` = fim do patamar), `lit_from_progress(smax)`, `Escalator(z0, wd, top)` (degraus a mover com `off`,
    achatam em baixo/no topo com `level(q)`; rebordos amarelos, vidro escuro, corrimão com fio dourado, placa de
    entrada verde; `draw_back` antes do boneco, `draw_front` depois; `rail_point` para pousar a mão),
    `curtain_tile`/`draw_curtains`, `beam` (luz a cair de cima com poeira), `pool`, `char_glow`, `zoff(z)`.
    Ordem: da escadaria mais funda para a mais perto, cada uma seguida do seu boneco (`translate(zoff(z))`).
    Para o boneco subir degraus parados da escada rolante, parar com `off` inteiro (degraus alinhados à grelha).
  - `lib2/labels.py`: nomes como na referência (Inter Display Black em maiúsculas, espaçamento, sombra suave, uma
    cor por personagem: `TEAL`, `WHITE`, `ORANGE_RED`), `tag` (fica dentro de x 60..880) e `pop` para as falas.
    No script: nomes que se tocam afastam-se na vertical de forma contínua; cada fala escolhe uma posição (por cima
    do nome, ao lado da cabeça…) testada contra os outros nomes durante TODA a fala; o nome desvanece quando a
    cabeça sai do quadro.
  - `lib2/motion.py`: `climb(..., stride=2)` = correr dois degraus de cada vez (o padrão continua `stride=1`).
  **v2 (pedido do dono, 17/12/2026: "bonecos, ângulo e início iguais à referência")**: nova vista
  `lib2/oblique.py` (3D x largura / y altura / z subida, projeção oblíqua ecrã = (x + 0,8 z, -y - 0,3 z)): subida
  para cima-direita (~48°), espelhos dos degraus vistos de frente, face lateral DIREITA em blocos até ao chão,
  as três escadas lado a lado na horizontal (rolante à esquerda, OBSESSION ao meio, DISCIPLINE à direita) e
  **assentes num chão visível** (pavimento escuro com juntas; as escadas não podem parecer suspensas). Início como
  na referência: todos ao pé das escadas, escada rolante a sair do chão com a placa verde acesa.
  `ob.setup(top)` acerta `stage.RUN/RISE/lv` e `motion` para os bonecos subirem nesta vista (chão e patamar com nível
  fracionário); `ob.char_offset(x)` = translação do boneco; `Flight`, `Escalator` (rolante nova), `floor`, `beam`.
  **Bonecos chapados** como na referência: `rig.FLAT` (branco liso, contorno preto grosso, cabeça redonda grande,
  membros em tubo de espessura quase igual, membros de lá cinza-claro, sem degradê nem realce).
  **v3 (o dono rejeitou a v2: "câmara e 3D não iguais, pernas a rodar 360°, copia ao detalhe a referência")**:
  cena **3D a sério** em `lib2/r3d.py` (substitui `oblique.py` para este formato): `Camera` em perspetiva
  (à direita, à frente e acima, a olhar para a frente-esquerda: `CAM_OFF = (12,4; 6,6; -14)` m do alvo, campo
  31°; a escada foge a ~45° para cima-direita como na referência), degraus = colunas maciças até ao chão com
  números pequenos nos espelhos e nas faces laterais (como lá), degrau 0,32 × 0,40 m (o boneco mede ~5 espelhos),
  `Escalator` 3D (degraus a sair do chão, vidro escuro, corrimão preto com curvas nas pontas, rebordos amarelos,
  placa e luz verde), `floor`, `beam`, `glow`. **Bonecos 3D** (`solve` + `draw_figure`): esqueleto com IK de 2 ossos
  em 3D (joelhos SEMPRE para a frente, cotovelos para trás — nada de pernas a rodar), tubos projetados com
  contorno preto e branco liso, tronco numa só peça e cabeça pousada (sem pescoço visível), lado de lá cinza-claro;
  vistos de costas/¾ a subir. `walk(s, x, top, run=…)` = um pé por degrau (pés no meio do cobertor, arco por
  cima do nariz). Viragens por rotação contínua (`yaw`), nunca a espelhar o boneco. Afinar a câmara SEMPRE com
  uma comparação lado a lado com um frame da referência antes de animar.
  **v4 (pedido do dono)**: **sem falas** (só os nomes); os três **sempre próximos no ecrã** (velocidades
  parecidas, câmara na média dos três); **OBSESSION não desiste**: corre, tropeça nas últimas escadas, magoa-se
  (sangue cartoon no joelho e na testa, pingos nos degraus — `r3d.blood`), senta-se a agarrar o joelho e sobe
  **de gatas** até ao topo (`r3d.crawl`: joelhos dobrados no degrau, canelas deitadas, mãos 2 degraus acima;
  alvo do joelho `knee_t` para o IK); chega ao patamar, endireita-se de joelhos e recebe a sua luz; corte 0,45 s
  depois. **TALENT**: quando a escada rolante pára, dá **meia-volta** (rotação contínua) e **senta-se nos degraus
  com as mãos na cabeça**. DISCIPLINE chega primeiro (luz dourada). O lado "de lá" do boneco (cinza-claro)
  decide-se pela profundidade das ancas (muda quando o boneco se vira).
  **v5**: sem a marca "@ThePsychArena" no ecrã (o dono quer a imagem limpa: só os nomes).
  Entrega: final só com efeitos mínimos (motor da escada rolante que abranda e pancada ao parar, passos leves,
  queda, acorde quente na luz final), versão muda e pré-visualização com a X-COOL. Render 4 processos ~1 min.

- **#022 rock bottom (`videos/022_rockbottom.py`, 19/12/2026)**: YOU cai num **poço vertical** (câmara colada, um
  só plano, 20 s, loop perfeito), parte 3 saliências com nome (EXCUSES, COMFORT, TOMORROW: laje com o nome pintado no
  tampo, estala e parte-se em 3 pedaços que caem com o texto), bate no fundo (tremor + pó), encolhe-se de costas para a
  parede; a luz quente acende-se lá em cima (7,68 s, panorâmica para cima e de volta a ele), levanta a cabeça, no drop
  (10,0 s) salta para a parede e trepa, escorrega meio corpo no mini-break (13,2–13,7 s), sobe cada vez mais depressa
  (1 → 2 lances por batida) com as paredes a passarem de frias a douradas, agarra a borda e iça-se.
  Peças novas reutilizáveis:
  - `lib2/shaft.py`: `Cam` (yaw/pitch/roll, mesma interface da `r3d.Camera`, `rays` para ray-casting), `Shaft` =
    poço cilíndrico em numpy a meia resolução (textura de rocha Voronoi + fendas + estratos, sombreado pela luz de
    cima, níveis de **desfoque vertical** pré-calculados para o arrasto de velocidade, fundo com calhaus, chão de fora
    e céu pela boca), `light(y, warm, reach, cold)` (fria cai com a profundidade, quente com alcance `reach` a partir da
    borda), `wall_point/wall_frame`, `surface_from` (gama por tabela + dithering + aumento 2x). ~0,45 s/frame.
  - `lib2/climb.py`: `climb_pose(s, y0, wall_z, slip)` = trepar uma parede vertical com os bonecos 3D do `r3d`
    (puxar na 1.ª metade de cada lance, mão + pé oposto na 2.ª; mãos sempre ao alcance; joelhos para a frente e um pouco
    abertos), `spring_track` (câmara que se atrasa nas quedas e alcança).
  Lições: câmara da subida do lado OPOSTO do poço, por baixo (~1,9 m), a olhar para cima: vê-se ele contra a parede
  e a boca lá em cima (de baixo, a direito, parece uma estrela-do-mar e fica pequeno). No escorregão a câmara não o
  acompanha logo (senão não se vê). Loop: as saliências voltam inteiras numa janela em que a câmara olha para cima
  e nenhuma está no quadro (`T_RESTORE`), e desfoque/pulsação vão a zero nos últimos 0,4 s; verificar com
  `render_frame(20.0)` ≈ `render_frame(0)`. Stakillaz a começar aos 10,97 s. Render 4 processos ~4 min.
  **v2 (pedido do dono, 20/12/2026: "falta alguma coisa")**: subida com **presas de estados de espírito, uma
  palavra só** (HOPE, ANGER no agarrão depois do escorregão, FOCUS, HUNGER, FAITH): calhau por baixo da mão no
  agarrão real mais perto de cada tempo (`MINDS`/`_minds`), nome pintado na parede ao lado (`_wall_text`, esticado
  1,7x na vertical porque a câmara olha para cima), escuro antes e dourado aceso com brilho depois, fica aceso por
  baixo dele. Gancho: no frame 0 uma mão já escorrega da borda e caem migalhas (`rim_crumbs`, contínuo através
  do loop). Emoção: murro no chão no fundo antes de a luz se acender (`punch_floor`). **Cá em cima não pode
  ficar vazio**: `Shaft.sky` com sol baixo, nuvens em faixas e duas cordilheiras em silhueta; chão de fora com
  coroa escura; `shaft.RimProps` = pedras em contraluz, tufos de erva seca e uma árvore seca; frame 0 com um
  pouco de céu à vista. O dono não confirmou o "momento de vitória" antes do corte (não feito).
  **v3 (pedido do dono, 20/12/2026)**: exterior **à noite, floresta escura e aterradora (só ambiente)** e
  **gancho de suspense com zooms**. 23 s, loop, drop aos 13,0 s (Stakillaz aos 7,97 s). Gancho 0–3,02 s: de pé na
  borda, de costas para o poço, o calcanhar prende numa raiz (frame 0 = a cair para trás), cai para dentro e fica
  pendurado por uma mão na raiz que se desfia (`draw_root`: 4 fibras que rebentam nas batidas, migalhas de terra),
  coração acelerado, zooms em murro (`HOOK_KEYS`/`cam_hook`: transição 0,13 s + aproximação lenta). Lição: os
  grandes planos da mão NÃO funcionam (de costas a mão fica tapada, os tubos do boneco e a textura da rocha ficam
  feios ao perto): usar planos médios apertados com a câmara encostada à parede oposta (≥2,4 m dele). Fim: sai do
  poço, fica de pé de costas a recuperar o fôlego, recua um passo e tropeça na mesma raiz (= frame 0).
  `shaft.set_night()`: luz do céu azul-escura e a luz "quente" passa a luar prateado; `Shaft.sky_night` (estrelas,
  lua alta, nuvens com aresta prateada, floresta em bico no horizonte, névoa); `shaft.Forest` (pinheiros com
  camadas de ramos descaídos e árvores secas em silhueta, nevoeiro pela distância, névoa rasteira, árvore seca
  com ramos POR CIMA da boca que se vêem do fundo contra a lua); grão fino de rocha em coordenadas do mundo.
  A "luz" do fundo é a lua a sair de trás de uma nuvem; as palavras HOPE…FAITH continuam douradas (contraste).
  **v4 (pedido do dono)**: (1) **zooms seguidos no gancho confundem**: agora um só plano (segue-o a cair para
  dentro, plano médio dele pendurado com aproximação lenta e só um pequeno solavanco de zoom em cada fibra, sem mudar
  de ângulo). (2) **Subida mais lenta e ao ritmo**: SEMPRE um lance por batida (`climb.configure(0.45)` = lances
  maiores, mãos até ~0,35 m abaixo do ombro no fim do puxão), o escorregão congela exatamente 1 batida para os
  agarrões continuarem na batida, e **cada agarrão é uma pedra com um estado de espírito** (HOPE, BELIEF, COURAGE,
  PRIDE, FOCUS, DRIVE | escorregão | ANGER no regresso do baixo, HUNGER, FIRE, WILL, FAITH, RESOLVE), que se acende
  na batida; palavras do mesmo lado afastadas ≥0,44 m na vertical; as ainda por agarrar quase apagadas.
  (3) Bug: a árvore por cima da boca via-se lá do fundo como um "caule" à frente da lua: `Forest._overhang` não
  desenha com a câmara dentro do poço. Texto em 3D: saltar quando a transformação degenera (senão erro do freetype).
  **v5 (pedido do dono: "o início parece mal feito")**: sai o tropeção/raiz. Abre num **grande plano da mão no
  rebordo, vista de cima** (a câmara tem de ver os dedos: de lado/à altura da mão ficam escondidos atrás do pulso),
  mão desenhada a sério só nos grandes planos (`draw_hand`: palma + 4 dedos + polegar, ~1,6x o tamanho "real"
  para combinar com os tubos grossos do boneco), dedos a arrastar até à aresta e a dobrar-se por cima, **4 riscos
  na pedra** que se alongam, migalhas e pó (`slide_fx`); depois o corpo **desliza pela parede devagarinho e acelera**
  (`slide_y`, a queda livre continua com a mesma velocidade). Nos grandes planos a rocha usa `wall_soft` (sem
  mosaico de texels) e o chão de fora é mais liso. Fim: chega à borda, a mão agarra o rebordo e a câmara volta ao
  mesmo grande plano (= frame 0). 20,4 s, drop 13,0 s, Stakillaz aos 7,97 s.
  **v6 (pedido do dono: final com esforço a sério e ele a SAIR do poço; escolheu acabar cá fora, SEM loop)**:
  `mantle` em momentos nas batidas (`E_GRAB_R` 19,50 → mão esquerda 19,97 → puxa a tremer → a direita escorrega
  20,43 com migalhas → volta a bater 20,89 → cotovelo 21,36 → peito por cima 21,82 → joelho 22,29 → de gatas cá
  fora 22,75 → ajoelhado, punho erguido para o céu), `strain`/`effort_marks` (tremer, 3 traços de esforço e gota de
  suor), `end_crumbs`, solavancos de câmara. Câmara: por trás do outro lado do poço (~2,5 m) durante a luta, depois
  sai para um plano DE LADO no chão (ajoelhado de frente e com o boneco sem cara parecia cabisbaixo/pernas
  penduradas; o punho no ar lê-se como vitória). 24,4 s, corte seco 0,5 s depois do punho no topo.
  **v7 (pedido do dono)**: **sem o nome "YOU" por cima do boneco** (imagem limpa). **Mãos sempre desenhadas**
  (antes só nos grandes planos: a mão "aparecia e desaparecia"): `draw_hand`/`hand_parts` = luva de cartoon com UM
  só contorno (primeiro o preto de todas as partes, depois o branco por cima), palma pequena, 4 dedos longos e
  afunilados abertos quando espalmados, traços finos entre os dedos, polegar; punho fechado = bola com nós dos dedos;
  `hand_spec` escolhe direção/curvatura (rebordo/chão, agarrada à parede, solta, punho). Mão por trás do tronco
  desenha-se antes do boneco, à frente depois.

- **#023 o reflexo (`videos/023_reflexo.py`, 21/12/2026, TESTE) — REJEITADO pelo dono ("não gostei nada desta
  ideia"): não repetir este conceito (lago/reflexo, vidas divergentes no mesmo ecrã)**: plano lateral a um lago, ecrã dividido pela
  linha da água (y ~900): em cima o mundo real, em baixo o reflexo, que é OUTRO render (outro boneco, outros objetos,
  outra luz) virado ao contrário. Imagem limpa (sem texto, sem marca, sem nomes). X-COOL no 0: gancho 1,02 s (o
  reflexo atrasa-se e vira a cabeça), divergências nas batidas (ele corre / reflexo pára; sofá aparece; peso / 
  despertador e snooze; livro / telemóvel que lhe ilumina a cara), céu de cima a clarear e o de baixo a escurecer,
  ele sobe a encosta, vira-se e olha para a água, na pausa a mão do reflexo sai da água até ao tornozelo, no drop
  (14,70) ele dá o passo, a mão fecha no ar e cai com salpico, e o reflexo volta a copiá-lo ao sol. 20 s, loop pela
  fase da marcha (a cor do céu no fim é mais quente que no início). Rotação de 180° no drop não feita (ele ficaria de
  cabeça para baixo e o loop obrigava a rodar de volta). Render 4 processos.
  Peças novas reutilizáveis:
  - `lib2/lake.py`: `Gait` (marcha/corrida em chão plano ou encosta `ground(x)`, cadência e passada por chaves,
    pés com arco, braços em oposição; parar com s = n + 0,5 = dois pés no chão), `stand`, `sit` (sentado/afundado
    num sofá), `World` (céu por paleta misturável, sol, estrelas, montanhas/colinas/pinheiros em profundidade,
    margem com perfil e face de terra, juncos), `reflect` (compõe o mundo de baixo virado pela linha da água com
    ondulação suave, tom azulado, reflexo mais fraco perto da câmara e brilhos), `boxes` (objetos em caixas 3D:
    sofá), `eyes` (olhos pequenos quando a cara está para a câmara), `ring` (anéis na água), `Pads` (nenúfares).
  - `lib2/hands.py`: `hand_parts`/`draw_hand` do #022 v7 partilhados (aceitam `wrist=` e cor do contorno).
  Lições: a altura da encosta está limitada porque o reflexo dele lá em cima tem de caber acima dos 18% de baixo
  (`HILL` 0,42 m com câmara a 7,4 m); a câmara segue alvo + velocidade x 2/omega (fica ao centro e não arranca antes
  dele); objetos ligados à água (a mão) fixam-se no mundo, não no ecrã.

- **#024 the herd (`videos/024_herd.py`, 21/12/2026)**: **câmara NOVA de cima** (quase zenital, ~60° para baixo,
  um só plano contínuo). Manada de bonecos cinzentos a marchar em sincronia (1 passo por batida) numa estrada reta;
  YOU (branco) e BRO (branco + **boné vermelho virado para trás**, `topdown.cap`) param no meio dela (0,29 s), batem
  os punhos (2,45), saem para a erva (alguns da manada viram a cabeça, apontam e riem). Ordem (mudada para a
  garagem que cresce ser a da desistência): porta "INVESTORS" que abre para fora e bate (7,49) → dormir à chuva
  num cartão à porta da garagem → garagem (corte sem telhado) com portátil e lâmpada → luzes apagam-se (12,53),
  YOU senta-se no chão, BRO estende a mão na pausa (13,4–14,4) e puxa-o no 14,4 → drop 14,69: a garagem dispara
  até arranha-céus "OFFROAD" (logótipo no telhado e na fachada) com eles no telhado, a câmara sobe com eles e
  recua; a estrada da manada passa a acabar na porta deles (troca escondida pelo clarão do drop). Fim: punho com
  punho no topo (21,17) e corte seco 21,89. Imagem limpa (só rótulos em objetos). X-COOL no 0. 21,9 s, render
  4 processos ~2 min. Entrega: final com efeitos mínimos (passos da manada num só som contínuo, porta, chuva,
  acorde + impacto no drop), muda e pré-visualização.
  Peça nova reutilizável `lib2/topdown.py`: `TopCam` (rumo + inclinação, funciona quase a pique, `pxs`
  vetorizado, `rays`, recorte no plano próximo `clip`/`poly`), `ground_coords` (chão em numpy por raios a meia
  resolução: textura de erva/estrada e mapa de luz), `Track` (marcha por chaves de posição e rumo, pés assentes,
  mistura com pose de pé ao parar), `walk_local` + `transform` (manada em sincronia: 1 `solve` por frame copiado
  para centenas), `draw_crowd_member` (LOD: silhueta quando pequeno), `cap`, `plane_text` (texto pintado em
  telhados/paredes), `Box` (faces visíveis sombreadas, `in_front` para ordenar bonecos/caixas), `Rain` (riscos 3D
  que fogem do nadir + `splashes` na camada do chão) e `light_map` (ambiente × luzes pontuais no chão: dia →
  noite → luzes apagadas → dourado). No script: encontrões simulados antes do render (molas + repulsão, igual em
  todos os processos), ordenação topológica caixas/bonecos (`order_draw`).
  Lições: com câmara por trás e por cima, a parede da frente de uma casa tapa uma faixa atrás dela: pôr a ação
  ≥1,5 m para dentro; bonecos de perfil para a câmara leem-se melhor (mão estendida, puxão); em grande plano
  geral do prédio os dois ficam pequenos: acabar com a câmara a aproximar-se deles no telhado.
  **v1 REJEITADA pelo dono (22/12/2026)**: "o ângulo de visão não está bom", "os designs gráficos não convencem",
  "fica tudo dentro do mesmo plano". Prefere **ambientes diferentes** (várias cenas/cortes, não um só plano
  contínuo) e **uma história melhor contada**, sem ficar presa a segundos predefinidos (o ritmo segue a história,
  não uma grelha de tempos imposta). Não repetir: vista de cima quase zenital, cenário de caixas cinzentas lisas.
  **v2 (22/12/2026)**: história em **9 cenas com cortes** e um plano de cinema por cena; **ambientes escuros em
  cinzento** (escolha do dono) e bonecos brancos desenhados DEPOIS do mapa de luz (ficam brancos sobre o escuro).
  Abre com a imagem dos **dois caminhos** (pedido do dono): estrada larga para a direita com a manada e a cidade
  cinzenta, trilho estreito para a esquerda até uma garagem com luz, placa EASY/HARD. Depois: garagem (noites, quadro
  "OFFROAD" com seta, relógio a rodar, chávenas a somar) · 3 portas de vidro a bater na cara (a 3.ª com CLOSED) ·
  paragem de autocarro à chuva e carro a salpicá-los · apagão (lâmpada estala, portátil apaga) · YOU no chão, BRO
  entra no luar e estende a mão no quase-silêncio · drop 20,97: puxa-o e a garagem cresce até torre OFFROAD ao
  amanhecer · mini-break: os dois caminhos outra vez, a manada vai pelo trilho até à torre deles · telhado ao
  nascer do sol, punho com punho 32,58, corte 33,97. **Stakillaz no 0** (mudança: a história pedia mais tempo
  antes do drop). Script em classes `Shot` (câmara, chão numpy, céu em degradê, ambiente com névoa, luzes em ecrã,
  bonecos, primeiro plano); a v1 ficou em `videos/024_herd_v1.py`.
  **v2 REJEITADA pelo dono (22/12/2026)**: "está horrível", "muitos pormenores mal feitos nos personagens, parece
  que tem bugs a aparecer a todo o segundo". Causa: revi só frames parados e nunca o movimento; as poses mudavam
  aos saltos (ligar/desligar mãos e alvos, viragens, troca andar/parado, níveis de detalhe da manada).
  **Regra a partir daqui**: antes de entregar, ver o MOVIMENTO (tiras de frames seguidos nos momentos de
  transição + medir saltos das articulações entre frames e corrigir todos) e enviar ao dono um teste curto
  (3–5 s) antes do vídeo inteiro.

- **#025 school vs self-taught (`videos/025_school.py`, 22/12/2026)**: história em 13 planos (guião
  `ref/school/roteiro.md`, storyboard `ref/school/storyboard.md`, folha `out/025_storyboard.png`). Fase 1 =
  storyboard com o motor final (`--sb`), à espera de aprovação do dono antes de animar.
  Peças novas reutilizáveis:
  - `lib2/dress.py`: bonecos do `r3d` COM ROUPA (cor por segmento: camisola, mangas curtas/compridas, calças,
    sapatos, bata/beca com aba, gravata + gola em V, capuz com cordões, mochila, estetoscópio, máscara na cara ou
    no queixo, barrete de formatura, ligadura), olhos (`open`/`wide`/`closed`/`sleep`), `before_hands` para o
    objeto agarrado ficar entre o corpo e as mãos, `only="legs"/"upper"` para meter mesa/cobertor entre as duas
    passagens; mãos por trás do tronco desenham-se antes do corpo.
  - `lib2/sets.py`: cenários 3D em ilustração plana (câmara `look`, `room` com tábuas/mosaico, `window` com vista
    3D recortada pelo vidro, `city` com base em altura para vistas do alto, mobiliário, hospital: cama articulada,
    monitor com ECG, soro, maca, esqueleto, marquesa, cacifos; exterior: árvores, carro, ambulância, grua,
    prédio em construção; `letter` com carimbo; luz por `light_mul` (multiplica por mapa radial), `glow`, `vignette`).
  **Bonecos (pedido do dono)**: SEM MÃOS (`dress.HANDS = False`, braço com ponta redonda); tronco anatómico
  (ombros + peito + cintura + ancas numa só silhueta, pescoço); `only="arms"` para desenhar o corpo antes de um
  cobertor e só os braços por cima. Num enredo sem caras, o reconhecimento de uma personagem noutra fase da vida
  faz-se pela cor/acessório fixo (gravata azul), por um gesto de revelação e por rima visual com um plano anterior.
  **Fase 2 (vídeo v1, 22/12/2026)**: animação em `videos/025_school.py` (16 planos em `SHOTS`; `--sb` storyboard com
  frames do vídeo, `--frames`, `--strip a,b[,passo]` tira de frames seguidos, `--check` mede saltos das articulações e
  pés fora do alvo em todos os frames, `--test a,b` troço com música, sem argumentos = vídeo completo ~2 min).
  Técnicas reutilizáveis (no script, a passar para `lib2/` se voltarem a ser precisas): `norm_pose` (todas as chaves,
  joelhos explícitos -> misturas sem saltos), `PoseTrack` (poses-chave por pchip), `Curve`, `CamTrack`, `Walk`
  (`topdown.Track` com bacia 0,905 m e passada <= 0,66 m: a perna nunca estica de mais; `t_start/t_stop` arrancam e
  param com os dois pés assentes e a pose parada usa esses pés), `swing` (mão de A para B por um arco à frente do
  ombro), registo de articulações em `fig` para o `--check`.
  Motor (`lib2/dress.py`): **cotovelos com pólo estável** (para baixo/fora/trás com a mão em baixo, para a frente com
  a mão acima do ombro; o pólo do `r3d` invertia com a mão à frente do ombro e o cotovelo saltava 0,5 m num frame),
  pescoço desenhado antes do tronco, lado de lá escurece de forma contínua, `only="body"`/`"arms"`, máscara contínua
  (0 cara .. 1 queixo), estetoscópio com transparência. `lib2/sets.py`: `office_chair(parts=…)` (o encosto depois de
  quem está sentado quando fica entre ele e a câmara), `desk(open_side=…)`, `city(base=…)`.
  Lições: (1) medir o movimento antes de ver frames: o `--check` apanhou cotovelos a inverter, pés a escorregar ao
  parar/arrancar e mãos a passar rente ao ombro, invisíveis em frames soltos; (2) objetos/pessoas entre a câmara e
  alguém desenham-se pela profundidade de cada frame (banco, porta do cacifo, caneca à frente da cara vista de trás);
  (3) caminhos das mãos não podem atravessar mesas: chaves intermédias por cima da borda; (4) verificar alcances
  (braço 0,57 m) antes de animar: aperto de mão por cima de uma mesa larga e mãos na mesa a partir de uma cadeira
  afastada não chegam.
  **v2 (pedido do dono)**: o final já não volta ao hospital depois de um flash: o aperto de mão do hospital **funde**
  (0,35 s) com o da sala de reuniões e **acaba lá** (~1 s, câmara a recuar e a subir até o logótipo ficar por cima).
  Fusão "de correspondência": a câmara de chegada é calculada para pôr as mãos no mesmo pixel e com a mesma escala
  (`_matched_board_cam`) e o abanar das mãos é a mesma função nas duas cenas (`shake_bob`).
  Lições: em 9:16 a câmara de um plano geral numa sala tem de estar por trás/acima do personagem a olhar ao longo
  da sala (de lado ele sai do quadro); reflexo no vidro (`mirror_z`) resolve "de costas mas com a gravata à vista".

- **#026 blindfold (`videos/026_blindfold.py`, 22/12/2026)**: refazer com o nosso motor o Short de referência
  "Don't Blindly Follow the Crowd" (`ref/blindfold/`, mesma história, planos, ritmo e estilo; SEM a marca deles e com
  fecho nosso). 12 planos (`ref/blindfold/storyboard.md`, folha `out/026_storyboard.png` lado a lado com a referência,
  `--sb`): fábrica escura com garras que põem vendas vermelhas → marcha em sincronia (1 passo por batida) → plano muito
  geral → empurrão e queda num degrau → arranca a venda no quase-silêncio → puxa um cinzento degrau acima e no DROP
  (21,595 s) arranca-lhe a venda (fica branco) → reação em cadeia → onda branca vista de cima → "DON'T FOLLOW / THE
  CROWD." → "THINK FOR / YOURSELF." com a venda a desfazer-se num olho aberto. 60,0 s, X-COOL ultra slowed no 0.
  Bonecos como na referência: `r3d.HEAD_R = 0.15` e tubos finos quase iguais (`r3d.R.update(...)` no script),
  brancos (herói/libertados) e cinzento-azulados (`crowd.GREY`) com contorno escuro; nevoeiro da cor do horizonte.
  Peças novas reutilizáveis:
  - `lib2/blindfold.py`: `Band` (venda num boneco: `on` 0 = nos olhos .. 1 = fora, a sair pela frente; pontas com
    baloiço, vento e atraso pela velocidade; `tail_k` = comprimento das pontas), `draw_person` (boneco do `r3d` com a
    venda na ordem certa: metade de trás e pontas antes do corpo, frente e nó logo a seguir à cabeça; `after_head`),
    `FreeBand`/`draw_free` (venda solta: balística com arrasto, a rodar e ondular, cai e fica deitada no chão),
    `draw_ring` (anel aberto preso numa garra/mão, metade de trás/frente), `ribbon` (fita com contorno e ponta em V).
  - `lib2/crowd.py`: `Crowd` = milhares de bonecos em sincronia como sprites (1 pose por frame, moldes por ângulo de
    ecrã × nível de nevoeiro × cor, colados escalados; perto = desenho completo); `white_k` por boneco (cinzento com venda
    → branco sem venda); `extra` = itens próprios ordenados pela profundidade no meio da multidão; `skip`.
    ~2–3 s/frame com 9 800 bonecos.
  - `lib2/anim.py`: as ferramentas do #025 passadas para a biblioteca (`norm_pose`, `pmix`, `PoseTrack`, `Curve`,
    `CamTrack`, `Walk` com `t0/t1/dt` para trajetos curtos baratos, `stand`, `shoulder`, `hang`, `swing`, `with_`).
  No script: manada que marcha e PÁRA com os dois pés assentes (`_march_s`: s trava até n + 0,5), reação em cadeia
  SIMULADA antes do render (`_simulate`: cada libertado espera ~1 s, vai pelo corredor entre filas até ficar 0,42 m à
  frente da cinzenta livre mais perto e tira-lhe a venda; 184 libertações até 44,5 s) e onda (tempo de libertação por
  distância) para o resto; câmaras dos planos da cadeia calculadas a partir da simulação (`HERO_XZ`, `_pick_close`).
  Lições: (1) 9:16 tem só ~31° de campo horizontal: verificar sempre se o herói cabe antes de afinar a câmara; (2) num
  boneco virado para -z o lado L está em +x (trocar os sinais das chaves); (3) quem é desenhado à parte (herói) tem de
  sair da multidão de sprites em TODOS os frames, senão aparece cinzento; (4) bonecos colados à câmara escondem-se
  com `skip` por profundidade.

  **v2 (22/12/2026) — o dono rejeitou a v1 ("que raio de vídeos são estes? QUERO UMA CÓPIA IGUAL")**: quando o dono
  pede um vídeo "igual" a uma referência, é CÓPIA PLANO A PLANO: mesmos tempos ao segundo, mesmos ângulos e distâncias
  de câmara, mesmas ações e cenários (ex.: o degrau da referência tem ~1,25 m, a queda é no chão, a cadeia é feita de
  pares e degraus), sem inventar história nem mudar o ritmo; só se troca a marca deles (aqui: sem @SimplyWordless e sem o
  balão-logótipo, o avião de papel fica a planar). Método: (1) tirar a referência a 4 fps em folhas e escrever o mapa
  de momentos; (2) para cada plano, comparar lado a lado com o recorte que o telemóvel mostra (o centro 888 px de
  largura do nosso 1080, porque o ecrã do telemóvel é mais estreito que 9:16) — ferramenta `cmp.py` (nós | ref. no
  mesmo segundo) — e acertar câmara (distância, altura, inclinação, campo) até o tamanho e a posição das personagens
  coincidirem; (3) só depois render. No script v2: `Seg` (mini-cena com câmara, atores com `PoseTrack`, degraus,
  multidão à volta a vaguear em 8 grupos de rumo, vendas soltas e no chão), poses `ps_stand/ps_kneel/ps_lunge/
  ps_squat/ps_lie_reach`, `free_pair` (receita de um libertador a tirar a venda a uma vítima de pé/agachada/de joelhos)
  e o bloco visto de cima com o triângulo branco (`BLOCK_TW`). Lição: na referência as câmaras estão LONGE e altas
  (teleobjetiva ~30°, a olhar um pouco para baixo, a multidão a encher o fundo); as nossas primeiras tentativas
  estavam sempre perto e baixas demais.

  **v3 (22/12/2026) — o dono: "onde está a borda onde os personagens caem? estás a usar um cubo"**: a multidão está num
  PLANALTO com PRECIPÍCIO; o cinzento anda às cegas, passa a borda e cai, e o herói atira-se ao chão na borda e
  segura-o pela mão (fica pendurado no vazio, sem chão por baixo, só a parede a descer para o negro) e puxa-o para
  cima; o 2.º salvamento (27–28,5 s) é igual noutra borda. No script: `Seg(cliff=(x_borda, 0))` + `draw_cliff`
  (vazio escuro, tampo do planalto, parede a escurecer para baixo, fio de luz na aresta; a multidão só no planalto),
  `hang_pose` (pendurado por uma mão, a outra na parede, pernas a baloiçar), câmara do lado do vazio a olhar para a
  borda. Lição: ver a referência em tamanho grande nos momentos-chave e perceber O QUE É o cenário (borda de um
  precipício ≠ degrau), não só a posição dos bonecos; não substituir por um objeto genérico.

  **ABANDONADO pelo dono (22/12/2026, depois da v3): "esquece isto, não sabes fazer".** Não retomar o #026 nem
  propor cópias plano a plano de vídeos de referência com este motor sem o dono pedir explicitamente.


- **#027 a mochila (`videos/027_mochila.py`, 24/12/2026)**: metáfora simples (sem nomes, sem texto além das pedras).
  Encosta numa crista a 30° (silhueta contra o céu, face de rocha a pique à frente, cordilheiras e névoa atrás),
  boneco #022 (chapado, luvas) com mochila gigante (prisma de cantos arredondados com fitas e bolso, pedras a
  transbordar; `fullness` encolhe-a). Gancho: curvado, cai sobre um joelho em 1,02 s; passos pesados nas batidas;
  corredor leve passa à frente (3,5–5,5 s); cai de joelhos 7,50, a mochila sai das costas e bate no chão 8,22, vira-se
  de joelhos para a câmara; uma pedra por batida (9,66…13,26: WHAT THEY THINK, PAST MISTAKES, SELF-DOUBT, OTHERS'
  EXPECTATIONS, FEAR, COMPARISON; mostra-a à câmara na batida e atira 0,24 s depois, física com ressaltos no trilho);
  REGRET puxada a tremer na pausa e atirada no drop; levanta-se, mochila vazia ao ombro, corre ao nascer do sol e
  ergue o punho no cume (20,46), corte 21,17. X-COOL no 0. Render 4 processos ~2 min.
  Lições: palavras nas pedras só se leem com a câmara a ≤3 m e pedras de ~0,45 m; de joelhos visto de frente parece
  de pé (a continuidade da queda lateral ajuda); alvo da mão fora do alcance faz o IK esticar e saltar (limitar ao
  comprimento do braço antes de misturar).

- **#028 pipeline (`videos/028_pipeline.py`, 24/12/2026)**: cópia plano a plano (pedido do dono: "cópia com melhoramentos de
  design apenas") do Short de referência `ref/loop028/ref.mp4` (CEO / MANAGEMENT / EMPLOYEE ligados por um cano de moedas).
  Um só plano fixo 2D, **loop perfeito de 15,07 s** (452 frames, período medido na referência; tudo é função de `t mod T`,
  incluindo emissões de moedas, manivela com nº inteiro de voltas e caudas do som). Tudo em coordenadas da gravação de
  referência ("rec", 1170 px de largura) convertidas por uma só transformação (`S`, `RC`, `SC`) → tempos e posições
  copiam-se direto. Bonecos 2D próprios no script (`Body`: anca/pescoço/cabeça explícitos por pose, IK com lado fixo =
  cotovelos/joelhos nunca trocam, braços "de borracha" `stretch` para o CEO e a gerência; CEO com tronco em feijão `bx,by,brx,bry,bang`).
  Ferramentas: `--sb` (nós | referência no mesmo segundo), `--strip`, `--check`, `--sfx` (som das moedas sintetizado
  e sincronizado: tique no cano, tilintar na boca, duplo tilintar no monte, "bonk" e "glup" da moeda única, sala curta,
  mistura em anel). Capa `videos/028_thumb.py` ("KNOW YOUR / WORTH"). Texto em `out/028_pipeline_post.md`: título/descrição
  adaptados ao tema (trabalho/empresa), não ao formato "A vs B".

- **#029 A ponte (EGO vs FEAR vs DISCIPLINE, 26/12/2026): REJEITADO pelo dono** ("não gostei de nada, não vou querer nada disto"). Não publicar nem retomar; ficheiros no ramo `claude/stickman-ponte` só como registo.

## Produção
- **Tudo por código** (pycairo/numpy + ffmpeg). **Zero créditos do Higgsfield.**
- **Sem música no ficheiro final:** o dono junta o som (do autor que ele escolhe) na app do YouTube. O vídeo sai mudo
  ou só com efeitos sonoros mínimos, cronometrado para o drop cair no momento escolhido para esse vídeo. Indicar ao dono o segundo da música a usar.
- Nada de automatismos nem envio para o YouTube: o vídeo é entregue ao dono como ficheiro (pasta `stickman/out/`, não versionar mp4 grandes se não for preciso).
- Código partilhado em `stickman/lib/`, um script por vídeo em `stickman/videos/NNN_nome.py`.
- Poses em `lib/stick.py`: subida/pedra, flexões, elevações, picareta, corrida, socos e **peso morto** (`deadlift_pose`/`deadlift_bar`, #005).
  O #005 (`videos/005_lift.py`) tem também títulos que mudam com a história, contador "DAY N", kg por cima de cada um e frase final por cima da ação (sem parar o vídeo, a pedido do dono).

## Entrega final (pedido do dono, 28/11/2026)
Sempre que um vídeo fica fechado e é hora de publicar, entregar SEMPRE, separados e prontos a copiar:
1. **Título**: **frase introspetiva sobre o tema que se aplique a outras coisas da vida** (sem descrever a cena, sem números do vídeo), + emoji + 2–3 hashtags; **máximo 100 caracteres**, contar antes de entregar (decisão do dono, 05/12/2026, #009: "Most dreams don't die from failing. They die at the edge."; antes era "A vs B vs C…: <prova>").
2. **Descrição** (uma linha curta por personagem com o que lhe aconteceu, "Only one…", pergunta final "Which one are you? 👇", hashtags).
3. **Etiquetas** (separadas por vírgulas, incluir "ThePsychArena"). **Listas grandes** (pedido do dono, 08/12/2026):
   ~30 etiquetas, a encher até ~470–495 dos 500 caracteres do YouTube (contar antes: cada etiqueta com espaços
   conta +2 pelas aspas, mais as vírgulas); misturar tema do vídeo, personagens, mindset/self improvement,
   formato (stickman animation, shorts) e "ThePsychArena". Exemplo: `out/011_boss_post.md` (32 etiquetas, 472).
4. **Comentário para fixar** (reflexivo: uma ideia/lição curta sobre o que o vencedor mostra, tom pessoal; não listar as personagens).
Mais: vídeo sem música + pré-visualização com música, capa (`out/NNN_thumb.jpg`) e o segundo da música a usar na app.
**Enviar SEMPRE os vídeos e a capa ao dono na conversa** (pedido do dono, 22/12/2026: "quero os vídeos sempre aqui para os
poder abrir"): ferramenta `SendUserFile` com o final, a pré-visualização com música, a versão muda e a capa, logo que
estiverem prontos (e também os testes curtos e cada versão nova). Não basta indicar o caminho no repositório.
Guardar o texto em `stickman/out/NNN_nome_post.md`. Exemplo: `out/001_climb_post.md`.

## Biblioteca de músicas
- Variar a música entre vídeos (pedido do dono). Cada faixa em `stickman/music/` com: nome/artista (para o dono procurar na app), BPM e segundo do drop.
- `stakillaz.mp3` · Stakillaz · ~129 BPM · drop aos 20,97 s. Antes do drop o baixo desaparece aos poucos
  (17,2–20,9 s da música = 13,3–16,9 s do vídeo a começar aos 3,97 s: bom para o "quase silêncio"); mini-break do
  baixo aos 24,2–24,7 s da música (20,2–20,7 s do vídeo) e regresso forte logo a seguir (boa 2.ª entrada); outro
  corte do baixo aos ~33,9 s da música (= 30,0 s do vídeo: o corte seco final cai lá).
- `x_cool.mp3` · **X-COOL** (nome a procurar na app; nome definido pelo dono) · **82,6 BPM** (≈165 em tempo duplo; medido no #010) · drop aos **14,69 s** (o `beats.py` deteta-o sozinho), pausa 13,4–14,4 s · 40,8 s. O drop está cedo na faixa: com a música a começar no 0, cai aos 14,7 s do vídeo. Serve para histórias com drop entre ~13 e 15 s (para drops mais tarde, o vídeo pode abrir com 1–3 s de ambiente antes de a música entrar).
- `x_cool_ultra_slowed.mp3` · **X-COOL a 0,68×** ("ultra slowed", feita por nós com `asetrate=44100*0.68,aresample,aecho`;
  na app procurar "X-COOL! (Instrumental - Ultra Slowed)") · **112,35 BPM** em tempo duplo (batida 0,534 s) · drop aos
  **21,595 s** · quase-silêncio ~15,6–21,5 s · 60,1 s. Usada no #026 a começar no 0 (drop = a 1.ª venda arrancada a outro).
