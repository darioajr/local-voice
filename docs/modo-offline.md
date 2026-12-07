# Modo offline

Com os modelos copiados para dentro do projeto, o LocalVoice funciona **sem internet**:
interface, síntese e linha de comando.

## Preparar

1. Com internet, abra **Modelos offline**.
2. Na aba do motor, clique em **Baixar … para uso offline**.
   - XTTS v2: marque antes o aceite da licença CPML (somente uso não comercial).
3. Clique em **Testar carregamento offline** para confirmar.

O rótulo do motor na barra lateral passa a mostrar `offline`.

## Onde ficam os arquivos

```
models/
├── chatterbox/                          # ~3,0 GB, de ResembleAI/chatterbox
│   ├── t3_mtl23ls_v2.safetensors        # modelo de texto para fala
│   ├── s3gen.pt                         # gerador de áudio
│   ├── ve.pt                            # codificador de voz
│   ├── grapheme_mtl_merged_expanded_v1.json
│   ├── conds.pt
│   └── models--ResembleAI--chatterbox/  # Cangjie5_TC.json (só para chinês)
└── xtts_v2/                             # ~1,9 GB, de tts-hub/XTTS-v2
    ├── model.pth
    ├── config.json
    ├── vocab.json
    ├── speakers_xtts.pth                # opcional
    ├── mel_stats.pth                    # opcional
    └── LICENSE.txt
```

## Como funciona

- **Download**: para cada arquivo, o app tenta primeiro o cache do Hugging Face
  (`~/.cache/huggingface`). Se encontrar, copia sem usar a rede; senão, baixa com
  `hf_hub_download`. Uma falha no meio mantém os arquivos já prontos; basta clicar de novo.
- **Carregamento**: com todos os arquivos obrigatórios presentes, o motor carrega a cópia
  local (`ChatterboxMultilingualTTS.from_local` ou `Xtts.load_checkpoint`) dentro de
  `engines.hf_offline()`, que liga o modo offline do `huggingface_hub` só durante a
  carga. Nenhuma requisição de rede é feita.
- **Sem cópia local**: o Chatterbox volta a usar o cache do Hugging Face (e baixa, se
  preciso). O XTTS v2 não tem esse fallback: exige a cópia local.

O funcionamento offline foi verificado com a rede bloqueada (proxy inválido) e o cache do
Hugging Face vazio: a interface e o `synthesize.py` geraram áudio normalmente.

## O que mais precisa estar instalado

- Pacotes Python do `.venv` (`pip install -r requirements.txt`), instalados com internet
  uma única vez.
- A marca d'água do Chatterbox (Perth) já vem dentro do pacote; não baixa nada.

## Levar para outra máquina

Copie a pasta inteira do projeto, incluindo `models/`. O `.venv` só funciona em máquina
com o mesmo sistema operacional, arquitetura e versão de Python. Fora disso, recrie o
`.venv` com `pip install -r requirements.txt` (precisa de internet) e mantenha o `models/`.

## Liberar espaço

**Apagar cópia local** (com confirmação) remove `models/<motor>/`. O cache do Hugging
Face em `~/.cache/huggingface` é separado e não é afetado: apague-o à parte se quiser.
