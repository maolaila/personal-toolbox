# Mercari Listing Assistant

本项目是一个面向日本 Mercari 个人账号的本地辅助上架工具。

目标流程：

1. 扫描商品照片文件夹，按拍摄时间分组。
2. 为每组商品生成带编号的 contact sheet 和 ChatGPT 提示词。
3. 在本地审核页面里查看、修改、通过、跳过或要求重做。
4. 可选接入 OpenAI API 做图片识别。
5. 可选接入 DeepSeek V4 做文案生成和 Mercari 候选同款筛选。
6. 审核通过后，再用浏览器自动化填写 Mercari 出品表单。

当前代码先实现第一阶段骨架：

- 本地配置模板
- SQLite 数据库
- 照片扫描和按时间分组
- contact sheet 生成
- 每组商品提示词生成
- 本地审核服务
- 审核状态和人工修改保存
- AI/API 和 Mercari 自动化预留接口

## 目录

```text
tools/mercari-assistant/
  config.example.json
  requirements.txt
  docs/
    functional-spec.md
  src/
    merukari_tool/
      cli.py
      config.py
      db.py
      scanner.py
      sheets.py
      prompts.py
      review_server.py
      ai_clients.py
      mercari_pricing.py
      mercari_uploader.py
```

## 准备

建议安装 Python 3.11 或更新版本。你当前已经安装了 Python 3.14，也可以使用。

```powershell
cd C:\personal-toolbox\tools\mercari-assistant
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item config.example.json config.local.json
```

把 `config.local.json` 里的照片目录、配送默认值、API key 占位补好。

API key 可以先留空；留空时，工具会走“ChatGPT 网页手动辅助”的流程，只生成 contact sheet 和提示词。

## 第一阶段命令

初始化数据库：

```powershell
python -m src.merukari_tool.cli --config config.local.json init-db
```

扫描照片并分组：

```powershell
python -m src.merukari_tool.cli --config config.local.json scan
```

生成 contact sheet 和提示词：

```powershell
python -m src.merukari_tool.cli --config config.local.json make-sheets
```

启动审核页：

```powershell
python -m src.merukari_tool.cli --config config.local.json serve --port 8787
```

浏览器打开：

```text
http://127.0.0.1:8787
```

导出审核通过商品：

```powershell
python -m src.merukari_tool.cli --config config.local.json export-approved
```

## 审核状态

- `pending`: 待审核
- `approved`: 通过，使用当前人工修改后的内容
- `approved_no_regen`: 通过且锁定，不允许 AI 覆盖人工内容
- `needs_regen`: 根据审核意见重做
- `partial_regen`: 只重做指定字段
- `skipped`: 跳过
- `parked`: 暂存

人工修改内容优先级最高。只有状态为 `needs_regen` 或 `partial_regen` 时，后续 AI 流程才会重跑。

## 注意

- 个人 Mercari 账号没有官方个人出品 API，后续出品只能通过浏览器自动化。
- 浏览器自动化不会处理验证码、本人确认、风控提示或规则警告；遇到这些会暂停。
- 不建议把 ChatGPT 网页版当程序后端自动操控。本项目的非 API 方案是：程序生成 contact sheet 和提示词，你手动发送到 ChatGPT，再把返回 JSON 粘回审核页。
