# Estilo Metade

Um painel ocupa a metade de cima da tela e a Rafaela fica embaixo. No painel, as animações mostram o que ela fala: o processo, as etapas, a ideia em cartões. Bom para explicar um método ou como algo funciona.

**Sem recorte** (Vitório, 2026-11-26): o painel acaba acima da cabeça dela, e a cabeça não passa por cima da borda. O recorte do fundo vazou no teste e é pesado demais para o notebook dela. As imagens abaixo são da versão do produto, com a cabeça por cima: aqui vale só o painel e os cartões.

![Título no painel](imagens/metade-1.jpg) ![Terminal no painel](imagens/metade-2.jpg) ![Conversa e resultado](imagens/metade-3.jpg) ![Fechamento](imagens/metade-4.jpg)

## Gravação

- Câmara parada, vídeo em pé, ela no centro, com a cabeça e os ombros a caber nos 1060 px de baixo.
- **Vídeo gravado:** o vídeo desce (camada `zoom` com `"y"`) até o alto da cabeça ficar uns 80 px abaixo do painel (860 px). Ainda não testado num vídeo gravado: confira os quadros com cuidado no primeiro.
- **Corte de live:** o bruto sai pronto com `live.py trecho ... --metade` (ver abaixo).

## Na tela

- **Um painel só para o vídeo inteiro**, claro e de prancheta de pontos, com um fio colorido na borda de baixo, no estado `meio` (860 px). Ele não some entre as cenas; quando muda, cresce ou encolhe numa transição de 0,4 s. Nada de corte seco entre as montagens.
- **Cartões** brancos com contorno escuro grosso e sombra dura deslocada; destaque na cor `metade` atrás da palavra, como marca-texto (veja `mm-base.css` nos exemplos).
- **O conteúdo fica centrado no painel**, entre 220 e 820 px.
- **Nos trechos em que ela brinca com a câmara, fica só ela**: o painel sobe e some (estado `fora`), e o vídeo tem de ter sido gravado com ela inteira no quadro para isso.
- **Legenda** sem serifa grossa, palavra por palavra, no peito dela (`leg-forte`, por volta de y 1680).
- **Nada parado:** depois de entrar, algo continua se mexendo (a prancheta andando, um cartão que respira devagar, um contador). Cada cena sai em fade curto (`"sai": .18`).
- **No pedido final:** "comenta X" mostra a caixa de comentário com a palavra sendo digitada.

## Cenas reais

**Pedido da Rafaela (2026-12-09):** quando a fala remete a algo de fora (uma história, uma situação do dia a dia, outra pessoa, um estudo), a metade de cima mostra **a coisa real**, não um cartão desenhado. "Se eu falar de uma pessoa, quero imagens dela." O resto do vídeo continua com os cartões do estilo.

| A fala | O que vai em cima | De onde vem |
|---|---|---|
| Um estudo, uma pesquisa ("estudos mostram que...") | Um cartão do estilo com o título do artigo (traduzido para português de Portugal, com o original pequeno embaixo), a revista e o ano | `cenas.py artigo`, no PubMed |
| Uma figura pública (atleta, artista, alguém conhecido) | Foto dela, com o crédito pequeno no canto | `cenas.py pessoa`, no Wikimedia Commons, só licença livre |
| Uma cena ou situação (no carro, no trabalho, a noite sem dormir) | Vídeo real da cena; sem vídeo bom, foto | `cenas.py video` e `cenas.py foto`, no Pixabay |
| Uma pessoa comum (uma paciente, a mãe, uma amiga) | **Nunca foto de alguém real.** Uma cena genérica que represente a situação, sem rosto reconhecível que pareça ser a pessoa, ou um cartão desenhado | Pixabay, ou cartão |

**Como buscar:**

```
python .ferramenta/extras/cenas.py video "woman driving at night" --saida .projetos/NOME/cenas
python .ferramenta/extras/cenas.py foto "woman lying awake in bed" --saida .projetos/NOME/cenas
python .ferramenta/extras/cenas.py pessoa "Cristiano Ronaldo" --saida .projetos/NOME/cenas
python .ferramenta/extras/cenas.py artigo "bruxism emotional stress" --saida .projetos/NOME/cenas
```

- **Busque em inglês, com o concreto:** o lugar, o objeto, a ação ("woman crying in car", não "tristeza"). Os candidatos saem em `cenas/candidatos/`, com um quadro de cada.
- **Olhe cada candidato antes de escolher.** A cena tem de bater com a fala; o banco devolve muita coisa genérica. Nenhum serve: busque de novo, com outras palavras, até duas vezes. Ainda nada: use um cartão do estilo e diga na entrega qual cena ficou sem imagem, para a Laís mandar uma, se quiser.
- **Pessoa:** confira que é a pessoa certa (vem estátua, cartaz, outra pessoa com o mesmo nome). Sem foto livre, cartão com o nome. **Foto do Google, de notícia ou do Instagram, não**: tem dono.
- **Artigo:** só o estudo que diz o que ela disse. Ela não citou estudo, não ponha estudo.
- Tudo o que entra fica no `cenas/fontes.md`, com o link e a licença.

**Como montar:**

