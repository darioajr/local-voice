# Arquitetura

## Módulos

```
app.py ──► views/*.py ──► common.py ──► engines.py ──► chatterbox / TTS (coqui)
                 │                                ▲
                 └──► training_texts.py           │
synthesize.py ────────────────────────────────────┘
```

| Módulo | Responsabilidade | Depende do Streamlit? |
|---|---|---|
| `engines.py` | Interface `Engine` e motores (Chatterbox, XTTS v2): arquivos, idiomas, parâmetros, carga e geração | Não |
| `common.py` | Caminhos (`voices/`, `output/`), cache do modelo, `synthesize_to_file`, sliders dos parâmetros, análise de áudio | Sim |
| `app.py` | Navegação (`st.navigation`) e barra lateral (motor e voz) | Sim |
| `views/` | Uma página por arquivo | Sim |
| `training_texts.py` | Dados: roteiro de leitura e checklist fonética | Não |
| `synthesize.py` | CLI e função `synthesize()` reutilizável | Não |

`engines.py` não importa Streamlit; por isso a CLI e a interface compartilham os
mesmos motores.

## Estado entre páginas

Ficam em `st.session_state`:

| Chave | Conteúdo |
|---|---|
| `engine_key` | Motor escolhido na barra lateral |
| `voice_select` / `voice_path` | Nome e caminho da voz de referência |
| `pending_voice` | Pedido de troca de voz feito por uma página (aplicado no próximo rerun, antes do widget existir) |
| `last_output`, `last_elapsed` | Último áudio gerado em *Sintetizar* |
| `built_voice` | Última voz montada em *Treinar gravação* |

## Cache do modelo

```python
@st.cache_resource(max_entries=1)
def load_model(engine_key, device, local): ...
```

- `max_entries=1` mantém **um** modelo na memória: trocar de motor descarta o anterior
  (cada um ocupa de 2 a 4 GB).
- `local` entra na chave do cache, então baixar a cópia offline força recarregar dela.
- As ações de download, teste e remoção em *Modelos offline* chamam `load_model.clear()`.

## Fluxo de uma geração

1. `views/sintetizar.py` lê o texto, o idioma e os parâmetros (`render_params(engine)`).
2. `common.synthesize_to_file()` pega o modelo do cache e chama `engine.synthesize()`, que:
   1. divide o texto em partes de até `engine.max_chars` caracteres (`split_text`: frases,
      depois vírgulas, depois palavras);
   2. chama `engine.prepare()` **uma vez** para analisar a voz de referência;
   3. chama `engine.generate_chunk()` para cada parte e emenda com pausas de 0,25 s.
3. O resultado `(áudio float32 mono, sample_rate)` é salvo em WAV PCM 16 bits em
   `output/<prefixo>_<motor>_<data>.wav`.

### Progresso

`engine.synthesize(progress=callback)` chama o callback com um objeto `Progress` (parte
atual, total de partes, texto, etapa e, quando o motor informa, tokens gerados). Na
interface, `common.progress_ui()` transforma isso numa barra; na CLI, em linhas no terminal.

O Chatterbox não tem callback próprio. `_watch_tqdm()` troca, durante a geração, o `tqdm`
do módulo `chatterbox.models.t3.t3` por uma subclasse que avisa a cada token. O XTTS
informa só a troca de parte.

### Por que dividir o texto

- O Chatterbox para em 1000 tokens (40 s de áudio) por geração: texto além disso era
  cortado.
- Cada token fica mais lento conforme a parte cresce. Medido num Mac (MPS), texto de 541
  caracteres:

  | `max_chars` | Áudio | Tempo | Observação |
  | --- | --- | --- | --- |
  | 300 | 34 s | 306 s | falas encerradas antes da hora (EOS forçado por repetição) |
  | 160 | 45 s | 203 s | texto completo |

- O XTTS v2 corta frases acima de ~200 caracteres em português (`max_chars = 200`).

## Fluxo da montagem de voz

1. Cada take é gravado com `st.audio_input(sample_rate=44100)`, analisado
   (`common.analyze_audio`) e salvo em `voices/takes/<id>.wav`.
2. **Montar e salvar voz**: para cada take escolhido, converte para mono, reamostra para
   44,1 kHz se preciso, corta silêncio das pontas (`librosa.effects.trim`), concatena com
   pausas, normaliza o pico em -1 dBFS e salva em `voices/<nome>.wav`.

## Adicionar um motor

1. Em `engines.py`, crie uma subclasse de `Engine`:

```python
class MeuMotor(Engine):
    key = "meu_motor"                  # vira a pasta models/meu_motor/
    label = "Meu Motor"
    description = "Uma linha sobre o motor."
    repo_id = "org/repo-no-hugging-face"
    files = ["model.safetensors", "config.json"]   # obrigatórios para modo offline
    optional_files = []
    size_hint = "~1 GB"
    license_name, license_url, license_summary = "Apache-2.0", "https://…", "Uso livre."
    license_required = False           # True exige aceite antes do download
    hub_fallback = False               # True: carrega do HF quando não há cópia local
    languages = {"pt": "Portuguese", "en": "English"}
    params = [Param("speed", "Velocidade", 0.5, 2.0, 1.0, 0.05)]
    max_chars = 200                    # tamanho máximo de cada parte do texto

    def load(self, device):
        with hf_offline():
            return carregar_modelo(self.local_dir, device)

    def prepare(self, model, voice_path, params):
        # Roda uma vez por geração: analise a voz aqui, não em generate_chunk.
        return model.embed_voice(voice_path)

    def generate_chunk(self, model, cond, text, language, params, on_step):
        # on_step(passo, total) é opcional: chame se o modelo expõe progresso.
        audio = model.tts(text, lang=language, voice=cond, **params)
        return audio.astype("float32"), 24000
```

2. Registre em `ENGINES`:

```python
ENGINES = {e.key: e for e in (ChatterboxEngine(), XTTSEngine(), MeuMotor())}
```

Pronto: o motor aparece na barra lateral, em *Modelos offline* (com download e progresso),
na *Sintetizar* (idiomas e sliders) e em `synthesize.py --engine meu_motor`.

Métodos opcionais:

- `device()`: sobrescreva se o motor não roda bem em algum acelerador (o XTTS usa CPU no
  lugar de MPS).
- `after_download()`: downloads extras fora da lista `files` (o Chatterbox baixa o mapa
  Cangjie para chinês).

## Decisões técnicas

- **Gravação a 44,1 kHz**: o padrão do `st.audio_input` é 16 kHz, que corta frequências
  acima de 8 kHz. O Chatterbox trabalha a 24 kHz internamente.
- **XTTS v2 em CPU no Mac**: o backend MPS do PyTorch não cobre todas as operações do XTTS.
- **`pyarrow<22`**: versões novas exigem NumPy 2, e o chatterbox fixa `numpy<2`.
- **Offline sem variável de ambiente global**: `hf_offline()` liga
  `huggingface_hub.constants.HF_HUB_OFFLINE` só durante a carga, para que os downloads
  continuem funcionando na mesma sessão.
