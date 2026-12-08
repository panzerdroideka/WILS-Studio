from pathlib import Path
from mutagen.id3 import APIC, ID3, ID3NoHeaderError
from mutagen.mp4 import MP4, MP4Cover


def _detect_image_format(image_path: Path) -> tuple[str, int]:
    ext = image_path.suffix.lower()
    if ext == ".png":
        return "image/png", MP4Cover.FORMAT_PNG
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg", MP4Cover.FORMAT_JPEG
    raise ValueError(f"Ikke støttet bildeformat for tagging: {image_path.suffix}")


def embed_cover_in_media(media_file: str | Path, image_file: str | Path) -> Path:
    media_path = Path(media_file)
    img_path = Path(image_file)

    if not media_path.exists():
        raise FileNotFoundError(f"Fant ikke mediefil: {media_path}")
    if not img_path.exists():
        raise FileNotFoundError(f"Fant ikke bildefil: {img_path}")

    mime, mp4_fmt = _detect_image_format(img_path)
    img_data = img_path.read_bytes()
    suffix = media_path.suffix.lower()

    if suffix == ".mp3":
        try:
            audio = ID3(str(media_path))
        except ID3NoHeaderError:
            audio = ID3()

        audio.delall("APIC")
        audio.add(
            APIC(
                encoding=3,
                mime=mime,
                type=3,
                desc="Cover",
                data=img_data,
            )
        )
        audio.save(str(media_path))
        return media_path

    if suffix == ".mp4":
        mp4 = MP4(str(media_path))
        mp4["covr"] = [MP4Cover(img_data, imageformat=mp4_fmt)]
        mp4.save()
        return media_path

    raise ValueError(f"Støtter foreløpig .mp3 og .mp4, ikke: {media_path.suffix}")
