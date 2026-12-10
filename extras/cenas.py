"""Cenas reais para a metade de cima do Estilo Metade: vídeo e foto de banco, foto de figura pública e artigo científico.

  python .ferramenta/extras/cenas.py video "woman driving car night" --saida .projetos/NOME/cenas
  python .ferramenta/extras/cenas.py foto "anxious woman window" --saida .projetos/NOME/cenas
  python .ferramenta/extras/cenas.py pessoa "Cristiano Ronaldo" --saida .projetos/NOME/cenas
  python .ferramenta/extras/cenas.py artigo "chronic stress bruxism" --saida .projetos/NOME/cenas
  python .ferramenta/extras/cenas.py preparar .projetos/NOME/cenas/candidatos/v2.mp4 .projetos/NOME/cenas/carro.mp4 --dura 4.2 [--de 1.5] [--credito "Foto: ..."]

video, foto  busca no Pixabay (chave grátis PIXABAY_API_KEY no .env da pasta do editor) ou, se houver a chave
             PEXELS_API_KEY, no Pexels (que pausou as chaves novas em 2026-09). Busque em inglês:
             acha muito mais. Baixa uns candidatos em candidatos/ e um quadro de cada (vN.jpg, fN.jpg) para escolher
             olhando. Cada um vai para o fontes.md, com o link e o autor.
pessoa       foto de uma figura pública no Wikimedia Commons, só com licença livre (domínio público, CC0, CC BY,
             CC BY-SA). Baixa candidatos e escreve no fontes.md o crédito que a licença pede.
artigo       procura no PubMed e mostra os artigos (título, revista, ano, autores, DOI). Grava artigos.json. O artigo
             entra no vídeo como cartão do estilo, desenhado em HTML, não como imagem.
preparar     deixa o escolhido no tamanho da metade de cima (1080 x 852, cortado para preencher, sem som, 30 quadros).
             Foto vira vídeo com um zoom lento. Com --credito, o crédito fica escrito pequeno no canto de baixo.

Só texto de busca sai do computador: nunca o vídeo nem a imagem da Rafaela.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

LARGURA, ALTURA = 1080, 852
AGENTE = "editor-de-video/1.0 (uso pessoal)"
LIVRES = ("public domain", "cc0", "cc by", "cc-by", "pd")


def pedir(url: str, cabecalhos: dict | None = None) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": AGENTE, **(cabecalhos or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def pedir_json(url: str, cabecalhos: dict | None = None) -> dict:
    return json.loads(pedir(url, cabecalhos))


def baixar(url: str, destino: Path, cabecalhos: dict | None = None) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(pedir(url, cabecalhos))


def rodar(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"Falhou: {' '.join(cmd[:3])}...\n{r.stderr[-1500:]}")


def ler_chave(nome: str) -> str:
    chave = os.environ.get(nome, "")
    env = Path.cwd() / ".env"
    if not chave and env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            if linha.strip().startswith(nome + "="):
                chave = linha.split("=", 1)[1].strip().strip('"').strip("'")
    return chave


def banco() -> tuple[str, str]:
    """O Pexels, se houver chave (ele pausou as chaves novas em 2026-09); senão o Pixabay."""
    if ler_chave("PEXELS_API_KEY"):
        return "pexels", ler_chave("PEXELS_API_KEY")
    if ler_chave("PIXABAY_API_KEY"):
        return "pixabay", ler_chave("PIXABAY_API_KEY")
    sys.exit("Falta a chave do Pixabay. Crie uma conta grátis em https://pixabay.com , entre em "
             "https://pixabay.com/api/docs/ e copie a chave que aparece em \"key\". Grave no .env da pasta do editor:  "
             "PIXABAY_API_KEY=...   (o .env não vai para o backup)")


def anotar(saida: Path, linha: str) -> None:
    f = saida / "fontes.md"
    novo = not f.exists()
    with f.open("a", encoding="utf-8") as h:
        if novo:
            h.write("# De onde vem cada cena\n\n")
        h.write(linha + "\n")


def quadro(entrada: Path, destino: Path, instante: float = 1.0) -> None:
    rodar(["ffmpeg", "-v", "error", "-y", "-ss", str(instante), "-i", str(entrada), "-frames:v", "1",
           "-vf", "scale=480:-2", str(destino)])


def video_pixabay(consulta: str, saida: Path, n: int, chave: str) -> None:
    url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
        {"key": chave, "q": consulta, "per_page": max(3, n * 3), "safesearch": "true"})
    hits = [h for h in pedir_json(url).get("hits", [])
            if h["videos"].get("medium", {}).get("width", 0) > h["videos"].get("medium", {}).get("height", 1)][:n]
    cand = saida / "candidatos"
    ja = len(list(cand.glob("v*.mp4"))) if cand.exists() else 0
    if not hits:
        print(f"Nada para \"{consulta}\". Tente outras palavras, em inglês e concretas (o objeto, o lugar, a ação).")
        return
    for k, h in enumerate(hits, start=ja + 1):
        f = h["videos"].get("large") if h["videos"].get("large", {}).get("url") else h["videos"]["medium"]
        destino = cand / f"v{k}.mp4"
        baixar(f["url"], destino)
        quadro(destino, cand / f"v{k}.jpg", min(1.0, h.get("duration", 2) / 2))
        anotar(saida, f"- v{k}.mp4: \"{consulta}\", {h['duration']} s, {f['width']}x{f['height']}, "
                      f"vídeo de {h['user']} no Pixabay ({h['pageURL']}), licença do Pixabay (uso livre)")
        print(f"v{k}.mp4  {h['duration']:>3} s  {f['width']}x{f['height']}  {h['pageURL']}")
    print(f"\nOlhe os quadros (vN.jpg) em {cand} antes de escolher. Nenhum bom: busque de novo com outras palavras.")


def foto_pixabay(consulta: str, saida: Path, n: int, chave: str) -> None:
    url = "https://pixabay.com/api/?" + urllib.parse.urlencode(
        {"key": chave, "q": consulta, "per_page": max(3, n), "image_type": "photo", "orientation": "horizontal",
         "safesearch": "true"})
    hits = pedir_json(url).get("hits", [])[:n]
    cand = saida / "candidatos"
    ja = len(list(cand.glob("f*.jpg"))) if cand.exists() else 0
    if not hits:
        print(f"Nada para \"{consulta}\". Tente outras palavras, em inglês.")
        return
    for k, h in enumerate(hits, start=ja + 1):
        baixar(h["largeImageURL"], cand / f"f{k}.jpg")
        anotar(saida, f"- f{k}.jpg: \"{consulta}\", foto de {h['user']} no Pixabay ({h['pageURL']}), "
                      f"licença do Pixabay (uso livre)")
        print(f"f{k}.jpg  {h['imageWidth']}x{h['imageHeight']}  {h['pageURL']}")
    print(f"\nOlhe as fotos em {cand} antes de escolher.")


def video(consulta: str, saida: Path, n: int) -> None:
    qual, chave = banco()
    if qual == "pixabay":
        return video_pixabay(consulta, saida, n, chave)
    url = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
        {"query": consulta, "per_page": n, "size": "medium", "orientation": "landscape"})
    dados = pedir_json(url, {"Authorization": chave})
    cand = saida / "candidatos"
    ja = len(list(cand.glob("v*.mp4"))) if cand.exists() else 0
    if not dados.get("videos"):
        print(f"Nada para \"{consulta}\". Tente outras palavras, em inglês e concretas (o objeto, o lugar, a ação).")
        return
    for k, v in enumerate(dados["videos"], start=ja + 1):
        # o arquivo mais leve que ainda tem pelo menos 720 px no lado menor
        arquivos = sorted((f for f in v["video_files"] if f.get("file_type") == "video/mp4" and f.get("width")),
                          key=lambda f: f["width"] * f["height"])
        bom = next((f for f in arquivos if min(f["width"], f["height"]) >= 720), arquivos[-1] if arquivos else None)
        if not bom:
            continue
        destino = cand / f"v{k}.mp4"
        baixar(bom["link"], destino)
        quadro(destino, cand / f"v{k}.jpg", min(1.0, v.get("duration", 2) / 2))
        anotar(saida, f"- v{k}.mp4: \"{consulta}\", {v['duration']} s, {bom['width']}x{bom['height']}, "
                      f"vídeo de {v['user']['name']} no Pexels ({v['url']}), licença do Pexels (uso livre)")
        print(f"v{k}.mp4  {v['duration']:>3} s  {bom['width']}x{bom['height']}  {v['url']}")
    print(f"\nOlhe os quadros (vN.jpg) em {cand} antes de escolher. Nenhum bom: busque de novo com outras palavras.")


def foto(consulta: str, saida: Path, n: int) -> None:
    qual, chave = banco()
    if qual == "pixabay":
        return foto_pixabay(consulta, saida, n, chave)
    url = "https://api.pexels.com/v1/search?" + urllib.parse.urlencode({"query": consulta, "per_page": n, "orientation": "landscape"})
    dados = pedir_json(url, {"Authorization": chave})
    cand = saida / "candidatos"
    ja = len(list(cand.glob("f*.jpg"))) if cand.exists() else 0
    if not dados.get("photos"):
        print(f"Nada para \"{consulta}\". Tente outras palavras, em inglês.")
        return
    for k, p in enumerate(dados["photos"], start=ja + 1):
        destino = cand / f"f{k}.jpg"
        baixar(p["src"]["large2x"], destino)
        anotar(saida, f"- f{k}.jpg: \"{consulta}\", foto de {p['photographer']} no Pexels ({p['url']}), "
                      f"licença do Pexels (uso livre)")
        print(f"f{k}.jpg  {p['width']}x{p['height']}  {p['url']}")
    print(f"\nOlhe as fotos em {cand} antes de escolher.")


def limpar(texto: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", texto or "")).strip()


def pessoa(nome: str, saida: Path, n: int) -> None:
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrsearch": f"{nome} filetype:bitmap",
        "gsrnamespace": 6, "gsrlimit": 25, "prop": "imageinfo", "iiprop": "url|extmetadata|mime|size",
        "iiurlwidth": 1600})
    paginas = sorted(pedir_json(url).get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    cand = saida / "candidatos"
    ja = len(list(cand.glob("p*.jpg"))) if cand.exists() else 0
    k = ja
    for p in paginas:
        info = (p.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        licenca = limpar(meta.get("LicenseShortName", {}).get("value", ""))
        if info.get("mime") not in ("image/jpeg", "image/png") or not licenca.lower().startswith(LIVRES):
            continue
        if info.get("width", 0) < 600:
            continue
        k += 1
        autor = limpar(meta.get("Artist", {}).get("value", "")) or "autor desconhecido"
        autor = re.sub(r"\s+", " ", autor)[:80]
        destino = cand / f"p{k}.jpg"
        baixar(info.get("thumburl") or info["url"], destino)
        credito = f"Foto: {autor} / {licenca}" if not licenca.lower().startswith(("public domain", "cc0", "pd")) else ""
        anotar(saida, f"- p{k}.jpg: \"{nome}\", {p['title']} ({info.get('descriptionurl', '')}), {licenca}"
                      + (f". Crédito obrigatório: \"{credito}\"" if credito else ". Sem crédito obrigatório"))
        print(f"p{k}.jpg  {licenca:<14} {p['title']}" + (f"\n        crédito: {credito}" if credito else ""))
        if k - ja >= n:
            break
    if k == ja:
        print(f"Nenhuma foto com licença livre de \"{nome}\". Use uma ilustração no lugar, ou a Laís manda a imagem.")
    else:
        print(f"\nOlhe as fotos em {cand}: confira que é a pessoa certa. Use o --credito do fontes.md no preparar.")


def artigo(consulta: str, saida: Path, n: int) -> None:
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    ids = pedir_json(base + "esearch.fcgi?" + urllib.parse.urlencode(
        {"db": "pubmed", "term": consulta, "retmax": n, "retmode": "json", "sort": "relevance"}))["esearchresult"]["idlist"]
    if not ids:
        print(f"Nada no PubMed para \"{consulta}\". Tente outras palavras, em inglês.")
        return
    res = pedir_json(base + "esummary.fcgi?" + urllib.parse.urlencode(
        {"db": "pubmed", "id": ",".join(ids), "retmode": "json"}))["result"]
    lista = []
    for i in ids:
        r = res[i]
        doi = next((a["value"] for a in r.get("articleids", []) if a.get("idtype") == "doi"), "")
        autores = [a["name"] for a in r.get("authors", [])]
        item = {"titulo": r.get("title", "").rstrip("."), "revista": r.get("fulljournalname", ""),
                "ano": r.get("pubdate", "")[:4], "autores": autores[:3] + (["et al."] if len(autores) > 3 else []),
                "doi": doi, "link": f"https://pubmed.ncbi.nlm.nih.gov/{i}/"}
        lista.append(item)
        print(f"- {item['titulo']}\n  {item['revista']}, {item['ano']} · {', '.join(item['autores'])} · {item['link']}")
    saida.mkdir(parents=True, exist_ok=True)
    (saida / "artigos.json").write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nEscolha o artigo que diz o que ela disse. Na dúvida, nenhum: não ponha estudo que ela não citou.")


def preparar(entrada: Path, saida: Path, dura: float, de: float, credito: str) -> None:
    eh_foto = entrada.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
    corte = f"scale={LARGURA}:{ALTURA}:force_original_aspect_ratio=increase,crop={LARGURA}:{ALTURA}"
    if eh_foto:
        # zoom lento de 100% a 108%, no centro, para a foto não ficar parada
        quadros = max(1, round(dura * 30))
        filtro = (f"scale={LARGURA * 2}:{ALTURA * 2}:force_original_aspect_ratio=increase,crop={LARGURA * 2}:{ALTURA * 2},"
                  f"zoompan=z='1+0.08*on/{quadros}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={quadros}:s={LARGURA}x{ALTURA}:fps=30")
        entrada_cmd = ["-loop", "1", "-i", str(entrada)]
    else:
        filtro = f"{corte},fps=30"
        entrada_cmd = ["-ss", str(de), "-i", str(entrada)]
    if credito:
        texto = saida.with_suffix(".credito.txt")
        texto.write_text(credito, encoding="utf-8")
        caminho = texto.as_posix().replace(":", "\\:")
        letra = next((f for f in (Path("C:/Windows/Fonts/arial.ttf"), Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
                                  Path("/Library/Fonts/Arial.ttf")) if f.exists()), None)
        letra_opt = f":fontfile='{letra.as_posix().replace(':', chr(92) + ':')}'" if letra else ""
        filtro += (f",drawtext=textfile='{caminho}'{letra_opt}:fontsize=22:fontcolor=white@0.85"
                   f":box=1:boxcolor=black@0.35:boxborderw=6:x=w-tw-16:y=h-th-14")
    rodar(["ffmpeg", "-v", "error", "-y", *entrada_cmd, "-t", f"{dura:.3f}", "-vf", f"{filtro},format=yuv420p,setsar=1",
           "-an", "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-r", "30", str(saida)])
    if credito:
        texto.unlink(missing_ok=True)
    print(f"{saida}: {dura:.1f} s, {LARGURA}x{ALTURA}, pronto para a camada \"tela\" na metade de cima.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Cenas reais para o Estilo Metade")
    sub = ap.add_subparsers(dest="acao", required=True)
    for nome in ("video", "foto", "pessoa", "artigo"):
        s = sub.add_parser(nome)
        s.add_argument("consulta")
        s.add_argument("--saida", required=True)
        s.add_argument("--n", type=int, default=4 if nome != "artigo" else 5)
    p = sub.add_parser("preparar")
    p.add_argument("entrada")
    p.add_argument("saida")
    p.add_argument("--dura", type=float, required=True, help="quanto tempo a cena fica, em segundos")
    p.add_argument("--de", type=float, default=0.0, help="de onde o vídeo começa, em segundos")
    p.add_argument("--credito", default="", help="crédito que a licença pede (o do fontes.md)")
    a = ap.parse_args()
    if a.acao == "preparar":
        preparar(Path(a.entrada), Path(a.saida), a.dura, a.de, a.credito)
        return
    saida = Path(a.saida)
    {"video": video, "foto": foto, "pessoa": pessoa, "artigo": artigo}[a.acao](a.consulta, saida, a.n)


if __name__ == "__main__":
    main()
