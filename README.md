EnergyAPIClient 模块说明
energy_api_client.py 封装了能耗计量系统的 API 客户端，支持自动登录、Token 自动刷新、数据查询等功能。

主要功能
登录与 Token 管理（自动刷新）
获取设备最新数据
查询设备历史数据
主要方法
login()：登录系统，获取 Token。
start_auto_refresh_token()：启动 Token 自动刷新线程。
stop_auto_refresh_token()：停止 Token 自动刷新线程。
refresh_token()：手动刷新 Token。
get_last_data(device_code, gateway_code, key)：获取设备最新数据。
find_history_data(device_code, gateway_code, key, start_date, end_date)：查询设备历史数据。
使用示例
注意事项
需准备 config.yaml 配置文件，包含 API 地址和账号信息。
需安装 requests、PyYAML 等依赖。
日志配置需提供 logging_config.py。
如需进一步细化或补充内容，请告知。