import yaml


def load_yaml(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def save_yaml(path, data):
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)


def update_yaml_entry(path, key, value):
    """path에 있는 YAML을 읽어 key만 value로 갱신하고 나머지 항목은 보존해서 다시 저장한다."""
    try:
        data = load_yaml(path)
    except FileNotFoundError:
        data = {}
    data[key] = value
    save_yaml(path, data)
    return data
