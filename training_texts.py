"""Roteiro de leitura em português do Brasil com cobertura fonética ampla.

Cada trecho foca um grupo de sons e um estilo de fala. Lidos em sequência
(~3 minutos), cobrem todas as vogais orais e nasais, os ditongos, as
consoantes (incluindo lh, nh, ch/x, j/g, r forte e brando, ti/di palatalizados,
l e s em final de sílaba), os encontros consonantais e as entonações de
afirmação, pergunta e exclamação.
"""

PASSAGES = [
    {
        "id": "01_apresentacao",
        "title": "1. Apresentação",
        "style": "Tom natural, como numa conversa tranquila.",
        "goal": "Melhor candidato para abrir a voz de referência: o modelo usa "
                "principalmente os primeiros 10 segundos para copiar timbre e ritmo.",
        "text": (
            "Olá! Meu nome é {nome}, e esta é a minha voz. Hoje vou ler alguns "
            "textos em voz alta, com calma e naturalidade, para registrar o jeito "
            "como eu falo: o ritmo, a entonação e o timbre."
        ),
        "covers": ["entonação neutra", "vogais orais", "ditongos eu/ou"],
    },
    {
        "id": "02_vogais_nasais",
        "title": "2. Vogais e sons nasais",
        "style": "Leitura pausada, articulando bem as vogais.",
        "goal": "Vogais abertas e fechadas (é/ê, ó/ô) e todas as nasais (ã, ẽ, ĩ, õ, ũ).",
        "text": (
            "A manhã estava fria, mas o sol já brilhava sobre a montanha. Na "
            "estação, um homem bem-vestido segurava pão quente, limão e um jornal "
            "antigo. Ninguém sabia quando o trem chegaria; então todos esperavam "
            "em silêncio, ouvindo o som distante do vento que vinha do fundo do mundo."
        ),
        "covers": ["ã ẽ ĩ õ ũ", "é ê ó ô", "ão", "m/n em final de sílaba"],
    },
    {
        "id": "03_consoantes",
        "title": "3. Consoantes chiadas e palatais",
        "style": "Tom descontraído, contando uma história.",
        "goal": "lh, nh, ch/x, j/g, r forte (rr e r inicial), r brando e s/ss.",
        "text": (
            "O filho da vizinha trouxe uma caixa cheia de joias, xícaras e chaves "
            "velhas. Ela achou graça, colheu flores no jardim e preparou um chá de "
            "gengibre com mel. Depois, a gente ficou na janela, olhando o carro "
            "vermelho parado na rua, enquanto o cachorro corria atrás da bola sem parar."
        ),
        "covers": ["lh", "nh", "ch / x", "j / g", "rr / r inicial", "r brando", "ss"],
    },
    {
        "id": "04_encontros",
        "title": "4. Encontros consonantais",
        "style": "Ritmo firme, um pouco mais rápido.",
        "goal": "pr, br, tr, dr, cr, gr, fr, vr, pl, bl, cl, gl, fl, e ti/di palatalizados (tchi/dji).",
        "text": (
            "Três pratos de frango grelhado, duas blusas brancas e um livro de capa "
            "preta: essa foi a lista que o professor deixou no quadro. Diante do "
            "clima instável, a atleta tímida respirou fundo, tirou o fone, "
            "cumprimentou as crianças, pegou a flauta e o globo de vidro, e disse que o problema era simples de resolver, "
            "desde que ninguém se atrasasse para o drible decisivo."
        ),
        "covers": ["pr br tr dr cr gr fr vr", "pl bl cl gl fl", "ti → tchi", "di → dji"],
    },
    {
        "id": "05_perguntas",
        "title": "5. Perguntas e exclamações",
        "style": "Expressivo: surpresa, curiosidade e alegria.",
        "goal": "Variação de entonação (subida na pergunta, ênfase na exclamação).",
        "text": (
            "Você viu que horas são? Já passou das oito! Nossa, que surpresa boa "
            "encontrar você aqui! Será que ainda dá tempo de tomar um café antes da "
            "reunião? Se não der, tudo bem: a gente conversa depois, sem pressa. "
            "Mas me conta, como foi a viagem?"
        ),
        "covers": ["entonação interrogativa", "entonação exclamativa", "ritmo coloquial"],
    },
    {
        "id": "06_numeros",
        "title": "6. Números, datas e valores",
        "style": "Claro e preciso, como quem dita informações.",
        "goal": "Números, datas, horários, valores e o x com som de ks (táxi).",
        "text": (
            "No dia vinte e cinco de dezembro de dois mil e vinte e seis, às sete e "
            "meia da noite, recebi trezentas e quarenta e duas mensagens. O telefone "
            "do escritório é nove, oito, sete, seis, cinco, quatro, três, dois, um, "
            "zero. O táxi custou cinquenta e nove reais e noventa centavos, quase o "
            "dobro de ontem, e a viagem durou uma hora e quinze minutos."
        ),
        "covers": ["números", "datas e horas", "valores", "x = ks", "z"],
    },
    {
        "id": "07_ditongos",
        "title": "7. Narrativa com ditongos",
        "style": "Calmo e emotivo, como quem lembra de algo querido.",
        "goal": "Ditongos orais e nasais (ai, ei, éi, oi, ói, ui, au, éu, ou, ãe, õe, ui~) e l final (som de u).",
        "text": (
            "Meu pai sempre dizia que o céu de outono tem uma cor diferente. Minha "
            "mãe ri até hoje e diz, com saudade, que ele põe poesia em tudo. Eu achava "
            "exagero, até a noite em que subi a serra com eles, ouvi os pássaros e vi "
            "o lago refletir o azul do céu. Senti muito frio, mas me fiz de herói. "
            "Anos depois, tive a ideia de guardar essa lembrança entre os meus papéis "
            "antigos, porque os melhores momentos da vida não pedem pressa, pedem atenção."
        ),
        "covers": ["ai ei éi oi ói ui", "au eu éu ou", "ãe õe ão ui~", "l final (azul)"],
    },
    {
        "id": "08_profissional",
        "title": "8. Tom profissional",
        "style": "Sério e objetivo, como um comunicado.",
        "goal": "Registro formal, palavras longas e proparoxítonas.",
        "text": (
            "Atenção: a reunião de planejamento estratégico foi transferida para "
            "quinta-feira, às quatorze horas. Peço que todos revisem o relatório "
            "técnico, confirmem a presença e tragam sugestões objetivas. Juntos, "
            "vamos construir soluções mais rápidas, econômicas e humanas, com "
            "responsabilidade e transparência."
        ),
        "covers": ["registro formal", "proparoxítonas", "palavras longas", "s em final de sílaba"],
    },
]

