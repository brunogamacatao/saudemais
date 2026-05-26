"""
Gera um splash.png simples para usar no PyInstaller --splash.

Execute apenas se não houver um arquivo de arte definitivo:
    python clinica_tuss/assets/splash_generator.py

Requer: Pillow  (pip install pillow)
O arquivo gerado é apenas um placeholder — substitua por arte final.
"""

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    raise SystemExit("Instale Pillow: pip install pillow")

from pathlib import Path

W, H  = 480, 280
OUT   = Path(__file__).parent / "splash.png"

BG     = (15,  17,  23)
ACCENT = (79, 142, 247)
TEXT   = (232, 234, 246)
DIM    = (136, 146, 176)


def main():
    img  = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Linha de destaque no topo
    draw.rectangle([(0, 0), (W, 4)], fill=ACCENT)

    # Símbolo ⚕ e título
    draw.text((W // 2, 100), "⚕  Clínica TUSS",  fill=ACCENT, anchor="mm")
    draw.text((W // 2, 140), "telemedicina · exames · declarações",
              fill=DIM, anchor="mm")
    draw.text((W // 2, 220), "Carregando...", fill=DIM, anchor="mm")

    # Linha de destaque no rodapé
    draw.rectangle([(0, H - 4), (W, H)], fill=ACCENT)

    img.save(OUT)
    print(f"Splash gerado: {OUT}")


if __name__ == "__main__":
    main()
