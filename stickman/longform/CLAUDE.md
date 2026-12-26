# @ThePsychArena · vídeos longos: notas para o Claude

Responde sempre em português de Portugal, de forma curta. Os vídeos são em inglês.

> Formato **separado** dos Shorts. Não se aplicam as regras de `stickman/CLAUDE.md` (Shorts) nem as do Whatifaholic (`/CLAUDE.md`). Não reutilizar o visual néon nem as fórmulas dos Shorts (4 faixas, "who wins?", "which one are you?", drop aos 17 s).

## Referência
- "Day One Films" (@dayonefilmsofficial), vídeo "DISCIPLINE | An Animated Short Film" (8atK0pF4oJY, 2:39, 7 M visualizações): curta animada com uma personagem e a luta interior ("you vs you"), capítulos curtos, vilão = voz interior.
- Análise da gravação de ecrã (10/12/2026, até 1:23):
  - Fundo quase preto, linha de chão fina, cenários mínimos; personagem simples cor de creme; luz como elemento dramático (brilho do telemóvel, foco de cima).
  - Vilão = sombra preta com contorno vermelho brilhante; paleta preto + creme + um só vermelho.
  - Câmara lateral fixa ("palco"), cortes secos a cada 2–4 s na fase de esforço; contador "DAY 1 → DAY 260" discreto no canto.
  - Voz negativa em texto vermelho minúsculo manuscrito junto ao vilão ("tomorrow.", "told you."); moral em texto branco centrado, frases curtas e citáveis.
  - Sem narração aparente; música contínua + efeitos realistas (despertador, tique-taque, socos) e silêncios antes dos momentos fortes.
- Não copiar a personagem dele: a nossa personagem é própria (ver "Personagens" abaixo).
- O dono vai enviar mais exemplos de canais semelhantes: analisar e registar aqui.

## Decisões do dono
- **Som (10/12/2026): sem música.** Só som ambiente e das ações (passos, despertador, porta, respiração, chuva, trânsito…), adaptado a cada cena, como se fosse o som real do sítio. Silêncios usados como recurso dramático.
  - Nunca usar sons da biblioteca de Shorts (ex.: Stakillaz) nos longos. Efeitos: por código ou sem direitos (Biblioteca de áudio do YouTube Studio).
- **Capa (10/12/2026): parecida com a do Day One.** Frase curta e dura em letras gigantes brancas, condensadas, contorno escuro e **ponto final** (ex.: "I'LL DO IT LATER."), a nossa personagem com emoção forte, luz dramática quente em fundo escuro, um adereço temático.
  - Capas do Day One analisadas (12 mais vistas): personagem em grande plano do peito para cima, emoção extrema (olheiras, suor, lágrimas, dentes cerrados), luz de um adereço a brilhar (telemóvel, despertador 5:00/3:00 AM, ampulheta, ícones de apps néon), fundo escuro do tema (cama, quarto, neve), texto no topo numa letra redonda e grossa, branca com contorno preto e ponto final (1–3 palavras: "DOPAMINE.", "WAKE UP.", "SOMEDAY."). Ilustração com sombras suaves e muito detalhe.
  - A nossa letra de capa: **Luckiest Guy** (OFL, em `fonts/`).
- **Personagens (10/12/2026): nada de stickman igual aos Shorts.** Personagem mais profissional, com volume, sombras, cara expressiva (olhos com pálpebras, olheiras, sobrancelhas, boca), mãos com dedos e roupa. Proposta atual: `lib/hero.py` (miúdo de capuz cinzento com cordões laranja, cabelo escuro despenteado). Cenários com muito detalhe (quarto: cortiça com objetivos, prateleira, janela com estores e luar, cama, mesa de cabeceira) e luz com bloom/grão (`lib/gfx.py`). Estudo: `estudos/estudo2.py`.
- **Sem voz (10/12/2026):** só imagem e texto no ecrã; nada de narração.
- **Duração (10/12/2026): ~3 min** por vídeo (referência Day One 2:30–3:30). Estimativa: render ~5 min por 20 s (4 processos); produção ~1–1,5 h por 20–30 s de vídeo no início.
- **Sem loop (10/12/2026):** o fim NÃO liga ao início como nos Shorts. Os longos são outro sistema: final próprio e conclusivo (frase final, resolução da história, fade).
- **Título:** frase direta que complementa a capa (ex.: "Stop Saying Later."). **Nunca repetir palavras da capa no título** (decisão do dono, 10/12/2026): capa e título somam-se, não se repetem.