1. Prepare cada escolhida no tamanho da metade de cima, com a duração da cena:

   ```
   python .ferramenta/extras/cenas.py preparar .projetos/NOME/cenas/candidatos/v2.mp4 .projetos/NOME/cenas/carro.mp4 --dura 4.2 --de 1.5
   python .ferramenta/extras/cenas.py preparar .projetos/NOME/cenas/candidatos/p1.jpg .projetos/NOME/cenas/ronaldo.mp4 --dura 3.5 --credito "Foto: Ludovic Péron / CC BY-SA 3.0"
   ```

   Sai um vídeo de 1080 x 852, sem som (a foto ganha um zoom lento). **O crédito que o `fontes.md` pede vai sempre** no `--credito`.
2. No `roteiro.json`, uma camada `tela` por cena, por cima do painel, com `"som": "whoosh-fast-soft"` e `"ganho"` baixo (o tom dela é calmo):

   ```json
   { "tipo": "tela", "src": "cenas/carro.mp4", "de": "@carro", "ate": "@chegou", "x": 0, "y": 0, "largura": 1080 }
   ```

   A cena entra na palavra que a nomeia e fica enquanto ela fala dela (de 2 a 6 s). O painel continua por baixo, e o fio colorido da borda aparece embaixo da cena.
3. O artigo é um cartão do estilo (`mm-base.css`), com a etiqueta "ESTUDO", o título grande, a revista e o ano, como as outras cenas.
4. Nos quadros, confira que a cena bate com a fala e que o crédito se lê.

**A Laís confere.** Se uma cena ficar ruim, ela pede para trocar ("troca a cena do carro por outra") ou manda o vídeo ou a foto que quer, que entra no lugar (copie para `cenas/` e prepare igual).

**Chave do Pixabay:** grátis e na hora. Crie a conta em https://pixabay.com , entre em https://pixabay.com/api/docs/ e copie o código que aparece em `key`. Vai no `.env` da pasta do editor, numa linha: `PIXABAY_API_KEY=...`. Quem já tem uma chave do Pexels pode pôr `PEXELS_API_KEY=...`, que ele usa no lugar (o Pexels pausou as chaves novas em 2026-09). Sem chave, o `video` e o `foto` avisam; o `pessoa` e o `artigo` funcionam sem chave.

## Som

Clique nos cartões, whoosh em cada troca de cena, um pop no destaque. Os efeitos abaixo do padrão: o tom dela é calmo (`"efeitos": {"ganho": -10}`).

## Como montar

1. Corte normal (num corte de live, o bruto feito com `--metade`). Sem `recortar`.
2. Uma animação de painel para o vídeo inteiro (`mm-palco.html`, posta primeiro) e uma animação por cena. A base dos cartões é o `mm-base.css`, incluída dentro do `<style>` de cada cena, com a cena envolvida num `<div class="mm mm-meio">`. Veja `mm-titulo.html`.
3. No `roteiro.json`: **sem `"recorte"` e sem `"cabeca_por_cima"`**. O painel e as cenas com `"atras": true`, `"som": false` e `"legenda_fica": true`. Num vídeo gravado, a camada `zoom` que desce o vídeo.
4. `montar`, olhar os quadros, `renderizar`, `escutar`, `finalizar`.

## Num corte de live

**Sem recorte** (Vitório, 2026-11-26): ela fica na metade de baixo e a animação no painel em cima. O recorte com a cabeça por cima do painel vazou na live (imagem ampliada, cabelo claro em parede clara, luminária encostada no cabelo) e é o passo pesado (3,4 min para 16 s no PC do Vitório, muito mais no notebook da Rafaela): não se usa. Testado no corte "Bruxismo, a raiva que ficou calada" (16 s): "ficou bom".

- **O bruto sai com `--metade`:** `live.py trecho .projetos/lives/NOME DE ATE --saida brutos/NOME-metade.mp4 --metade`. Ela vem de uma janela quase quadrada da live, sem ampliar, nos 1060 px de baixo; os 860 px de cima são parede desfocada, que o painel cobre. Daí em diante é igual: tentativas, `cortar`, `montar` com esse `corte/base.mp4`. Sem `abrir-topo`.
- **Roteiro sem `"recorte"` e sem `"cabeca_por_cima"`.** O painel fica no estado `meio` o vídeo todo (860 px, acaba acima da cabeça dela).
- **Cartões centrados no painel:** a área livre vai de 220 a 820 px. Os do teste foram pensados para a cabeça por cima e ficaram altos, com uma faixa vazia embaixo.
- **Cor do destaque:** o azul claro da marca (`:root { --c-metade: #9FD3E6; }` no `css`), no lugar do verde-limão.
- **Cenas do assunto dela:** o cartão "Bruxismo" com duas etiquetas numeradas; "está ligado à **raiva**" e um balão de fala com três pontinhos que a fita vermelha "CALADA" cala em "não disse"; "Passado → Agora" e a etiqueta "✓ trabalha-se em consulta".
- **Legenda** `leg-forte` em y 1680, no peito dela; **efeitos** em `"ganho": -10` (o tom dela é calmo).

**Anúncio:** animação nova a cada criativo. O Facebook trata criativo parecido como igual.
