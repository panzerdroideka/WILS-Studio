from pathlib import Path
from PIL import Image

from profiles import PROFILES


def get_available_profiles() -> list[str]:
    """Returnerer liste over alle klargjorte profilnavn fra profiles.py."""
    return list(PROFILES.keys())


def build_output_path(
    input_file: str | Path,
    profile_name: str,
    width: int,
    height: int,
    output_dir: str | Path | None = None,
) -> Path:
    src = Path(input_file)
    slug = (
        profile_name.upper()
        .replace("×", "x")
        .replace(":", "")
        .replace("/", "_")
        .replace(" ", "_")
    )
    target_dir = Path(output_dir) if output_dir else src.parent
    target_dir.mkdir(parents=True, exist_ok=True)
    return target_dir / f"{src.stem}_{slug}_{width}x{height}.png"


def export_profile(
    input_file: str | Path,
    profile_name: str,
    output_dir: str | Path | None = None,
) -> Path:
    if profile_name not in PROFILES:
        raise ValueError(f"Ukjent profil i PROFILES: {profile_name}")

    profile = PROFILES[profile_name]
    target_width = int(profile["width"])
    target_height = int(profile["height"])
    target_ratio = float(profile.get("ratio", target_width / target_height))

    with Image.open(input_file) as image:
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGBA" if "A" in image.mode else "RGB")

        width, height = image.size
        source_ratio = width / height

        if abs(source_ratio - target_ratio) < 1e-6:
            left, top, right, bottom = 0, 0, width, height
        elif source_ratio > target_ratio:
            new_width = round(height * target_ratio)
            left = (width - new_width) // 2
            top = 0
            right = left + new_width
            bottom = height
        else:
            new_height = round(width / target_ratio)
            left = 0
            top = (height - new_height) // 2
            right = width
            bottom = top + new_height

        cropped = image.crop((left, top, right, bottom))
        resized = cropped.resize(
            (target_width, target_height),
            Image.Resampling.LANCZOS,
        )

        output_path = build_output_path(
            input_file=input_file,
            profile_name=profile_name,
            width=target_width,
            height=target_height,
            output_dir=output_dir,
        )
        resized.save(output_path, format="PNG")
        return output_path


def export_all_profiles(
    input_file: str | Path,
    output_dir: str | Path | None = None,
) -> dict[str, Path]:
    """Eksporterer kildebildet til samtlige profiler i PROFILES."""
    exported: dict[str, Path] = {}
    for profile_name in PROFILES:
        exported[profile_name] = export_profile(
            input_file=input_file,
            profile_name=profile_name,
            output_dir=output_dir,
        )
    return exported
