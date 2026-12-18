# logo2cnipa

**一键把任意彩色/透明底 Logo 转为符合中国商标局网报规范的 300 DPI 黑白图样（`<200 KB`）、版权登记彩图与纯 Python 贝塞尔矢量 SVG — 100% 本地离线。**

[English](README.md) | 简体中文

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](pyproject.toml)
[![纯本地离线](https://img.shields.io/badge/隐私安全-100%25%20本地不上传-2ea44f.svg)](#)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-orange.svg)](SKILL.md)

---

## 为什么做这个工具？

自己申报图形商标时，通常建议**按黑白稿（不指定颜色）提交**——获准注册后实际使用时可以自由更换品牌配色。但官方网报系统对图样格式要求极严：分辨率（推荐 `1000×1000`）、`300 DPI`、体积 `<200 KB`、且必须严格无色偏（`R = G = B`）。

**logo2cnipa** 一条命令在本地全自动生成整套交付图样与矢量稿（仅依赖 Pillow，无需安装 Inkscape/Potrace，原图绝不上传任何云端）：

![logo2cnipa 三联质检对比图](assets/demo-qa-comparison.png)

---

## 一键输出 5 件套

运行 `logo2cnipa convert 你的Logo.png -o ./out` 自动生成：

1. **`01-trademark-bw-grayscale.jpg`** — `1000×1000` / `300 DPI` / `<200 KB` 严格中性黑白灰度主稿（保留色块层次感，网报首选）；
2. **`02-trademark-bw-ink.jpg`** — `1000×1000` / `300 DPI` / `<200 KB` 纯黑二值印章备选稿（自动 Otsu 阈值，也可 `--threshold` 手调）；
3. **`03-copyright-color.jpg`** — `1000×1000` / `300 DPI` 纯白底高清彩色图样（适合美术作品版权登记）；
4. **`04-vector-bw.svg`** — 纯 Python Marching-Squares + RDP + 保角三次贝塞尔曲线提取的可编辑黑白矢量 SVG；
5. **`00-qa-comparison.png`** — 原图 vs 黑白灰度 vs 纯黑印章三联质检对比图。

---

## 快速上手

```bash
git clone https://github.com/SkybirdCity/logo2cnipa.git
cd logo2cnipa
pip install -e .
```

### 1. 一键转换

```bash
logo2cnipa convert assets/demo-logo.png -o ./out
```

### 2. 上传前自动体检（防色偏 / 超体积 / 低 DPI 被拒）

```bash
logo2cnipa check ./out/01-trademark-bw-grayscale.jpg
```

### 3. 运行单元测试

```bash
python3 -m unittest discover -s tests -v
```

---

## 合规与免责声明

本工具**仅提供本地图像格式处理与技术参数自检辅助**，不构成任何法律意见、近似查询结论或商标代理服务。实际申报请以国家知识产权局商标局或地方版权局最新官方系统要求为准。

---

## 开源协议

MIT License © [Skybird City](https://skybirdcity.com)
