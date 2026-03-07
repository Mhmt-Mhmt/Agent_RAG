"""
yaml
k: v
"""
import yaml
import os
from utils.path_tool import get_abs_path
from utils.logger_handler import logger


def load_rag_config(config_path: str=get_abs_path("config/rag.yml"), encoding: str="utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_chroma_config(config_path: str=get_abs_path("config/chroma.yml"), encoding: str="utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_prompts_config(config_path: str=get_abs_path("config/prompts.yml"), encoding: str="utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_agent_config(config_path: str=get_abs_path("config/agent.yml"), encoding: str="utf-8"):
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader) or {}


rag_conf = load_rag_config()
chroma_conf = load_chroma_config()
prompts_conf = load_prompts_config()
agent_conf = load_agent_config()


def save_agent_api_keys(
        amap_api_key: str,
        dashscope_api_key: str,
        config_path: str = get_abs_path("config/agent.yml"),
        encoding: str = "utf-8"
):
    with open(config_path, "w", encoding=encoding) as f:
        yaml.safe_dump(
            {
                "amap_api_key": str(amap_api_key or "").strip(),
                "dashscope_api_key": str(dashscope_api_key or "").strip(),
            },
            f,
            allow_unicode=True,
            sort_keys=False,
        )


def _resolve_api_key(config_field: str, env_fields: tuple[str, ...]) -> tuple[str, str]:
    config_key = str(load_agent_config().get(config_field, "") or "").strip()
    if config_key:
        return config_key, "plaintext"
    for env_field in env_fields:
        env_key = str(os.getenv(env_field) or "").strip()
        if env_key:
            return env_key, "env"
    return "", "missing"


def get_api_key_policy_message() -> str:
    return "规则：明文配置非空时将始终优先使用明文 Key（即使该 Key 错误）；明文留空时才会回退环境变量；若环境变量也未配置，请在管理界面或 config/agent.yml 中填写正确的 API Key,并重启程序。"


def get_amap_api_key() -> str:
    return _resolve_api_key("amap_api_key", ("AMAP_API_KEY", "amap_api_key"))[0]


def get_dashscope_api_key() -> str:
    return _resolve_api_key("dashscope_api_key", ("DASHSCOPE_API_KEY", "dashscope_api_key"))[0]


def get_amap_api_key_source() -> str:
    return _resolve_api_key("amap_api_key", ("AMAP_API_KEY", "amap_api_key"))[1]


def get_dashscope_api_key_source() -> str:
    return _resolve_api_key("dashscope_api_key", ("DASHSCOPE_API_KEY", "dashscope_api_key"))[1]


def apply_runtime_api_env():
    dashscope_key, source = _resolve_api_key("dashscope_api_key", ("DASHSCOPE_API_KEY", "dashscope_api_key"))
    if source in {"plaintext", "env"} and dashscope_key:
        os.environ["DASHSCOPE_API_KEY"] = dashscope_key
        os.environ["dashscope_api_key"] = dashscope_key
    if source == "missing":
        os.environ.pop("DASHSCOPE_API_KEY", None)
        os.environ.pop("dashscope_api_key", None)
        logger.warning(get_api_key_policy_message())
    return dashscope_key or None


if __name__ == '__main__':
    print(rag_conf["chat_model_name"])
