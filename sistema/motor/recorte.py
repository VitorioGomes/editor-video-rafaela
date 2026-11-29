"""Recorte da pessoa (para o texto ficar atrás dela) e a conferência do que está na parede.

O recorte usa o modelo local do HyperFrames (u2net_human_seg). Com placa NVIDIA e as bibliotecas (torchvision, onnx,
onnx2torch), roda na placa pelo PyTorch, com as mesmas contas: uns 2 minutos para 1 minuto de vídeo (2026-11-29). Sem
isso, vai pelo HyperFrames: no Windows, só no processador, uns 15 a 20 minutos para 80 segundos; no Mac com chip Apple,
pode usar o CoreML.
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

from .comum import duracao, hyperframes

ESCALA = 4  # o recorte é lido a 1/4 do tamanho (270 x 480)
FPS = 5


MODELO_URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx"
MODELO = Path.home() / ".cache" / "hyperframes" / "background-removal" / "models" / "u2net_human_seg.onnx"
LADO = 320
MEDIA, DESVIO = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


def _recortar_na_placa(video: Path, saida: Path) -> bool:
    """O mesmo recorte do HyperFrames (modelo u2net_human_seg, as mesmas contas antes e depois), rodando na placa NVIDIA
    pelo PyTorch, que o produto já usa. No Windows o HyperFrames só tem o processador: 380 ms por quadro, uns 8 min para
    40 s. Na placa, o modelo leva uns 15 ms por quadro, e quem passa a mandar é a gravação do vídeo transparente (2026-11-29).
    Devolve False quando não dá (sem placa NVIDIA ou sem as bibliotecas onnx e onnx2torch), e aí vale o HyperFrames."""
    try:
        import numpy as np
        import onnx
        import torch
        import torch.nn.functional as F
        from onnx2torch import convert
    except ImportError:
        return False
    if not torch.cuda.is_available():
        return False
    import json
    import urllib.request
    import warnings
    if not MODELO.exists():
        MODELO.parent.mkdir(parents=True, exist_ok=True)
        print("Baixando o modelo do recorte (168 MB, uma vez só)...", flush=True)
        urllib.request.urlretrieve(MODELO_URL, MODELO.with_suffix(".parcial"))
        MODELO.with_suffix(".parcial").replace(MODELO)
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                      "stream=width,height,r_frame_rate:stream_side_data=rotation", "-of", "json", str(video)],
                                     capture_output=True, text=True, check=True).stdout)["streams"][0]
    w, h = info["width"], info["height"]
    giro = next((s.get("rotation") for s in info.get("side_data_list", []) if "rotation" in s), 0)
    if round(abs(giro)) % 180 == 90:
        w, h = h, w
    n_, d_ = (int(v) for v in info["r_frame_rate"].split("/"))
    fps = n_ / d_ if d_ else 30
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rede = convert(onnx.load(str(MODELO))).eval().cuda()
    media = torch.tensor(MEDIA, device="cuda").view(1, 3, 1, 1)
    desvio = torch.tensor(DESVIO, device="cuda").view(1, 3, 1, 1)
    leitor = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(video), "-f", "rawvideo", "-pix_fmt", "rgb24", "-an", "-"],
                              stdout=subprocess.PIPE)
    temp = saida.with_name(".parcial-" + saida.name)
    # a gravação igual à do HyperFrames: VP9 com transparência, qualidade "balanced"
    gravador = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}",
                                 "-r", f"{fps:.6g}", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=neighbor",
                                 "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "18", "-deadline", "good", "-row-mt", "1",
                                 "-cpu-used", "4", "-auto-alt-ref", "0", "-pix_fmt", "yuva420p", "-colorspace", "bt709",
                                 "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                                 "-metadata:s:v:0", "alpha_mode=1", "-an", "-f", "webm", str(temp)], stdin=subprocess.PIPE)
    tam, lote = w * h * 3, 8
    try:
        with torch.inference_mode():
            fim = False
            while not fim:
                quadros = []
                while len(quadros) < lote:
                    b = leitor.stdout.read(tam)
                    if len(b) < tam:
                        fim = True
                        break
                    quadros.append(np.frombuffer(b, np.uint8))
                if not quadros:
                    break
                rgb = torch.from_numpy(np.stack(quadros)).cuda().view(-1, h, w, 3).permute(0, 3, 1, 2)
                # entrada: 320 x 320, dividida pelo maior valor do quadro e normalizada (como o HyperFrames)
                x = F.interpolate(rgb.float(), size=(LADO, LADO), mode="bicubic", antialias=True).round().clamp(0, 255)
                x = x / x.amax(dim=(1, 2, 3), keepdim=True).clamp(min=1)
                saida_rede = rede((x - media) / desvio)
                m = (saida_rede[0] if isinstance(saida_rede, (list, tuple)) else saida_rede)[:, :1]
                lo, hi = m.amin(dim=(2, 3), keepdim=True), m.amax(dim=(2, 3), keepdim=True)
                m = ((m - lo) / (hi - lo).clamp(min=1e-12) * 255).round()
                m = F.interpolate(m, size=(h, w), mode="bicubic").round().clamp(0, 255).to(torch.uint8)
                rgba = torch.cat([rgb, m], 1).permute(0, 2, 3, 1).contiguous().cpu().numpy()
                gravador.stdin.write(rgba.tobytes())
        gravador.stdin.close()
        if gravador.wait() or leitor.wait():
            raise RuntimeError("o ffmpeg falhou no recorte")
        temp.replace(saida)
    finally:
        leitor.kill()
        gravador.kill()
        temp.unlink(missing_ok=True)
    return True


def recortar(video: Path, saida: Path) -> None:
    import os
    import threading
    from .comum import HYPERFRAMES, npx
    dura = duracao(video)
    comeco = time.time()
    if _recortar_na_placa(video, saida):
        print(f"Recorte em {saida} ({(time.time() - comeco) / 60:.1f} min, na placa de vídeo)")
        return
    print(f"Recortando {dura:.0f} s de vídeo: uns {max(2, round(dura * 13 / 60))} minutos. Não feche o terminal.", flush=True)
    comeco = time.time()
    feito = threading.Event()

    def andando():
        while not feito.wait(60):
            print(f"  ... recortando há {(time.time() - comeco) / 60:.0f} min", flush=True)

    threading.Thread(target=andando, daemon=True).start()
    r = subprocess.run([npx(), "-y", HYPERFRAMES, "remove-background", str(video), "-o", str(saida), "--device", "auto",
                        "--quality", "balanced"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "HYPERFRAMES_SKIP_SKILLS": "1"})
    feito.set()
    if r.returncode:
        raise SystemExit(f"O recorte falhou:\n{(r.stderr or r.stdout)[-1500:]}")
    print(f"Recorte em {saida} ({(time.time() - comeco) / 60:.1f} min)")


def _caixas(projeto: Path) -> list[dict]:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise SystemExit("A conferência da parede usa o Playwright (opcional): pip install playwright && playwright install chromium\n"
                         "Sem ele, confira olhando os quadros: npx hyperframes@0.9.9 snapshot --at ...")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto((projeto / "index.html").resolve().as_uri())
        pg.wait_for_timeout(1500)
        pg.evaluate("document.fonts.ready")
        pg.add_style_tag(content=".clip{display:block!important;visibility:visible!important}"
                         "#palco{transform:none!important}"
                         "#palco .clip *{opacity:1!important;transform:none!important}")
        pg.wait_for_timeout(300)
        # Mede os textos da parede: as linhas do motor e o que a animação marcar com data-confere.
        r = pg.evaluate("""() => {
          const out = [];
          document.querySelectorAll('#palco .clip').forEach(c => {
            if (c.tagName === 'VIDEO') return;
            c.querySelectorAll('.mao,.serifa,.destaque,.negrito,.italico,[data-confere]').forEach(e => {
              const t = e.textContent.trim();
              const q = e.getBoundingClientRect();
              if (!t || q.width < 2) return;
              out.push({clip: c.id, texto: t, de: +c.dataset.start, dura: +c.dataset.duration,
                        x: q.left, y: q.top, w: q.width, h: q.height});
            });
          });
          return out;
        }""")
        b.close()
    return r


def _alfa(recorte: Path):
    import numpy as np
    w, h = 1080 // ESCALA, 1920 // ESCALA
    cmd = ["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", str(recorte),
           "-vf", f"fps={FPS},alphaextract,scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    dados = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(dados, np.uint8).reshape(-1, h, w) > 127


def conferir_parede(projeto: Path, recorte: Path, limite: float = 0.12) -> None:
    """Quanto de cada texto da parede a pessoa cobre, quadro a quadro. Texto escondido não se lê no vídeo mudo:
    ele vai para a frente (no peito, no lugar da legenda) ou sobe para a faixa livre acima da cabeça."""
    cx, m = _caixas(projeto), _alfa(recorte)
    print(f"{len(cx)} textos na parede, {len(m)} quadros do recorte\n")
    ruins = 0
    for c in cx:
        q0, q1 = int(c["de"] * FPS), int((c["de"] + c["dura"]) * FPS)
        x0, y0 = max(0, int(c["x"] / ESCALA)), max(0, int(c["y"] / ESCALA))
        x1, y1 = int((c["x"] + c["w"]) / ESCALA), int((c["y"] + c["h"]) / ESCALA)
        trecho = m[q0:max(q1, q0 + 1), y0:y1, x0:x1]
        if trecho.size == 0:
            continue
        cobre = trecho.reshape(len(trecho), -1).mean(axis=1)
        media, pior = float(cobre.mean()), float(cobre.max())
        aviso = "  <<< ESCONDIDO" if media > limite else ""
        ruins += bool(aviso)
        print(f'{c["de"]:6.2f}s  {c["clip"]:>5}  {media:4.0%} média  {pior:4.0%} pior  '
              f'y {c["y"]:4.0f}-{c["y"] + c["h"]:4.0f}  {c["texto"][:30]}{aviso}')
    print(f"\n{ruins} escondidos")


def parede_livre(recorte: Path, de: float, ate: float) -> None:
    """Mapa da parede livre num trecho: % do pior quadro coberto pela pessoa, em quadrados de 120 px."""
    m = _alfa(recorte)
    t = m[int(de * FPS):int(ate * FPS) + 1]
    lado = 120 // ESCALA
    print(f"{de:.2f}s a {ate:.2f}s, pior quadro (. livre, % coberto)")
    print("      " + "".join(f"{x * 120:>5}" for x in range(9)))
    for y in range(1920 // 120):
        linha = []
        for x in range(9):
            bloco = t[:, y * lado:(y + 1) * lado, x * lado:(x + 1) * lado]
            v = bloco.reshape(len(bloco), -1).mean(axis=1).max()
            linha.append("    ." if v < .05 else f"{v:5.0%}")
        print(f"{y * 120:5} " + "".join(linha))