PHONEME_CHECKLIST = {
    "Vogais orais": "a, é, ê, i, ó, ô, u",
    "Vogais nasais": "ã (manhã), ẽ (bem), ĩ (limão/ninguém), õ (som), ũ (um, mundo)",
    "Ditongos orais": "ai (pai), ei (deixou, quinta-feira), éi (ideia, papéis), oi (noite), ói (herói), ui (muito), au (saudade), éu (céu), eu (meu), iu (viu), ou (outono)",
    "Ditongos nasais": "ão (pão), ãe (mãe), õe (põe), ũi (muito)",
    "Oclusivas": "p, b, t, d, k (casa, quadro), g (graça)",
    "Fricativas": "f, v, s (sol, ss, ç), z (zero, casa), ch/x (chá, caixa), j/g (joia, gente)",
    "Nasais": "m, n, nh (vizinha)",
    "Líquidas": "l, lh (filho), r brando (para), r forte (carro, rua), r final (parar)",
    "Palatalização": "ti → tchi (tímida), di → dji (diante, disse)",
    "Final de sílaba": "l → u (azul, mel), s final (três, estação, responsabilidade)",
    "Encontros": "pr, br, tr, dr, cr, gr, fr, vr, pl, bl, cl, gl, fl",
    "Outros": "x = ks (táxi), x = z (exagero)",
    "Entonação": "afirmação, pergunta, exclamação, narração emotiva, tom formal",
}
