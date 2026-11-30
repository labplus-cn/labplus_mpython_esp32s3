# labplus_z20

基于 mpython_v3，ESP32-S3R8 配置八线 8 MiB PSRAM，外接 16 MiB Flash。
MicroPython 板型使用独立的 `CONFIG_LABPLUS_Z20_BOARD`；Board Manager 使用 `CONFIG_BOARD_LABPLUS_Z20`，两者需同时选择 Z20。
硬件连接依据 `labplus_z20.pdf`：

| 设备 | 引脚 |
| --- | --- |
| I²C | SDA GPIO44、SCL GPIO43 |
| ST7789 LCD | SDA GPIO9、SCK GPIO10、DC GPIO11、CS GPIO12、背光 GPIO13、复位 GPIO14 |
| ES8311 I²S | DOUT GPIO38、MCLK GPIO39、DIN GPIO40、BCK GPIO41、LRCK GPIO42 |
| 按键 A / B | GPIO0 / GPIO46 |
| 蜂鸣器输入 | GPIO21（经电容耦合，非功放使能） |

ES8311 的 I²C 地址暂按器件默认的 0x30（组件使用的 8 位地址）配置；屏幕方向、色序和音频需在实际硬件上验证。板上没有 RGB 灯、LTR-308ALS 和六个字母触摸键；GPIO9–14 专供 LCD。P10/GPIO6 是扩展接口，不再作为模拟声音传感器。
当 I²C 上的 QMI8658 未响应时，系统仍可启动；访问运动传感器功能时会报错。

本项目的 Board Manager 生成代码为所有板卡共用；切换板卡前，从 `port` 目录串行执行（此命令会重建 `components/gen_bmgr_codes`，并可能备份、移除项目根目录的 `sdkconfig`）：

```bash
source ../esp-idf/export.sh
python ../esp-gmf/packages/esp_board_manager/gen_bmgr_config_codes.py -b labplus_z20
idf.py -B build_labplus_z20_zh -D MICROPY_BOARD=labplus_z20 -D MICROPY_LANGUAGE=zh build
```

切回其他板卡时需重新生成对应的 Board Manager 配置。当前只配置了中文固件，开机屏幕先清黑，不沿用尺寸不同的 mpython_v3 开机图。
