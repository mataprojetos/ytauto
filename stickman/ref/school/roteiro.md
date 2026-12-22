# #025 SCHOOL vs SELF-TAUGHT: guião aprovado em conversa com o dono (22/12/2026)

Ideia do dono: um estuda medicina; o outro tenta sozinho, em casa, abrir um negócio. 1.ª reviravolta: o médico vai a uma
entrevista num hospital e o dono do hospital é o que tentou sozinho. 2.ª reviravolta: depois do acordo, o dono sai do
hospital, é atropelado e acorda na cama salvo pelo médico a quem deu emprego.

Pedidos do dono: rigor; cada plano bem detalhado; movimentos dos personagens sem erros, naturais e reais; os planos
têm de mostrar claramente o sítio (exterior do hospital no atropelamento, quarto de hospital com cama, sala de
reuniões para a entrevista, etc.). Nada de contar dias/anos: a evolução conta a história. Sem falas, sem nomes.

## Regras gerais
- Duração ~39 s = Stakillaz a começar no 0 (39,4 s). Drop 20,97 s = reviravolta da entrevista; mini-corte do baixo
  24,2–24,7 s = aperto de mão congelado; corte do baixo ~33,9 s = atropelamento (negro e silêncio). Confirmar com
  `stickman/lib/beats.py` e acertar a imagem aos tempos reais.
- Reconhecimento sem nomes por COR fixa: o médico usa SEMPRE azul (mochila azul → farda azul → gravata azul); o
  empreendedor usa SEMPRE vermelho (capuz vermelho → gravata vermelha).
- Único texto no ecrã: as cartas ACCEPTED / REJECTED e o logótipo/nome do hospital. Sem marca @.
- Bonecos chapados brancos com contorno preto, mãos em luva de cartoon (`lib2/hands.py`), esqueleto 3D com IK
  (`lib2/r3d.py`): peso, passos assentes no chão, mãos que agarram mesmo os objetos, nada a atravessar móveis.

## ATO 1: ecrã dividido em cima / em baixo (0–17 s)
1. 0–2,5 s · quartos dos dois (gancho): cada um abre uma carta da faculdade de medicina. Em cima "ACCEPTED": salta de
   alegria. Em baixo "REJECTED": amarrota a carta e senta-se ao portátil.
2. 2,5–6 s · em cima: anfiteatro da faculdade, filas de alunos, ele a tirar notas. Em baixo: quarto à noite, só a luz
   do ecrã, ele a ver tutoriais e a encher um caderno de planos.
3. 6–10 s · em cima: laboratório de anatomia (esqueleto, marquesa), depois a adormecer em cima dos livros. Em baixo:
   garagem com caixas, primeira tentativa falhada (porta fechada, chuva); volta a tentar.
4. 10–14 s · em cima: estágio de farda azul num corredor de hospital → formatura, chapéu atirado ao ar. Em baixo:
   escritório pequeno, assina papéis; pela janela uma grua a construir algo (ainda não se percebe que é um hospital).
5. 14–17 s · em cima: de fato e pasta com o currículo, a caminhar. Em baixo: de fato e gravata vermelha, de costas, a
   olhar por uma janela grande.

## ATO 2: um só ecrã (17–24,7 s)
6. 17–19 s · EXTERIOR DO HOSPITAL: a linha do meio desaparece; plano geral do edifício (cruz vermelha, nome do
   hospital, entrada das urgências, ambulância estacionada, passadeira à porta). O médico entra. (Baixo da música a
   desaparecer: tensão, quase silêncio.)
7. 19–21 s · SALA DE REUNIÕES no último andar: mesa comprida, cidade pela janela, logótipo do hospital na parede. Ele
   senta-se nervoso com a pasta. Na cabeceira, uma cadeira de costas voltadas para ele.
8. 20,97 s (drop) · a cadeira roda: é o do capuz vermelho, agora de gravata vermelha (1.ª reviravolta). Reconhecem-se;
   ele empurra o contrato pela mesa; o médico assina.
9. 24,2–24,7 s · levantam-se e apertam as mãos por cima da mesa; a imagem congela no mini-corte e o baixo regressa.

## ATO 3: acidente e hospital (24,7–39 s)
10. 24,7–28 s · VESTIÁRIO DOS MÉDICOS: o médico veste a bata branca e põe o estetoscópio (agora trabalha ali).
11. 28–33,9 s · EXTERIOR DO HOSPITAL, a mesma passadeira do plano 6: o dono sai pela porta principal ao telemóvel e
    atravessa sem olhar. ~33,0 s faróis a entrar pelo lado, a imagem fica branca; 33,9 s (corte do baixo) negro e
    silêncio. Não se vê o embate.
12. 33,9–35 s · negro, só o bip de um monitor cardíaco.
13. 35–39 s · QUARTO DE HOSPITAL: cama, monitor, soro, janela com luz da manhã. O dono abre os olhos. Ao lado da cama, um
    médico de máscara tira-a: é ele. Olham-se; o dono estende a mão da cama e repetem o aperto de mão do plano 9. Corte
    seco no fim da faixa.