- **Capa com nano_banana_pro (10/12/2026, autorizado pelo dono, 2 créditos por capa):** 1 imagem 16:9 com a nossa personagem como referência (render por código sem texto) + título por código (`estudos/capa_texto.py`). Pedir no prompt o topo ~30 % vazio e nenhum texto na imagem. Teste: `estudos/capa_v3.jpg` (saldo 674,18 → 672,18).

- **Realização (feedback do dono, cena 2 do LF001):** não repetir a mesma ação em planos seguidos (ex.: escrever no plano geral e depois no plano da folha). O plano de abertura serve para preparar (pensar, nuvem de pensamento com o objetivo, 3–4 s) e a ação acontece no plano seguinte. Sons de ação repetitivos (caneta) baixos e suaves; nunca incomodativos.

- **Corpo coerente (feedback do dono, 10/12/2026):** nada de mãos soltas — cada mão liga sempre a um braço visível (atenção à ordem de desenho: um tampo de mesa ou edredão desenhado depois tapa o braço). Braços naturais: deitado, os cotovelos ficam pousados junto ao tronco; só esticam a direito para alcançar algo. Nada deformado. Separar bem cama, chão e móveis (estrutura, bordas, sombras próprias).

- **Sons proibidos (feedback do dono, 10/12/2026):** nada de respiração, suspiros ou sopros sintetizados com ruído (soam horríveis) e nada de sons de mexer no telemóvel (toques no vidro, "swish" do scroll, murmúrio de vídeos). Cliques de ecrã só muito baixos e abafados. Nos silêncios, só o ambiente do sítio muito baixo.

- **Texto da cabeça (feedback do dono, 10/12/2026): muito texto do que ele pensa, ao longo do vídeo todo** (sem isso fica básico). `lib/thoughts.py`: pensamentos dele (branco, manuscrito Caveat, a escrever-se), voz interior (laranja, itálico, minúsculas), sussurros pequenos a flutuar (vários ao mesmo tempo nos momentos de pressão). Na viragem, a voz interior é **riscada** por um traço branco. Ritmo: uma frase nova a cada ~1–2 s nos momentos de luta; textos curtos (2–6 palavras). Listas por cena em `ep001_stop/pensamentos.py`.
- **Início nunca calmo (feedback do dono):** os primeiros segundos têm de ter muita coisa: zoom-murro no 1.º frame, chuva de pensamentos à volta da cabeça desde os 0,15 s.

- **Foto de perfil do canal (13/12/2026, escolha do dono):** estilo Day One, personagem dividida ao meio — metade stickman simples (branco, traço fino), metade o rapaz do capuz detalhado — braços cruzados, olhar decidido, fundo preto com poucas estrelas, sem auréola. Feita com nano_banana_pro: v1 `avatar_D_800.png` (stickman fino) e **v2 final `estudos/avatar/avatar_E_800.png`** com o stickman robusto e proporcional (2+2 créditos; 697,18 → 693,18).

- **Capas para "Testar e comparar" do YouTube (14/12/2026):** 3 capas muito diferentes entre si (uma hipótese por capa), imagem toda por IA (nano_banana_pro, 2 créditos cada; 693,18 → 687,18) e texto por código (`estudos/capas_teste/compor.py`). Regras de capa: 1 ponto focal com a cara a 40–60 % do quadro, emoção extrema, ≤3 palavras gigantes, contraste quente/frio com uma cor de destaque, canto inferior direito livre (duração), capa e título contam metades diferentes. LF001: A "51 TIMES." (choro + calendário de X), B "NOT TODAY." (reflexo maléfico no telemóvel), C "I'LL START MONDAY." (pânico + despertador).

