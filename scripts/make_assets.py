"""Generate the Part A product art with Nano Banana 3. Run from the repo root: python scripts/make_assets.py [name ...].
Each image costs about $0.03 at 1K (see config/models.json). Existing files are kept; delete one to regenerate it."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import llm_images  # noqa: E402

OUT = ROOT / "site" / "public" / "images"
STYLE = ("Professional product photograph, soft studio lighting, crisp edges, no people, no extra objects, no text other than what is requested. "
         "A single 200 ml glass bottle of cold brew coffee with a matte black cap, centred, upright, full bottle visible. ")
ASSETS = {
    "classic-bottle": STYLE + "Dark amber coffee visible through the glass. A bold orange wrap-around label with the words DAILY BREW and below it CLASSIC in clean, heavy sans-serif capitals.",
    "hazelnut-bottle": STYLE + "Warm caramel-brown coffee visible through the glass. A cream and burnt-orange label with the words DAILY BREW and below it HAZELNUT in clean, heavy sans-serif capitals.",
}


SOURCE = ROOT / "site" / "design-source"  # editable layered originals; not served by the site
POSTER = ("A bold square-ish social poster for Daily Brew Classic Cold Brew. Deep brown background, a large orange circle behind a glass cold brew bottle "
          "with an orange label, big heavy sans-serif headline text 'COLD. SMOOTH. READY.', a small line 'Daily Brew Classic Cold Brew, 200 ml x 6 pack', "
          "and a rounded badge reading 'Flat 15% off with code BREW15'. Keep every piece of text as separate editable text.")


def make_layered() -> None:
    SOURCE.mkdir(parents=True, exist_ok=True)
    if any(SOURCE.glob("classic-poster.*")):
        print("kept layered poster")
        return
    found = llm_images.generate_layered_svg(POSTER)
    for mime, data in found.items():
        ext = "svg" if "svg" in mime else "png"
        (SOURCE / f"classic-poster.{ext}").write_bytes(data)
        print("wrote", f"classic-poster.{ext}", len(data), "bytes", mime)
    if not found:
        print("no image returned")


def main() -> None:
    if sys.argv[1:] == ["layered"]:
        make_layered()
        return
    names = sys.argv[1:] or list(ASSETS)
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        target = OUT / f"{name}.png"
        if target.exists():
            print("kept", target.name)
            continue
        target.write_bytes(llm_images.generate_image(ASSETS[name], aspect_ratio="3:4", image_size="1K", transparent=True))
        print("wrote", target.name, target.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
