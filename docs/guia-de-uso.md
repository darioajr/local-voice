# Guia de uso

Inicie a interface com:

```bash
.venv/bin/streamlit run app.py
```

## Barra lateral

Aparece em todas as páginas.

- **Motor de voz**: escolhe o modelo usado para gerar a fala. O rótulo mostra o estado:
  - `offline`: cópia local completa, funciona sem internet;
  - `online`: sem cópia local, carrega do cache do Hugging Face e pode baixar;
  - `não baixado`: só funciona depois do download (caso do XTTS v2).
- **Dispositivo**: onde o modelo roda (CUDA, MPS ou CPU).
- **Voz de referência**: qualquer áudio em `voices/`, com player para conferir.

Trocar de motor libera o anterior da memória. O novo é carregado na primeira geração:
leva de 10 a 40 s, e as gerações seguintes são mais rápidas.

## 🗣️ Sintetizar

1. Escreva o texto.
2. Escolha o idioma. A lista muda conforme o motor.
3. Opcional: dê um nome ao arquivo. O app acrescenta motor, data e hora
   (`nome_chatterbox_20261206_101500.wav`).
4. Opcional: ajuste os **parâmetros avançados**.
5. Clique em **Gerar áudio**. O resultado toca na página e fica em `output/`.

### Progresso e textos longos

Textos longos são divididos em partes (frases agrupadas até 160 caracteres no Chatterbox
e 200 no XTTS), geradas uma a uma e emendadas com pausas curtas. Não há limite de tamanho.
A página avisa antes quantas partes serão geradas.

Durante a geração, a barra mostra:

```text
Parte 3/6 · gerando · ~4.2 s de áudio · 87 s decorridos
"Lembro das manhãs de domingo, do cheiro de café…"
```

- **Parte**: qual trecho do texto está sendo gerado agora (aparece embaixo).
- **~s de áudio**: quanto da parte atual já foi gerado (só no Chatterbox). Se esse número
  sobe, está gerando.
- **Decorridos**: tempo desde o início.

Quanto demora (medido num Mac com Apple Silicon): **Chatterbox** leva cerca de 4,5 s
para cada segundo de áudio, e **XTTS v2** cerca de 2 s. Um texto de um parágrafo
(~45 s de fala) leva uns 3 min no Chatterbox e 1,5 min no XTTS. A primeira geração soma
ainda de 20 a 30 s para carregar o modelo.

### Parâmetros do Chatterbox

| Parâmetro | Padrão | Efeito |
|---|---|---|
| Exaggeration | 0,5 | Maior deixa a fala mais emotiva e dramática |
| CFG weight | 0,5 | Menor deixa a fala mais lenta e deliberada |
| Temperature | 0,8 | Maior dá mais variação; menor, mais estabilidade |
| Repetition penalty | 2,0 | Evita repetições e travamentos |

Para uma fala expressiva, teste exaggeration 0,7 com CFG weight 0,3.

### Parâmetros do XTTS v2

| Parâmetro | Padrão | Efeito |
|---|---|---|
| Temperature | 0,75 | Variação da entonação |
| Velocidade | 1,0 | Ritmo da fala (0,5 a 2,0) |
| Repetition penalty | 10 | Evita repetições |
| Top-p / Top-k | 0,85 / 50 | Diversidade da amostragem |
| Máx. de referência | 30 s | Quanto da voz de referência é analisado |

## 🎤 Treinar gravação

Monta uma voz de referência a partir de um roteiro com cobertura fonética. Detalhes em
[gravacao.md](gravacao.md).

1. Abra a aba de um trecho, leia o texto em destaque e clique no microfone.
   O navegador pede permissão para usar o microfone na primeira vez.
2. Veja as métricas (duração, pico, clipping, sinal/ruído) e os avisos.
3. Clique em **Salvar take**. A aba ganha ✅ e o arquivo vai para `voices/takes/`.
   Para refazer, apague o take e grave de novo.
4. Em **Montar voz de referência**, escolha os takes e a ordem (o primeiro pesa mais),
   o nome da voz, a pausa entre takes e o corte de silêncio.
5. **Montar e salvar voz** cria `voices/<nome>.wav` com pico normalizado em -1 dBFS e já
   seleciona essa voz na barra lateral.
6. **Ouvir teste com esta voz** gera uma frase curta com o motor atual.

A seção **Gravação livre ou envio de arquivo** salva um áudio qualquer como voz, sem o
roteiro.

## 📂 Histórico

Lista os áudios de `output/`, do mais novo para o mais antigo, com player, download e
exclusão.

## 💾 Modelos offline

Uma aba por motor, com:

- tamanho, repositório e licença;
- tabela de arquivos (✅ pronto, ❌ obrigatório faltando, ➖ opcional);
- **Baixar … para uso offline**: copia do cache do Hugging Face se o arquivo já estiver
  lá; senão, baixa mostrando o progresso. O XTTS v2 exige marcar o aceite da licença CPML
  antes;
- **Testar carregamento offline**: carrega a cópia local sem rede;
- **Apagar cópia local**: pede confirmação antes.

Mais em [modo-offline.md](modo-offline.md).

## Linha de comando

```bash
.venv/bin/python synthesize.py                       # pergunta o texto
.venv/bin/python synthesize.py "Texto" \
    --engine xtts_v2 --lang pt \
    --voice voices/dario.wav --output saida.wav
.venv/bin/python synthesize.py --list-engines        # motores, estado e idiomas
```

Sem `--output`, o arquivo vai para `output/audio.wav`. A CLI usa os parâmetros padrão
de cada motor.

Também é possível usar como biblioteca:

```python
from synthesize import synthesize

synthesize("Bom dia!", engine_key="chatterbox", exaggeration=0.7, output="bom_dia.wav")
```

`record.py` grava 30 s pelo terminal direto em `voices/dario.wav`. A página
*Treinar gravação* substitui esse script, com mais controle.
