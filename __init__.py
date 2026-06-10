import os
import urllib.request
import urllib.parse
from pathlib import Path

import folder_paths


ALLOWED_EXTENSIONS = (
    ".safetensors",
    ".ckpt",
    ".pt",
    ".pth",
    ".bin",
    ".gguf",
)

MODEL_FOLDERS = [
    "checkpoints",
    "loras",
    "vae",
    "clip",
    "clip_vision",
    "controlnet",
    "upscale_models",
    "latent_upscale_models",
    "diffusion_models",
    "text_encoders",
]


def normalize_url(url: str) -> str:
    """
    Fix Hugging Face browser links:
    /blob/main/ -> /resolve/main/
    """
    url = url.strip()

    if "huggingface.co" in url and "/blob/" in url:
        url = url.replace("/blob/", "/resolve/")

    return url


def get_filename_from_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    name = os.path.basename(parsed.path)
    return urllib.parse.unquote(name).strip()


def is_safe_filename(filename: str) -> bool:
    if not filename:
        return False

    if ".." in filename:
        return False

    if "/" in filename or "\\" in filename:
        return False

    return True


class RemoteDownloadModelByURL:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "url": (
                    "STRING",
                    {
                        "default": "https://huggingface.co/Kijai/LTX2.3_comfy/blob/main/diffusion_models/ltx-2.3-22b-distilled-1.1_transformer_only_fp8_scaled.safetensors",
                        "multiline": False,
                    },
                ),
                "model_type": (
                    MODEL_FOLDERS,
                    {
                        "default": "diffusion_models",
                    },
                ),
                "filename": (
                    "STRING",
                    {
                        "default": "ltx-2.3-22b-distilled-1.1_transformer_only_fp8_scaled.safetensors",
                        "multiline": False,
                    },
                ),
                "overwrite": (
                    "BOOLEAN",
                    {
                        "default": False,
                    },
                ),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("status",)
    FUNCTION = "download"
    CATEGORY = "Remote Model Downloader"
    OUTPUT_NODE = True

    def download(self, url, model_type, filename, overwrite):
        try:
            original_url = url.strip()
            final_url = normalize_url(original_url)

            if not final_url:
                return ("Ошибка: ссылка пустая.",)

            if not final_url.startswith("https://"):
                return ("Ошибка: разрешены только HTTPS-ссылки.",)

            filename = filename.strip()

            if not filename:
                filename = get_filename_from_url(final_url)

            filename = os.path.basename(filename)

            if not is_safe_filename(filename):
                return ("Ошибка: неправильное имя файла.",)

            extension = os.path.splitext(filename)[1].lower()

            if extension not in ALLOWED_EXTENSIONS:
                return (
                    "Ошибка: запрещённое расширение файла. "
                    "Разрешены только: .safetensors, .ckpt, .pt, .pth, .bin, .gguf",
                )

            if model_type not in MODEL_FOLDERS:
                return (f"Ошибка: неизвестный тип папки модели: {model_type}",)

            target_dir = Path(folder_paths.models_dir) / model_type
            target_dir.mkdir(parents=True, exist_ok=True)

            target_path = target_dir / filename
            temp_path = target_dir / f"{filename}.part"

            if target_path.exists() and not overwrite:
                return (
                    f"Файл уже существует:\n{target_path}\n\n"
                    f"Если нужно скачать заново, включи overwrite.",
                )

            if temp_path.exists():
                try:
                    temp_path.unlink()
                except Exception:
                    pass

            headers = {
                "User-Agent": "ComfyUI-RemoteModelDownloader/1.0",
            }

            request = urllib.request.Request(final_url, headers=headers)

            downloaded = 0
            block_size = 1024 * 1024  # 1 MB

            with urllib.request.urlopen(request) as response:
                total_size = response.headers.get("Content-Length")

                with open(temp_path, "wb") as file:
                    while True:
                        chunk = response.read(block_size)

                        if not chunk:
                            break

                        file.write(chunk)
                        downloaded += len(chunk)

            if downloaded <= 0:
                if temp_path.exists():
                    temp_path.unlink()
                return ("Ошибка: скачанный файл пустой, загрузка не удалась.",)

            if target_path.exists() and overwrite:
                target_path.unlink()

            temp_path.rename(target_path)

            size_gb = downloaded / 1024 / 1024 / 1024

            return (
                f"Готово. Модель загружена.\n\n"
                f"Папка модели: {model_type}\n"
                f"Файл: {filename}\n"
                f"Размер: {size_gb:.2f} GB\n"
                f"Путь:\n{target_path}\n\n"
                f"Исходная ссылка:\n{original_url}\n\n"
                f"Использованная ссылка:\n{final_url}",
            )

        except Exception as e:
            try:
                if "temp_path" in locals() and temp_path.exists():
                    temp_path.unlink()
            except Exception:
                pass

            return (f"Ошибка загрузки:\n{str(e)}",)


NODE_CLASS_MAPPINGS = {
    "RemoteDownloadModelByURL": RemoteDownloadModelByURL,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "RemoteDownloadModelByURL": "Remote Download Model by URL",
}
