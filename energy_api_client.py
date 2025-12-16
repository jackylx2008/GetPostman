import requests
import logging



import threading
import time

class EnergyAPIClient:
    def __init__(self, config: dict, logger: logging.Logger):
        self.logger = logger

        self.base_url = config["api"]["base_url"].rstrip("/")
        self.username = config["auth"]["username"]
        self.password = config["auth"]["password"]
        self.timeout = config.get("request", {}).get("timeout", 10)

        self.token = None
        self._token_refresh_interval = 2 * 60 * 60  # 2小时，单位秒
        self._refresh_thread = None
        self._stop_refresh = threading.Event()

    def start_auto_refresh_token(self):
        if self._refresh_thread and self._refresh_thread.is_alive():
            return  # 已经在刷新
        self._stop_refresh.clear()
        self._refresh_thread = threading.Thread(target=self._auto_refresh_token, daemon=True)
        self._refresh_thread.start()

    def stop_auto_refresh_token(self):
        self._stop_refresh.set()
        if self._refresh_thread:
            self._refresh_thread.join(timeout=2)

    def refresh_token(self):
        """
        调用刷新token接口，成功时不需要重新login。
        """
        url = f"{self.base_url}/refreshToken"
        self.logger.info("调用刷新Token接口...")
        try:
            resp = requests.post(url, headers=self._headers(), timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            self.logger.exception("刷新Token请求失败")
            raise

        if data.get("code") == 200:
            self.logger.info("Token刷新成功")
            # 如果接口返回新token，可在此处赋值 self.token = data.get("token")
        else:
            self.logger.warning(f"刷新Token失败: {data}")
            raise RuntimeError("刷新Token失败")

    def _auto_refresh_token(self):
        while not self._stop_refresh.is_set():
            time.sleep(self._token_refresh_interval)
            try:
                self.refresh_token()
            except Exception as e:
                self.logger.error(f"自动刷新Token失败，尝试重新登录: {e}")
                try:
                    self.login()
                except Exception as e2:
                    self.logger.error(f"自动重新登录失败: {e2}")

    def login(self):
        url = f"{self.base_url}/login"
        payload = {"username": self.username, "password": self.password}

        self.logger.info("开始登录能耗计量系统")
        self.logger.debug(f"登录地址: {url}")

        try:
            resp = requests.post(url, json=payload, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            self.logger.exception("登录请求失败")
            raise

        if data.get("code") != 200:
            self.logger.error(f"登录失败: {data}")
            raise RuntimeError("登录失败")

        self.token = data["token"]
        self.logger.info("登录成功，Token 已获取")

    def _headers(self):
        if not self.token:
            raise RuntimeError("Token 为空，请先登录")
        return {"Authorization": f"Bearer {self.token}"}

    def get_last_data(self, device_code, gateway_code, key):
        url = f"{self.base_url}/data/getLastData"
        params = {"deviceCode": device_code, "gatewayCode": gateway_code, "key": key}

        self.logger.info(
            f"读取最新数据 device={device_code}, gateway={gateway_code}, key={key}"
        )

        try:
            resp = requests.get(
                url, params=params, headers=self._headers(), timeout=self.timeout
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            self.logger.exception("获取最新数据失败")
            raise

        if data.get("code") != 200:
            self.logger.warning(f"接口返回异常: {data}")
        else:
            self.logger.debug(f"返回数据: {data}")


        return data
    def find_history_data(self, device_code, gateway_code, key, start_date, end_date):
        """
        获取设备历史数据
        :param device_code: 设备唯一编号
        :param gateway_code: 网关唯一编号
        :param key: 设备属性
        :param start_date: 开始时间（字符串）
        :param end_date: 结束时间（字符串）
        :return: 接口返回的json数据
        """
        url = f"{self.base_url}/data/findHistoryData"
        params = {
            "deviceCode": device_code,
            "gatewayCode": gateway_code,
            "key": key,
            "startDate": start_date,
            "endDate": end_date
        }
        self.logger.info(f"获取设备历史数据 device={device_code}, gateway={gateway_code}, key={key}, start={start_date}, end={end_date}")
        try:
            resp = requests.get(url, params=params, headers=self._headers(), timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            self.logger.exception("获取设备历史数据失败")
            raise

        if data.get("code") != 200:
            self.logger.warning(f"接口返回异常: {data}")
        else:
            self.logger.debug(f"返回数据: {data}")
        return data


if __name__ == "__main__":
    import yaml
    from logging_config import setup_logger

    # 加载配置
    with open("config.yaml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # 配置日志
    logger = setup_logger()

    # 创建客户端并测试
    client = EnergyAPIClient(config, logger)
    try:
        client.login()
        client.start_auto_refresh_token()
        print("登录成功，token:", client.token)
        print("已启动token自动刷新，每2小时自动更新。按Ctrl+C退出。")
        # 示例：测试 get_last_data 方法（需根据实际设备和网关信息填写）
        # result = client.get_last_data("device_code", "gateway_code", "key")
        # print(result)
        # 示例：获取截图中网关和终端的历史数据
        try:
            result = client.find_history_data(
                device_code="32",
                gateway_code="2A 66 00 00 5D 00 37 01",
                key="yongshuiliang",
                start_date="2025-12-01 00:00:00",
                end_date="2025-12-15 23:59:59"
            )
            print("历史数据查询结果：", result)
        except Exception as e:
            print("历史数据查询失败：", e)
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        print("手动退出，停止token自动刷新。")
        client.stop_auto_refresh_token()
    except Exception as e:
        print("测试失败：", e)
