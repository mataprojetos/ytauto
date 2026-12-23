# LF002 · storyboard do cap. 3 · Two roads (fase 1, 23/12/2026)

Folha: `out/cap03_storyboard.png` (frames em `out/cap03_sb/`). Script: `lf002.py --cap 3 --sb`.
Voz Kokoro `am_michael` 0.95 gerada (`voz/cap03.wav`, 85 s); tempos = vídeo completo (o cap. 3 começa a 2:01).
Planos de ecrã inteiro alternados com o nome no canto; na faculdade têm 18 anos (`dress.age("18")`), na parte da avó
são adultos. Cenários novos em `sets_lf.py`: `dorm`, `warehouse`, `lecture_hall` (+ diapositivo 206 BONES), `cafe`,
`ryan_room` (+ `screen_text`: perguntas escritas no portátil), `waiting_room`, `clock_face`, `doctor_office`,
`dawn_city`, `bus_interior(night=True)`, `alarm_clock`. Idade "10" para crianças.

| # | Tempo | Plano | Ação | Som (fase 2) |
|---|---|---|---|---|
| 3.1 | 2:01–2:06.8 | A cidade de madrugada | «From that day on… two different lives.» | cidade a acordar, muito baixo |
| 3.2 | 2:06.8–2:08.9 | ETHAN · quarto da residência | O despertador toca às 6:00; senta-se na cama | despertador (curto, baixo) |
| 3.3 | 2:08.9–2:12.5 | RYAN · armazém | Sai do turno da noite pelo portão, cansado, para a madrugada | ronco do armazém, passos |
| 3.4 | 2:12.5–2:18.7 | ETHAN · anfiteatro | A tirar notas; no ecrã o esqueleto e «206 BONES» | murmúrio de sala, caneta baixinha |
| 3.5 | 2:18.7–2:23.7 | RYAN · armazém à noite | Carrega caixas entre as estantes | pousar caixa, ronco |
| 3.6 | 2:23.7–2:28.0 | Café do campus | Ethan com dois colegas a rir | esplanada, chávenas |
| 3.7 | 2:28.0–2:32.6 | RYAN · autocarro à noite | Sozinho, a olhar pela janela, a cidade iluminada a passar | motor do autocarro |
| 3.8 | 2:32.6–2:36.4 | ETHAN · secretária à noite | A estudar o coração no livro, candeeiro | silêncio do quarto |
| 3.9 | 2:36.4–2:47.4 | RYAN · ao portátil | As três perguntas escritas no ecrã com a voz | teclado baixinho |
| 3.10 | 2:47.4–2:51.2 | Montagem | Os mesmos planos cada vez mais depressa, folhas de calendário a voar | — |
| 3.11 | 2:51.2–2:54.6 | Quarto da avó, inverno | A avó doente na cama, o Ryan sentado ao lado; neve lá fora | relógio, vento lá fora |
| 3.12 | 2:54.6–2:58.6 | Sala de espera | Cheia: cadeiras todas ocupadas, gente no chão, crianças | murmúrio, criança a chorar baixinho |
| 3.12b | 2:58.6–3:04.4 | Panorâmica | Pela sala até ao velho a dormir encostado à parede | idem |
| 3.13 | 3:04.4–3:07.4 | O relógio da parede | Os ponteiros correm 11 horas; lá fora anoitece | tique-taque a acelerar |
| 3.14 | 3:07.4–3:10.6 | Consultório | O médico olha para o relógio; a consulta acaba | — |
| 3.15 | 3:10.6–3:18.6 | Autocarro à noite | A avó segura-lhe a mão: «Somebody should fix that place.»; ele olha pela janela | motor |
| 3.16 | 3:18.6–3:28 | RYAN à janela | As luzes da cidade a passar; fade | motor a apagar |

## Revisão (pedidos do dono, 23/12/2026)
- Cidade da madrugada com o mesmo chão, ruas, candeeiros e neblina da cidade à noite (`sets_lf.city_ground`).
- Sentados sem atravessar cadeiras: `lf_core.seated_person` / `chair_parts` (cadeira no sítio e rumo exatos da
  bacia; o encosto desenha-se antes ou depois da pessoa conforme está atrás ou à frente dela, vista da câmara).
  Café, secretárias, quarto da avó e consultório passaram a usá-lo.
- Sala de espera refeita: uma fila de 6 cadeiras encostada à parede, todas ocupadas, e pouca gente à volta (mãe com a
  criança a chorar, uma pessoa sentada no chão, o velho a dormir encostado à parede); câmaras fora das pessoas.
- Anfiteatro: painel da bancada à frente e bancos (os alunos já não ficam sentados no ar nem com as pernas no painel).
- Autocarro à noite: prédios com montras e janelas acesas, passeio e candeeiros a passar lá fora.
- Revisão crítica (23/12/2026): «6:00» dentro do mostrador; caixa do armazém vista de frente (nos braços dele);
  prateleiras desenhadas por nível (as tábuas já não cortam as caixas); Ethan à secretária com os antebraços
  pousados e um **coração humano anatómico** no livro (virado para ele) e no cartaz; candeeiro a sério; portátil em
  ponto de vista sem o corpo a tapar; no consultório o Ryan já não está dentro da secretária e vê-se a cara da avó.
