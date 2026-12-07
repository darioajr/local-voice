# Guia de gravação

A qualidade da voz clonada depende quase toda da gravação de referência. Este guia
explica o que os motores aproveitam dela e como gravar bem.

## O que os motores fazem com a referência

Chatterbox e XTTS v2 são **zero-shot**: não existe treino nem ajuste fino do modelo. A
cada geração, o motor analisa o áudio de referência e imita a voz. Consequências:

- Gravar mais não "ensina" o modelo; melhora só a referência.
- Trocar a referência muda o resultado na hora, sem esperar treino.

| | Chatterbox | XTTS v2 |
|---|---|---|
| Timbre, ritmo e estilo | primeiros **10 s** (e 6 s para o estilo de fala) | primeiros **30 s** (ajustável de 6 a 60 s) |
| Identidade do falante | áudio inteiro, com silêncios removidos | trechos dentro do limite acima |

Por isso, a referência ideal:

1. **Começa pelo melhor take**: limpo, natural, no tom que você quer ouvir de volta.
2. Tem entre **20 e 60 s** no total, com sons variados.
3. Não tem ruído, eco, música nem outra voz.

## Como gravar

### Ambiente

- Cômodo silencioso, com móveis, cortinas ou roupas (menos eco). Evite banheiro e cozinha.
- Desligue ventilador, ar-condicionado e notificações.

### Microfone

- Fone com microfone ou microfone USB costuma soar melhor que o embutido do notebook.
- Mantenha 15 a 20 cm da boca, sempre na mesma distância, levemente de lado para evitar
  estalos de "p" e "b".

### Fala

- Use seu tom natural, sem "voz de locutor", a menos que queira esse estilo.
- Respeite pontuação e pausas. Deixe cerca de 1 s de silêncio antes e depois.
- Errou ou tropeçou? Grave o trecho de novo.

**Formato**: o app grava a 44,1 kHz (o padrão do Streamlit seria 16 kHz, que perde
agudos da voz). Para enviar um arquivo, prefira WAV ou FLAC.

## Métricas de qualidade

Cada take mostra:

| Métrica | Bom | Problema |
|---|---|---|
| Duração | ≥ 5 s | Curto demais para análise |
| Pico | entre -20 e -1 dBFS | Abaixo de -20: volume baixo |
| Clipping | < 0,1 % | Distorção: afaste-se ou reduza o ganho |
| Sinal/ruído | ≥ 20 dB | Ruído de fundo alto |

A relação sinal/ruído é uma estimativa: compara os trechos mais fortes (fala) com os
mais fracos (silêncio) da gravação.

## O roteiro de leitura

`training_texts.py` traz 8 trechos originais em português do Brasil, cerca de 3 minutos
de leitura no total. Cada um foca um grupo de sons e um estilo de fala:

| # | Trecho | Foco | Estilo |
|---|---|---|---|
| 1 | Apresentação | Vogais orais, ditongos eu/ou | Natural (melhor para abrir a referência) |
| 2 | Vogais e sons nasais | ã ẽ ĩ õ ũ, é/ê, ó/ô | Pausado |
| 3 | Consoantes chiadas e palatais | lh, nh, ch/x, j/g, rr, r brando | Descontraído |
| 4 | Encontros consonantais | pr br tr dr cr gr fr vr pl bl cl gl fl, ti/di | Firme e rápido |
| 5 | Perguntas e exclamações | Entonação interrogativa e exclamativa | Expressivo |
| 6 | Números, datas e valores | Números, horas, valores, x = ks | Preciso |
| 7 | Narrativa com ditongos | ai ei éi oi ói ui au éu ou, ãe õe ão, l final | Emotivo |
| 8 | Tom profissional | Proparoxítonas, palavras longas | Formal |

### Cobertura fonética

| Grupo | Exemplos no roteiro |
|---|---|
| Vogais orais | a, é, ê, i, ó, ô, u |
| Vogais nasais | manhã, bem, ninguém, som, um/mundo |
| Ditongos orais | pai, deixou, ideia/papéis, noite, herói, muito, saudade, céu, meu, viu, outono |
| Ditongos nasais | pão, mãe, põe, muito |
| Oclusivas | p, b, t, d, k (casa, quadro), g (graça) |
| Fricativas | f, v, s (sol, ss, ç), z (zero, casa), ch/x (chá, caixa), j/g (joia, gente) |
| Nasais | m, n, nh (vizinha) |
| Líquidas | l, lh (filho), r brando (para), r forte (carro, rua), r final (parar) |
| Palatalização | ti → tchi (tímida), di → dji (diante, disse) |
| Final de sílaba | l → u (azul, mel), s final (três, estação) |
| Encontros | pr, br, tr, dr, cr, gr, fr, vr, pl, bl, cl, gl, fl |
| Outros | x = ks (táxi), x = z (exagero) |
| Entonação | afirmação, pergunta, exclamação, narração emotiva, tom formal |

### Montagem recomendada

- **Uso geral**: todos os trechos, começando pela *Apresentação*.
- **Locução formal**: comece pelo trecho 8 (*Tom profissional*).
- **Conversa animada**: comece pelo trecho 5 (*Perguntas e exclamações*).

Você pode montar várias vozes da mesma pessoa a partir dos mesmos takes, com nomes
diferentes (`dario_formal`, `dario_animado`), e escolher qual usar em *Sintetizar*.

Cada pessoa tem seus próprios takes (`voices/<pessoa>/takes/`): para gravar outra pessoa,
escolha-a em **Quem vai gravar**.

### Adaptar o roteiro

Edite `PASSAGES` em `training_texts.py`. Cada item tem `id` (nome do arquivo do take),
`title`, `style`, `goal`, `text` e `covers`. Em `text`, `{nome}` é trocado pelo nome da
pessoa selecionada. Trocar o `id` de um trecho faz o take antigo deixar de aparecer.
