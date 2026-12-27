"""Install pinned Windows x64 runtime files and a standalone example draft."""
import hashlib
import shutil
import time
import zipfile
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "runtime"
VOICE = "https://huggingface.co/csukuangfj/kokoro-multi-lang-v1_0/resolve/8da34122463e59320677a45b8b86ff182ba07c82/"
WRITER = "https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf"
LLAMA = "https://github.com/ggml-org/llama.cpp/releases/download/b13723/llama-b13723-bin-win-cpu-x64.zip"
VOICE_FILES = {
    "model.onnx": "b40f62b166ac8164b0627ef48a0b358eda0985e272fb03ef5252e7206305da11",
    "voices.bin": "1c5a5b983d3d50d8586d437a51f3faa2da7919ce76a013c081e65671a3447c29",
    "lexicon-zh.txt": "5d099518aaa253253f4d65ea4a7d09cda204102fa2a44f929babc2ec3da3725c",
    "tokens.txt": "6ebb6bb288f20f3ae8d004d3c2ca27697da27c037d75e81a60e2a6a663f95425",
    "LICENSE": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
}


def verified(path, digest):
    if not path.is_file():
        return False
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest() == digest


def download(url, path, digest):
    path.parent.mkdir(parents=True, exist_ok=True)
    if verified(path, digest):
        print("Verified", path.name)
        return
    partial = path.with_suffix(path.suffix + ".part")
    for attempt in range(4):
        try:
            offset = partial.stat().st_size if partial.exists() else 0
            print("Downloading", path.name, "from byte", offset, flush=True)
            headers = {"Range": f"bytes={offset}-"} if offset else {}
            with requests.get(url, stream=True, timeout=(15, 90), headers=headers) as response:
                if response.status_code == 416:
                    partial.unlink(missing_ok=True)
                response.raise_for_status()
                mode = "ab" if response.status_code == 206 else "wb"
                with partial.open(mode) as f:
                    for chunk in response.iter_content(1024 * 1024):
                        f.write(chunk)
            if verified(partial, digest):
                partial.replace(path)
                return
            partial.unlink(missing_ok=True)
            raise ValueError("Checksum mismatch for " + path.name)
        except (requests.RequestException, ValueError) as exc:
            if attempt == 3:
                raise
            print("Retry:", type(exc).__name__, flush=True)
            time.sleep(2 ** attempt)


def main():
    archive = RUNTIME / "llama-b13723.zip"
    download(LLAMA, archive, "79af08e3ce39df2de79030790e33036a82304c25cabcf662e769d38e23b8b2b2")
    with zipfile.ZipFile(archive) as z:
        for item in z.namelist():
            name = Path(item).name
            if name in {"llama-completion.exe", "llama-completion-impl.dll", "llama.dll", "llama-common.dll", "libomp.dll", "LICENSE-LLVM-OpenMP"} or (name.startswith("ggml") and name.endswith(".dll")):
                (RUNTIME / name).write_bytes(z.read(item))
    for name, digest in VOICE_FILES.items():
        download(VOICE + name, RUNTIME / "voice" / name, digest)
    download(WRITER, RUNTIME / "writer.gguf", "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597")
    demo = ROOT / "projects" / "demo" / "project.json"
    if not demo.exists():
        demo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "examples" / "aurora.json", demo)
    print("Ready. Run the launcher.")


if __name__ == "__main__":
    main()
