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
- **Pessoa**: de quem são as gravações e a voz. Tudo de uma pessoa fica em
  `voices/<pessoa>/`.
- **Voz de referência**: as vozes da pessoa escolhida, com player para conferir. Uma
  pessoa pode ter várias (ex.: `dario.wav`, `dario_formal.wav`).
- **👥 Gerenciar pessoas**: adicionar, renomear e apagar pessoas. Apagar remove todas as
  gravações e vozes da pessoa e pede confirmação antes.

Trocar de motor libera o anterior da memória. O novo é carregado na primeira geração:
leva de 10 a 40 s, e as gerações seguintes são mais rápidas.

## 🗣️ Sintetizar

Dois modos, escolhidos no topo da página.

### Uma pessoa

Fala o texto com a pessoa e a voz escolhidas na barra lateral.

1. Escreva o texto.
2. Escolha o idioma. A lista muda conforme o motor.
3. Opcional: dê um nome ao arquivo. O app acrescenta motor, data e hora
   (`nome_chatterbox_20261206_101500.wav`).
4. Opcional: ajuste os **parâmetros avançados**.
5. Clique em **Gerar áudio**. O resultado toca na página e fica em `output/`.

### Diálogo (várias pessoas)

Escreva um roteiro com uma fala por linha, no formato `Nome: fala`:

```text
Dario: Oi, Maria! Tudo bem com você?
Maria: Tudo ótimo! E aí, como foi a viagem?
Dario: Foi incrível. Depois te mostro as fotos.
```

- O nome é comparado com as pessoas cadastradas sem diferenciar maiúsculas e acentos
  (`joao` casa com *João*).
- Linha sem `Nome:` continua a fala anterior.
- A página lista as pessoas do roteiro e deixa escolher a voz de cada uma (vem marcada a
  voz padrão da pessoa).
- Nome sem pessoa cadastrada gera um aviso, com a lista de nomes válidos.
- Em **Parâmetros avançados**, **Pausa entre falas** define o silêncio entre uma fala e
  outra (padrão 0,5 s).
- Cada voz é analisada uma vez só, mesmo que a pessoa fale várias vezes. O arquivo sai
  como `dialogo_<motor>_<data>.wav`.

### Progresso e textos longos

Textos longos são divididos em partes (frases agrupadas até 160 caracteres no Chatterbox
e 200 no XTTS), geradas uma a uma e emendadas com pausas curtas. Não há limite de tamanho.
A página avisa antes quantas partes serão geradas.

Durante a geração, a barra mostra:

```text
Parte 3/6 · gerando · ~4.2 s de áudio · 87 s decorridos
"Lembro das manhãs de domingo, do cheiro de café…"
```

- **Parte**: qual trecho do texto está sendo gerado agora (aparece embaixo). No diálogo,
  mostra também quem está falando.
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

Monta a voz de referência **da pessoa selecionada na barra lateral**, a partir de um
roteiro com cobertura fonética. O primeiro trecho já vem com o nome da pessoa. Para
gravar outra pessoa, troque na barra lateral: cada uma tem seus próprios takes. Detalhes
em [gravacao.md](gravacao.md).

1. Abra a aba de um trecho, leia o texto em destaque e clique no microfone.
   O navegador pede permissão para usar o microfone na primeira vez.
2. Veja as métricas (duração, pico, clipping, sinal/ruído) e os avisos.
3. Clique em **Salvar take**. A aba ganha ✅ e o arquivo vai para `voices/<pessoa>/takes/`.
   Para refazer, apague o take e grave de novo.
4. Em **Montar voz de referência**, escolha os takes e a ordem (o primeiro pesa mais),
   o nome da voz, a pausa entre takes e o corte de silêncio.
5. **Montar e salvar voz** cria `voices/<pessoa>/<nome>.wav` com pico normalizado em -1 dBFS e já
   seleciona essa voz na barra lateral.
6. **Ouvir teste com esta voz** gera uma frase curta com o motor atual.

A seção **Gravação livre ou envio de arquivo** salva um áudio qualquer como voz da pessoa,
sem o roteiro.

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
.venv/bin/python synthesize.py "Texto" --pessoa maria  # voz padrão da pessoa
.venv/bin/python synthesize.py "Texto" \
    --engine xtts_v2 --lang pt \
    --voice voices/dario/dario.wav --output saida.wav
.venv/bin/python synthesize.py --dialogo roteiro.txt --pausa 0.7
.venv/bin/python synthesize.py --list-pessoas        # pessoas e vozes
.venv/bin/python synthesize.py --list-engines        # motores, estado e idiomas
```

Sem `--output`, o arquivo vai para `output/audio.wav`. Sem `--pessoa` nem `--voice`, usa a
primeira pessoa com voz. A CLI usa os parâmetros padrão de cada motor. O arquivo de
`--dialogo` usa o mesmo formato `Nome: fala` da interface.

Também é possível usar como biblioteca:

```python
from synthesize import synthesize

from engines import Segment
from synthesize import synthesize, synthesize_segments

synthesize("Bom dia!", voice="voices/dario/dario.wav", exaggeration=0.7, output="bom_dia.wav")
synthesize_segments(
    [Segment("Oi!", "voices/dario/dario.wav"), Segment("Olá!", "voices/maria/maria.wav")],
    output="conversa.wav",
)
```

`record.py` grava pelo terminal: `python record.py "Maria" 45` cria a pessoa, se não
existir, e grava 45 s em `voices/maria/maria.wav`. A página *Treinar gravação* faz o
mesmo com mais controle.

## Várias pessoas usando ao mesmo tempo

Para outras pessoas usarem o app de outros computadores ou celulares na mesma rede:

```bash
.venv/bin/streamlit run app.py --server.address 0.0.0.0
```

e acesse `http://<ip-deste-computador>:8501`.

- Cada navegador tem a própria sessão (pessoa, motor e textos independentes).
- O modelo é um só no servidor, então as gerações entram numa **fila**: quem clicar
  enquanto outra geração roda vê "Aguardando a vez" e começa logo depois.
- **Gravar pelo navegador fora do `localhost` exige HTTPS** (regra dos navegadores para o
  microfone). Gere um certificado e inicie com ele:

  ```bash
  openssl req -x509 -newkey rsa:2048 -nodes -days 365 \
      -keyout key.pem -out cert.pem -subj "/CN=localvoice"
  .venv/bin/streamlit run app.py --server.address 0.0.0.0 \
      --server.sslCertFile cert.pem --server.sslKeyFile key.pem
  ```

  Acesse `https://<ip>:8501` e aceite o aviso de certificado autoassinado. Sem HTTPS, os
  outros aparelhos ainda podem gerar áudio e enviar arquivos; só não gravam pelo microfone.
- Não há login: qualquer pessoa com acesso à rede vê e usa todas as vozes. Use apenas em
  rede de confiança.