## LF002 · School vs Self-taught longo (em preparação, 22/12/2026)
- Pedido do dono: versão longa (8–10 min) da história do Short #025 (um aceite em medicina, o outro rejeitado), mais pormenorizada, **com narração e legendas**. Exceção às decisões "sem voz" e "~3 min" acima, só para este formato de história narrada.
- Estilo: **motor do Short #025** (`stickman/lib2/`: r3d, dress, sets…) melhorado, com sítios novos e uma história contada ao longo do vídeo todo.
- Narração: **narrador externo**. Voz: **Kokoro `am_michael`** (escolha do dono), gerada por código, zero créditos: `pip install kokoro-onnx soundfile`; modelos `kokoro-v1.0.onnx` e `voices-v1.0.bin` das releases `model-files-v1.0` de github.com/thewh1teagle/kokoro-onnx; `Kokoro(...).create(texto, voice="am_michael", speed=0.95, lang="en-us")`. Licença Apache 2.0.
- Som: sem música; só som ambiente **baixo e nada intrusivo** (pedido do dono).
- Esqueleto da história proposto (8 capítulos, ~9 min, nomes Ethan/azul e Ryan/vermelho): à espera de resposta do dono.

## Por decidir
- Aprovação da personagem/estilo v2 (cena 1 do LF001 em revisão).

## Produção
- Tudo por código salvo autorização do dono; zero créditos Higgsfield por omissão.
- Commits em ramos `claude/longform-*`; copiar este ficheiro para o `main`.

## LF002 · produção (23/12/2026)
- Código em `longform/lf002_school/`: `lf_core.py` (16:9, legendas, nome no canto, `fig(..., age=)`), `lf002.py`
  (`--sb`, `--frames`, `--strip`, `--check`, vídeo com som), `capNN.py` (um por capítulo, tempo local), `sets_lf.py`
  (rua/casas/cerca com buraco, escola, autocarro, tabela partida, telhado à noite, hospital velho, `soft_blanket`),
  `som.py` (voz crua + ambiente baixo por código), `voz.py` (Kokoro linha a linha -> `voz/capNN.wav` + tempos).
- Idades: `lib2/dress.age("16"/"18")` encolhe os ossos no `solve`/`draw` (a cabeça fica igual); de pé, a bacia desce
  na mesma proporção (`lf_core.hip`, `walk_pose`).
- Deitado na cama: braços debaixo do cobertor mole (`soft_blanket`) e câmara de lado e por cima. Com os braços por
  cima de um cobertor-caixa, visto dos pés, parecia deformado (feedback do dono).
- Caps. 0 + 1 aprovados em storyboard e animados: `out/cap01_v1.mp4` (1:03; render refeito a 24/12/2026 com a rua revista: telhados, janelas, porta, cerca à volta, árvores).
- Cap. 2 aprovado em storyboard e animado: `out/cap02_v1.mp4` (0:58). Peças novas: `dress` com `hair`/`bun`
  (calote na cabeça vista de qualquer ângulo, `_sphere_cap`), `cap` (boné com pala), `satchel`; `sets_lf` com
  `envelope`, `mailbox(open_, letter)`, `kitchen(warm)`, `station`. Cartas lidas em plano do ponto de vista (câmara
  nos olhos, só os braços): por cima do ombro a cabeça tapava a carta.
