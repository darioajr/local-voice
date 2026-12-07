# Solução de problemas

## Instalação

### `ImportError: pyarrow requires NumPy 2.0 or newer, found 1.26.4`

O pyarrow 22+ exige NumPy 2, mas o chatterbox fixa `numpy<2`. Resolva com:

```bash
.venv/bin/pip install "pyarrow<22"
```

### `ModuleNotFoundError: No module named 'six'` ao usar o XTTS v2

O pacote `coqui-tts` não declara essa dependência:

```bash
.venv/bin/pip install six
```

### Conflito de versões de `torch` ou `transformers`

O `chatterbox-tts==0.1.7` fixa `torch==2.6.0` e `transformers==5.2.0`, e o `coqui-tts==0.28.0`
é compatível com elas. Instale pelo `requirements.txt` em vez de atualizar pacotes
isoladamente.

## Gravação

### O microfone não aparece ou não grava

- O navegador só libera o microfone em `localhost` ou HTTPS. Acesse por
  `http://localhost:8501`, não pelo IP da rede.
- macOS: *Ajustes do Sistema → Privacidade e Segurança → Microfone* e autorize o navegador.

### "Ruído de fundo alto" mesmo em silêncio

Desligue a redução de ruído ou o "isolamento de voz" do sistema (eles criam artefatos),
afaste o microfone de ventiladores e teste outro microfone.

### "Volume baixo"

Aumente o ganho de entrada em *Ajustes do Sistema → Som → Entrada* ou aproxime-se do
microfone.

## Geração

### A voz gerada não parece comigo

- Comece a referência pelo take mais limpo (veja [gravacao.md](gravacao.md)).
- Confira as métricas: ruído e eco pioram muito o resultado.
- Teste o outro motor.
- Gere no mesmo idioma da gravação; vozes em outros idiomas podem ficar com sotaque.

### "Gerando áudio…" parece não terminar

Veja a barra de progresso: se a parte atual ou os segundos de áudio estão subindo, está
gerando. A geração é lenta: no Mac, o Chatterbox leva cerca de 4,5 s para cada segundo de
áudio e o XTTS v2 cerca de 2 s. Um parágrafo leva alguns minutos.

O terminal onde o Streamlit roda também mostra a barra `Sampling` do Chatterbox, token a
token.

CPU baixa no Monitor de Atividade não quer dizer travado: com MPS, o trabalho do
Chatterbox roda na GPU (veja a aba *GPU* do Monitor de Atividade).

Para textos longos, o XTTS v2 é mais rápido.

### Fala corta antes do fim ou repete palavras

O texto já é dividido em partes curtas automaticamente. Se ainda acontecer, aumente o
*Repetition penalty* ou reduza a *Temperature*.

### Fala rápida demais ou emotiva demais (Chatterbox)

Reduza *Exaggeration* para 0,3–0,4 e/ou *CFG weight* para 0,3.

### Primeira geração muito lenta

É a carga do modelo (10–40 s). As seguintes reaproveitam o modelo em memória.
Trocar de motor descarta o anterior e carrega o novo.

### XTTS v2 roda na CPU no Mac

Ele roda em CPU, porque o MPS não suporta todas as operações. Mesmo assim, nos testes num
Mac ele foi mais rápido que o Chatterbox no MPS (cerca de 2 s contra 4,5 s por segundo de
áudio). Em máquinas com GPU NVIDIA ele usa CUDA automaticamente.

## Modo offline

### "XTTS v2 não está baixado"

Baixe em *Modelos offline* (exige aceitar a licença CPML).

### Download interrompido

Clique em **Baixar** de novo: arquivos completos são mantidos e só os que faltam são
baixados. Para refazer tudo, marque **Baixar de novo**.

### Quero conferir que não há acesso à rede

Desconecte a internet e use **Testar carregamento offline** ou gere um áudio. Com a cópia
local completa, nada é baixado.

### Falta espaço em disco

Apague a cópia local de um motor em *Modelos offline*. O cache do Hugging Face fica à
parte em `~/.cache/huggingface/hub` (cerca de 3 GB do Chatterbox) e pode ser removido
depois de criada a cópia local.
