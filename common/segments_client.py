import os
import time

from segments import SegmentsClient


def resolve_api_key(cfg, override=None):
    """--api-key > upload_config.yaml의 api_key > api_key_env로 지정된 환경변수 순으로 API 키를 찾는다."""
    if override:
        return override
    if cfg.get("api_key"):
        return cfg["api_key"]
    api_key_env = cfg.get("api_key_env")
    api_key = os.environ.get(api_key_env) if api_key_env else None
    if not api_key:
        raise ValueError(
            "API 키가 필요합니다. --api-key로 넘기거나 upload_config.yaml의 api_key를 설정하거나 "
            f"환경변수 {api_key_env}를 설정하세요."
        )
    return api_key


def get_client(cfg, override=None):
    return SegmentsClient(resolve_api_key(cfg, override))


def upload_with_retry(client, file_path, filename, max_retries=3, delay=3):
    for attempt in range(max_retries):
        try:
            with open(file_path, "rb") as f:
                asset = client.upload_asset(f, filename=filename)
            return asset
        except Exception:
            if attempt < max_retries - 1:
                print(f"  ⚠️  업로드 실패 ({attempt+1}/{max_retries}), {delay}초 후 재시도...")
                time.sleep(delay)
            else:
                raise
