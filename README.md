# 🎙️ LocalVoice

Clonagem de voz local para várias pessoas: cada pessoa grava alguns minutos de voz e o
app gera fala a partir de qualquer texto (ou diálogos entre elas), em português e em mais
de 20 idiomas, **sem depender de serviços na nuvem**.

Interface em Streamlit, motores de voz intercambiáveis (Chatterbox e Coqui XTTS v2) e
modo offline completo.

## Funcionalidades

- **Várias pessoas** – cada pessoa tem o próprio perfil, com gravações e vozes separadas.
  Escolha quem está gravando ou falando na barra lateral.
- **Sintetizar** – digite um texto, escolha idioma e motor, ajuste expressividade e
  velocidade, ouça e baixe o WAV. Textos longos são divididos automaticamente, com barra
  de progresso.
- **Diálogos** – escreva um roteiro `Nome: fala` e cada linha sai com a voz da pessoa
  certa, num áudio só.
- **Treinar gravação** – roteiro de leitura em português que cobre todos os sons da
  língua (vogais, nasais, ditongos, consoantes, encontros, entonações). Grave trecho por
  trecho, veja a qualidade de cada take (volume, distorção e ruído) e junte os melhores
  numa voz de referência.
- **Vários motores** – escolha entre Chatterbox Multilingual e Coqui XTTS v2 na barra
  lateral. Para adicionar outros, basta criar uma classe (veja a
  [arquitetura](docs/arquitetura.md)).
- **Modelos offline** – baixa ou copia os pesos para dentro do projeto com um clique.
  Depois disso, tudo funciona sem internet.
- **Histórico** – ouça, baixe e apague os áudios gerados.
- **Linha de comando** – `synthesize.py` para automação e scripts.

## Motores disponíveis

| | Chatterbox Multilingual | Coqui XTTS v2 |
|---|---|---|
| Idiomas | 23 | 17 |
| Tamanho | ~3,0 GB | ~1,9 GB |
| Aceleração no Mac | GPU (MPS) | CPU |
| Destaques | Controle de expressividade, marca d'água inaudível | Controle de velocidade, aceita referência longa |
| Licença | MIT (uso comercial permitido) | **CPML: somente uso não comercial** |

## Instalação

Requer Python 3.11 e cerca de 6 GB de disco para os dois modelos.

```bash
cd LocalVoice
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uso rápido

```bash
.venv/bin/streamlit run app.py
```

O navegador abre em `http://localhost:8501`. Na primeira vez:

1. **Modelos offline** → baixe o Chatterbox (e o XTTS v2, se quiser; ele exige aceitar a
   licença CPML).
2. Barra lateral → **👥 Gerenciar pessoas** → adicione cada pessoa.
3. **Treinar gravação** → com a pessoa selecionada, leia e grave os 8 trechos e clique em
   **Montar e salvar voz**. Repita para cada pessoa.
4. **Sintetizar** → *Uma pessoa* (texto com a voz escolhida) ou *Diálogo* (roteiro com
   várias pessoas) → **Gerar áudio**.

Pela linha de comando:

```bash
.venv/bin/python synthesize.py "Olá, esta é a minha voz." --pessoa dario
.venv/bin/python synthesize.py "Olá!" --engine xtts_v2 --lang pt --voice voices/dario/dario.wav --output ola.wav
.venv/bin/python synthesize.py --dialogo roteiro.txt     # linhas "Nome: fala"
.venv/bin/python synthesize.py --list-pessoas
.venv/bin/python synthesize.py --list-engines
```

## Estrutura do projeto

```text
LocalVoice/
├── app.py              # entrada do Streamlit: navegação e barra lateral (motor, pessoa, voz)
├── engines.py          # motores de voz (interface Engine, Chatterbox, XTTS v2)
├── people.py           # pessoas (perfis), migração de layout, roteiros de diálogo
├── common.py           # caminhos, cache do modelo, síntese, análise de áudio
├── training_texts.py   # roteiro de leitura com cobertura fonética
├── synthesize.py       # síntese pela linha de comando
├── record.py           # gravação simples pelo terminal (→ voices/<pessoa>/<pessoa>.wav)
├── views/
│   ├── sintetizar.py
│   ├── treinar.py
│   ├── historico.py
│   └── modelos.py
├── voices/<pessoa>/    # pessoa.json, vozes de referência (.wav) e takes/ do roteiro
├── output/             # áudios gerados
└── models/             # cópias offline: models/chatterbox/, models/xtts_v2/
```

## Documentação

- [Guia de uso](docs/guia-de-uso.md): passo a passo de cada página.
- [Guia de gravação](docs/gravacao.md): como gravar uma boa referência e o que o roteiro cobre.
- [Modo offline](docs/modo-offline.md): como os modelos são guardados e carregados sem internet.
- [Arquitetura](docs/arquitetura.md): módulos, fluxo de dados e como adicionar um motor.
- [Solução de problemas](docs/solucao-de-problemas.md)

## Licenças e uso responsável

- **Chatterbox** (Resemble AI): MIT. Todo áudio gerado leva uma marca d'água inaudível
  (Perth) que identifica o conteúdo como sintético.
- **XTTS v2** (Coqui): [Coqui Public Model License](https://coqui.ai/cpml), que **proíbe uso
  comercial** do modelo e do áudio gerado.
- Gravações de voz são dados pessoais: `voices/` fica fora do git (`.gitignore`).
- Clone apenas a sua própria voz ou a de quem autorizou explicitamente. Não use a voz
  gerada para se passar por outra pessoa nem para enganar alguém.
