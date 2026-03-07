import os

from agent.tools.tool_func import _get_weather_by_city_amap, _get_public_ip, _get_city_by_ip_amap
from utils.logger_handler import logger
from langchain_core.tools import tool
from rag.rag_service import RagSummarizeService

@tool(description="从向量存储中检索参考资料")
def rag_summarize(query: str) -> str:
    # 每次调用都重新初始化RagSummarizeService，以确保获取最新的向量库连接
    rag = RagSummarizeService()
    return rag.rag_summarize(query)


# 缓存用户位置信息，避免重复调用API
_cached_user_location = None

@tool(description="获取指定城市的天气，以消息字符串的形式返回")
def get_weather(city: str) -> str:
    weather_info = _get_weather_by_city_amap(city)

    if weather_info:
        return (f"城市{weather_info['城市']}当前{weather_info['报告时间']}的天气为{weather_info['天气']}，"
                f"气温{weather_info['温度']}，空气湿度{weather_info['湿度']}，"
                f"{weather_info['风向']}风{weather_info['风力']}")
    else:
        logger.warning(f"[get_weather]获取城市{city}天气失败")
        return f"获取城市{city}的天气信息失败，请稍后重试"


@tool(description="获取用户所在城市的名称，以纯字符串形式返回")
def get_user_location() -> str:
    """基于用户IP地址自动获取所在城市"""
    global _cached_user_location
    if _cached_user_location:
        logger.info(f"[get_user_location]使用缓存的用户位置: {_cached_user_location}")
        return _cached_user_location

    try:
        # 获取公网IP
        public_ip = _get_public_ip()
        if public_ip:
            # 通过IP获取城市
            city = _get_city_by_ip_amap(public_ip)
            if city:
                _cached_user_location = city
                return city
    except Exception as e:
        logger.warning(f"[get_user_location]获取用户位置失败: {e}")

    logger.warning(f"[get_user_location]IP定位失败，无法获取用户位置")
    return "获取用户位置失败，请稍后重试"