- Cap. 6 aprovado em storyboard e animado: `out/cap06_v1.mp4` (0:42). MERIDIAN (nome no topo da torre numa faixa e na pala), átrio 9:45, corredor HUMAN RESOURCES (porta recortada pelo vão), sala de reuniões com cidade realista (`city_view`: quarteirões, ruas, parques, centenas de prédios com janelas, recuos, telhados, neblina), a cadeira que roda, memórias, contrato, aperto de mão. **Regras de oclusão aprendidas (queixas do dono, 26/12/2026):** (1) objetos repetidos (cadeiras) desenham-se SEMPRE por profundidade, nunca pela ordem da lista; (2) o encosto só tapa a pessoa se a câmara estiver ATRÁS da cadeira (teste pelo plano do encosto, não por profundidades — `lf_core.seated_person`); (3) junto a uma mesa: cadeira, pernas, tronco (e, com a câmara atrás, braços e encosto) ANTES do tampo; só braços pousados na mesa depois; (4) pessoas que interagem sentadas têm de estar viradas uma para a outra; (5) cadeira vazia = um só objeto (assento + encosto juntos). **`clock_face` estava ao espelho** (ponteiros ao contrário): corrigido; caps. 3–5 refeitos em `out/cap0N_v2.mp4`.
- Cap. 5 aprovado em storyboard e animado: `out/cap05_v1.mp4` (1:05). A clínica do Ryan nasce e cresce no terreno da colina (`hill_clinic(g)`, `clinic_site`: 1 piso -> 2.º piso -> ala -> grua + torre -> torre acabada; sem nome, só a cruz), `new_waiting_room` (relógio dos 4 minutos), graduação (`grad_stage`, `flying_cap`), ecrãs do portátil em 2D (`ui_panel`: conteúdo desenhado num canvas mapeado nos cantos do ecrã; câmara nos olhos SEM desenhar o corpo). `voz.sub_chunks` não parte «a.m.».
- Cap. 4 aprovado em storyboard e animado: `out/cap04_v1.mp4` (1:17). Banco (`bank_ext`, `bank_office`, `business_plan`), colina (`hill_land`, `rusty_sign`), sala de exame (`classroom`, `exam_paper`), ecrã dividido (câmaras com `W=960`) e flashback com os próprios planos do cap. 1 (meio dessaturado e quente). Quem está sentado a uma secretária: pernas -> tronco -> secretária -> braços (senão a anca/pernas ficam por cima do tampo). `plane_text` usa aproximação afim LOCAL (texto perto da câmara ficava esticado). `sets.desk(open_side="z1")` põe o painel do lado z0.
- Cap. 3 aprovado em storyboard e animado: `out/cap03_v1.mp4` (1:27). `topdown.plane_text` já não rebenta com planos quase de lado (freetype estragava o contexto do cairo): mede antes de transformar e salta transformações degeneradas.
- Revisão da rua (pedidos do dono, 23/12/2026): telhados com grossura (água de trás desenhada antes das paredes,
  senão o beiral de trás aparecia por cima da fachada; pontas rentes às empenas), janelas simétricas e centradas
  (3 em cima, 2 em baixo à volta da porta), porta assente no degrau de cima com almofadas e postigo, árvores SÓ nos
  terrenos dos lados e atrás (nunca à frente das casas), cerca à volta dos dois terrenos com um portão aberto no
  caminho de cada casa (`sets_lf.layer`: cerca em bocados ordenados com pessoas/caixas pelo lado da cerca em que
  estão), carteiro virado para a caixa, nomes nas legendas na cor da personagem (Ethan azul, Ryan vermelho).
- **Revisão crítica SEMPRE (pedido do dono, 23/12/2026):** antes de enviar qualquer storyboard ou capítulo, rever
  cada frame em tamanho grande à procura de: pessoas a atravessar objetos (cadeiras, mesas, camas, secretárias),
  braços esticados sem sentido, objetos a flutuar, texto fora do sítio/ao espelho, câmaras dentro de pessoas,
  adereços genéricos que não dizem o que a narração diz (ex.: coração "♥" em vez de um coração humano).
  Sentados: usar `lf_core.seated_person`/`chair_parts`. Desenhos num plano (livro, cartaz): virados para quem os lê.
