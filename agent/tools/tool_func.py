import requests

from utils.config_handler import agent_conf
from utils.logger_handler import logger


def _get_amap_key() -> str:
    return agent_conf.get("amap_api_key", "")


def _get_public_ip() -> str | None:
    """获取用户公网IP地址"""
    try:
        # 方案1: 尝试从streamlit获取用户真实IP
        try:
            import streamlit as st
            # 获取请求头中的真实IP（适用于反向代理场景）
            headers = st.context.headers
            # 优先从 X-Forwarded-For 获取真实客户端IP
            forwarded_for = headers.get("X-Forwarded-For")
            if forwarded_for:
                real_ip = forwarded_for.split(",")[0].strip()
                logger.info(f"[获取公网IP]从X-Forwarded-For获取用户IP: {real_ip}")
                return real_ip

            # 尝试从 X-Real-IP 获取
            real_ip = headers.get("X-Real-Ip")
            if real_ip:
                logger.info(f"[获取公网IP]从X-Real-Ip获取用户IP: {real_ip}")
                return real_ip
        except Exception as e:
            logger.warning(f"[获取公网IP]从streamlit获取用户IP失败: {e}")

        # 方案2: 回退到调用外部API获取IP（这会获取服务器IP）
        response = requests.get("http://httpbin.org/ip", timeout=10)
        response.raise_for_status()
        ip_data = response.json()
        public_ip = ip_data.get("origin", "").split(",")[0].strip()
        logger.info(f"[获取公网IP]通过httpbin获取IP: {public_ip}")
        return public_ip
    except Exception as e:
        logger.warning(f"[获取公网IP]获取公网IP失败: {e}")
        return None


def _get_city_by_ip_amap(ip: str) -> str | None:
    amap_key = _get_amap_key()
    print(f'amap_key:{amap_key}')
    if not ip or not amap_key:
        logger.warning("[高德IP定位]IP或API密钥为空")
        return None
    try:
        url = "https://restapi.amap.com/v3/ip"
        params = {
            "key": amap_key,
            "ip": ip
        }
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        ip_data = response.json()

        if ip_data.get("status") != "1":
            logger.warning(f"[高德IP定位]调用失败: {ip_data.get('info')}")
            return None

        # 提取城市名称
        logger.info(f'[高德IP定位] 返回数据: {ip_data}')
        city = ip_data.get("city")
        # 处理空值
        if not city or city == "[]":
            logger.warning("[高德IP定位]IP定位未返回具体城市")
            return None

        logger.info(f"[高德IP定位]定位城市: {city}")
        return city
    except Exception as e:
        logger.warning(f"[高德IP定位]调用失败: {e}")
        return None

def _get_weather_by_city_amap(city: str) -> dict | None:
    """根据城市名称获取天气信息（使用高德天气API）"""
    amap_key = _get_amap_key()
    if not city or not amap_key:
        logger.warning("[高德天气API]城市或API密钥为空")
        return None
    try:
        url = "https://restapi.amap.com/v3/weather/weatherInfo"
        params = {
            "key": amap_key,
            "city": city,
            "extensions": "base",
            "output": "json"
        }
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        weather_data = response.json()

        if weather_data.get("status") != "1":
            logger.warning(f"[高德天气API]获取天气失败: {weather_data.get('info')}")
            return None

        lives = weather_data.get("lives", [])
        if not lives:
            logger.warning(f"[高德天气API]未查询到{city}的天气信息")
            return None

        weather_info = lives[0]
        result = {
            "城市": weather_info.get("city", city),
            "天气": weather_info.get("weather", "未知"),
            "温度": weather_info.get("temperature", "未知") + "℃",
            "湿度": weather_info.get("humidity", "未知") + "%",
            "风向": weather_info.get("winddirection", "未知"),
            "风力": weather_info.get("windpower", "未知") + "级"
        }
        logger.info(f"[高德天气API]成功获取{city}天气: {result}")
        return result
    except Exception as e:
        logger.warning(f"[高德天气API]获取天气失败: {e}")
        return None

if __name__ == '__main__':
    public_ip = _get_public_ip()
    print(f'public_ip:{public_ip}')
    city = _get_city_by_ip_amap(public_ip)
    print(f'city:{city}')
    weather = _get_weather_by_city_amap(city)
    print(f'weather:{weather}')

