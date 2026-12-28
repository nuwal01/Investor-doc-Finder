"""Move locally supplied settings out of examples without displaying values."""
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
SERVER_KEYS = (
    "EXA_API_KEY", "GROQ_API_KEY", "GROQ_MODEL", "SUPABASE_URL",
    "SUPABASE_PUBLISHABLE_KEY", "SUPABASE_SECRET_KEY",
)


def configure() -> None:
    example = ROOT / ".env.example"
    target = ROOT / ".env"
    supplied = dotenv_values(example)
    existing = dotenv_values(target) if target.exists() else {}
    additions = []
    for key in SERVER_KEYS:
        if not existing.get(key) and supplied.get(key):
            additions.append(f"{key}={supplied[key]}")
    text = target.read_text(encoding="utf-8") if target.exists() else ""
    lines = [line for line in text.splitlines() if not line.startswith("ENABLE_EMBEDDINGS=")]
    target.write_text("\n".join([*lines, *additions, "ENABLE_EMBEDDINGS=true", ""]), encoding="utf-8")
    template = example.read_text(encoding="utf-8")
    private = {"EXA_API_KEY", "GROQ_API_KEY", "SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "SUPABASE_SECRET_KEY"}
    example.write_text("\n".join(
        f"{line.split('=', 1)[0]}=" if line.split("=", 1)[0] in private else line
        for line in template.splitlines()
    ) + "\n", encoding="utf-8")
    settings = dotenv_values(target)
    web_target = ROOT / "web" / ".env"
    web_text = web_target.read_text(encoding="utf-8") if web_target.exists() else ""
    web_keys = {"VITE_SUPABASE_URL": "SUPABASE_URL", "VITE_SUPABASE_PUBLISHABLE_KEY": "SUPABASE_PUBLISHABLE_KEY"}
    web_lines = [line for line in web_text.splitlines() if line.split("=", 1)[0] not in web_keys]
    for dest, source in web_keys.items():
        web_lines.append(f"{dest}={settings.get(source) or ''}")
    if not any(line.startswith("VITE_API_URL=") for line in web_lines):
        web_lines.append("VITE_API_URL=")
    web_target.write_text("\n".join(web_lines) + "\n", encoding="utf-8")
    print({key: bool(settings.get(key)) for key in SERVER_KEYS})
    print({"embeddings_enabled": True, "browser_public_config_written": True})
    print({key: bool(settings.get(key)) for key in (
        "IDF_TEST_USER_A_EMAIL", "IDF_TEST_USER_A_PASSWORD",
        "IDF_TEST_USER_B_EMAIL", "IDF_TEST_USER_B_PASSWORD",
    )})


if __name__ == "__main__":
    configure()
